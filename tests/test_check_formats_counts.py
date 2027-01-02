"""Behaviour tests for scripts/check_formats.py.

The script reads ``data/apps.json`` next to its own ``scripts/`` directory,
lists every download that is still a ``.zip`` and prints a summary line with
the number of platform-specific downloads and the number of ``.zip`` ones.

To feed it a catalogue of our choosing without touching the repository's
``data/apps.json``, each test copies the script into a temporary tree
(``<tmp>/scripts/check_formats.py`` + ``<tmp>/data/apps.json``) and runs the
copy there.  The last test runs the real script on the real catalogue and
checks its summary against an independent count.
"""

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir))
SCRIPT = os.path.join(REPO, "scripts", "check_formats.py")
CATALOGUE = os.path.join(REPO, "data", "apps.json")

SUMMARY_RE = re.compile(r"^Total: (\d+) platform-specific, (\d+) still \.zip$")


def _run(script_path, cwd):
    # -X utf8: -I ignores PYTHONIOENCODING, and the output holds catalogue text.
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", script_path],
        capture_output=True, text=True, timeout=60, cwd=cwd,
        encoding="utf-8", errors="replace",
    )
    return result


def _run_on(tmp_path, apps):
    """Run a copy of check_formats.py against a catalogue holding ``apps``."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "data").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / "check_formats.py")
    (tmp_path / "data" / "apps.json").write_text(
        json.dumps({"meta": {}, "categories": [], "apps": apps}),
        encoding="utf-8",
    )
    result = _run(str(tmp_path / "scripts" / "check_formats.py"), tmp_path)
    assert result.returncode == 0, result.stderr
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    match = SUMMARY_RE.match(lines[-1])
    assert match, f"no summary line in output:\n{result.stdout}"
    zip_lines = [ln.strip() for ln in lines[:-1]]
    return int(match.group(1)), int(match.group(2)), zip_lines


def test_empty_catalogue_reports_zero_of_each(tmp_path):
    proper, zips, listed = _run_on(tmp_path, [])
    assert (proper, zips, listed) == (0, 0, [])


def test_single_zip_download_url_is_listed_by_file_name(tmp_path):
    apps = [{"id": "snake",
             "downloadUrl": "https://example.invalid/r/snake-v1/snake-1.0.0.zip"}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips) == (0, 1)
    assert listed == ["ZIP: snake -> snake-1.0.0.zip"]


def test_non_zip_download_url_counts_as_platform_specific(tmp_path):
    apps = [{"id": "ext", "downloadUrl": "https://example.invalid/ext.xpi"},
            {"id": "deb", "downloadUrl": "https://example.invalid/app.deb"}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips, listed) == (2, 0, [])


def test_app_without_any_download_is_not_counted(tmp_path):
    apps = [{"id": "none"}, {"id": "empty", "downloadUrl": ""}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips, listed) == (0, 0, [])


def test_per_platform_downloads_are_counted_one_by_one(tmp_path):
    apps = [{"id": "desk", "downloads": {
        "windows-x64": "https://example.invalid/desk-win-x64.zip",
        "linux-x64": "https://example.invalid/desk-linux-x64.AppImage",
        "macos-arm64": "https://example.invalid/desk-macos-arm64.dmg",
    }}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips) == (2, 1)
    # A per-platform entry names the platform after the app id.
    assert listed == ["ZIP: desk:windows-x64 -> desk-win-x64.zip"]


def test_download_url_and_downloads_are_both_counted(tmp_path):
    apps = [{"id": "both",
             "downloadUrl": "https://example.invalid/both.zip",
             "downloads": {"linux-x64": "https://example.invalid/both.deb",
                           "windows-x64": "https://example.invalid/both-win.zip"}}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips) == (1, 2)
    assert listed == ["ZIP: both -> both.zip",
                      "ZIP: both:windows-x64 -> both-win.zip"]


def test_only_a_trailing_zip_extension_counts(tmp_path):
    # ".zip" in the middle of a name, or ".zipx", is not a .zip download.
    apps = [{"id": "a", "downloadUrl": "https://example.invalid/a.zip.sig"},
            {"id": "b", "downloadUrl": "https://example.invalid/b.zipx"},
            {"id": "c", "downloadUrl": "https://example.invalid/zip/c.tar.gz"}]
    proper, zips, listed = _run_on(tmp_path, apps)
    assert (proper, zips, listed) == (3, 0, [])


def test_listing_keeps_catalogue_order(tmp_path):
    apps = [{"id": f"app{i}", "downloadUrl": f"https://example.invalid/app{i}.zip"}
            for i in (3, 1, 2)]
    _, zips, listed = _run_on(tmp_path, apps)
    assert zips == 3
    assert listed == ["ZIP: app3 -> app3.zip",
                      "ZIP: app1 -> app1.zip",
                      "ZIP: app2 -> app2.zip"]


def test_non_ascii_app_id_is_printed_intact(tmp_path):
    apps = [{"id": "café", "downloadUrl": "https://example.invalid/café.zip"}]
    _, zips, listed = _run_on(tmp_path, apps)
    assert zips == 1
    assert listed == ["ZIP: café -> café.zip"]


def test_missing_catalogue_fails_loudly(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / "check_formats.py")
    result = _run(str(tmp_path / "scripts" / "check_formats.py"), tmp_path)
    assert result.returncode != 0
    assert "apps.json" in result.stderr


def _independent_count(catalogue):
    proper = zips = 0
    for app in catalogue["apps"]:
        urls = []
        if app.get("downloadUrl"):
            urls.append(app["downloadUrl"])
        urls.extend((app.get("downloads") or {}).values())
        for url in urls:
            if url.endswith(".zip"):
                zips += 1
            else:
                proper += 1
    return proper, zips


def test_real_catalogue_summary_matches_an_independent_count(tmp_path):
    with open(CATALOGUE, encoding="utf-8") as f:
        catalogue = json.load(f)
    before = open(CATALOGUE, "rb").read()

    result = _run(SCRIPT, tmp_path)
    assert result.returncode == 0, result.stderr
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    match = SUMMARY_RE.match(lines[-1])
    assert match, result.stdout
    assert (int(match.group(1)), int(match.group(2))) == _independent_count(catalogue)
    assert len(lines) - 1 == int(match.group(2)), "one listed line per .zip"
    # The script only reads the catalogue.
    assert open(CATALOGUE, "rb").read() == before


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
