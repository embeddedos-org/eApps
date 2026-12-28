"""Catalogue-shape tests for scripts/generate_apps_json.py.

tests/test_generate_apps_total.py checks meta.total_apps and that the output
passes scripts/validate_apps.py.  These tests check the rest of what the
generator promises about each entry, and that its output also passes the
JSON Schema the validator mirrors (schemas/app-metadata.schema.json).

The generator writes ``data/apps.json`` relative to the working directory,
so it is run once, in a temporary directory; the repository's catalogue is
never written.  It is run with UTF-8 output so the category icons it prints
do not depend on the console encoding.
"""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "generate_apps_json.py"
SCHEMA = REPO / "schemas" / "app-metadata.schema.json"
BASE = "https://github.com/embeddedos-org/eApps/releases/download"


def _generate(cwd):
    (cwd / "data").mkdir()
    result = subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT)],
        capture_output=True, text=True, timeout=60, cwd=str(cwd),
        encoding="utf-8", errors="replace",
    )
    assert result.returncode == 0, result.stderr
    with open(cwd / "data" / "apps.json", encoding="utf-8") as f:
        return json.load(f), result.stdout


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    before = (REPO / "data" / "apps.json").read_bytes()
    data, stdout = _generate(tmp_path_factory.mktemp("gen"))
    assert (REPO / "data" / "apps.json").read_bytes() == before
    return data, stdout


@pytest.fixture(scope="module")
def apps(generated):
    return generated[0]["apps"]


def test_output_matches_the_json_schema(generated):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(generated[0]), key=lambda e: list(e.path))
    assert not errors, "\n".join(
        f"{'/'.join(map(str, e.path))}: {e.message}" for e in errors[:10])


def test_app_ids_are_unique_and_the_duplicate_native_entry_is_dropped(apps):
    ids = [a["id"] for a in apps]
    dupes = [i for i, n in Counter(ids).items() if n > 1]
    assert dupes == []
    # "eplay" is listed twice in native_apps; it must appear once.
    assert ids.count("eplay") == 1


def test_every_category_is_used_and_every_app_has_a_known_category(generated):
    data, _ = generated
    cat_ids = [c["id"] for c in data["categories"]]
    assert len(cat_ids) == len(set(cat_ids)) == 8
    used = Counter(a["category"] for a in data["apps"])
    assert set(used) == set(cat_ids)


def test_printed_category_counts_match_the_catalogue(generated):
    data, stdout = generated
    lines = stdout.splitlines()
    assert lines[0] == (f"Generated {len(data['apps'])} apps across "
                        f"{len(data['categories'])} categories")
    used = Counter(a["category"] for a in data["apps"])
    assert len(lines) == 1 + len(data["categories"])
    for cat, line in zip(data["categories"], lines[1:], strict=True):
        assert line.strip() == f"{cat['icon']} {cat['name']}: {used[cat['id']]}"


def test_each_app_has_exactly_one_kind_of_download(apps):
    for a in apps:
        assert ("downloadUrl" in a) != ("downloads" in a), a["id"]


def test_release_url_and_default_download_follow_id_and_version(apps):
    for a in apps:
        assert a["releaseUrl"] == f"{BASE}/{a['id']}-v{a['version']}", a["id"]
        url = a.get("downloadUrl", "")
        if url.startswith(BASE):
            assert url.startswith(a["releaseUrl"] + "/"), a["id"]


def test_eoffice_web_links_to_the_hub(apps):
    web = next(a for a in apps if a["id"] == "eoffice-web")
    assert web["downloadUrl"] == "https://embeddedos-org.github.io/eApps/"
    assert "downloads" not in web


def test_desktop_downloads_are_per_platform_and_listed_platforms(apps):
    desktop = [a for a in apps if a["category"] == "desktop"]
    assert sorted(a["id"] for a in desktop) == [
        "ebrowser-desktop", "eoffice-desktop", "eosim-desktop", "eostudio-desktop"]
    for a in desktop:
        downloads = a["downloads"]
        assert set(downloads) <= set(a["platform"]), a["id"]
        assert len(downloads) == 6
        for plat, url in downloads.items():
            assert url.startswith(a["releaseUrl"] + "/"), (a["id"], plat)
            assert f"/{a['id']}-{a['version']}-" in url, (a["id"], plat)


def test_icon_paths_exist_in_the_repository(apps):
    for a in apps:
        assert re.fullmatch(r"assets/icons/[a-z0-9]+\.svg", a["icon"]), a["id"]
        assert a["icon"] == f"assets/icons/{a['id'].split('-')[0]}.svg"
        assert (REPO / a["icon"]).is_file(), f"{a['id']}: {a['icon']} missing"


def test_mobile_variants_come_in_android_and_ios_pairs(apps):
    android = {a["id"][:-len("-android")] for a in apps
               if a["category"] == "mobile-android"}
    ios = {a["id"][:-len("-ios")] for a in apps if a["category"] == "mobile-ios"}
    assert android == ios
    for a in apps:
        if a["category"] == "mobile-android":
            assert all(p.startswith("android") for p in a["platform"]), a["id"]
        if a["category"] == "mobile-ios":
            assert set(a["platform"]) <= {"ios", "ipados"}, a["id"]


def test_native_apps_target_every_platform(apps):
    native = [a for a in apps if a["category"] == "native"]
    assert len(native) == 45
    for a in native:
        assert a["platform"] == ["eos", "windows", "linux", "macos",
                                 "android", "ios", "web", "freebsd"], a["id"]
        assert a["source"] == f"apps/{a['id']}/"


def test_meta_fields(generated):
    meta = generated[0]["meta"]
    assert meta["version"] == "2.0.0"
    assert meta["org"] == "embeddedos-org"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["lastUpdated"])
    assert meta["total_apps"] == len(generated[0]["apps"])


def test_output_is_utf8_with_literal_non_ascii(tmp_path):
    _generate(tmp_path)
    raw = (tmp_path / "data" / "apps.json").read_bytes()
    raw.decode("utf-8")
    # ensure_ascii=False: the em dash is written as UTF-8, not "—".
    assert "—".encode("utf-8") in raw
    assert b"\\u2014" not in raw


def test_two_runs_differ_only_in_the_date(tmp_path):
    (tmp_path / "one").mkdir()
    (tmp_path / "two").mkdir()
    first, _ = _generate(tmp_path / "one")
    second, _ = _generate(tmp_path / "two")
    for doc in (first, second):
        doc["meta"].pop("lastUpdated")
    assert first == second

if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
