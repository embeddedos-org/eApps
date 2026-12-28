"""Regression tests: update_release_formats.py and fix_remaining_zips.py must
not use a hardcoded Windows path.

Both scripts read and rewrite ``data/apps.json``.  They originally opened
``r'c:\\Users\\spatchava\\...'``, which only exists on the original author's
machine, so they raised FileNotFoundError everywhere else.  They must resolve
apps.json relative to their own location, as check_formats.py does.

With --write the scripts rewrite the catalogue, so these tests never run them
against the real data/apps.json: each script is copied into a temporary
``scripts/`` directory next to a temporary ``data/apps.json`` fixture, and
launched from a third, unrelated working directory.  The fixture must come back
rewritten, which proves both the read and the write go to the script-relative
file.  Without --write, or when the result is not a valid catalogue, the file
must stay as it was.
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pytest

SCRIPTS_DIR = os.path.normpath(os.path.join(
    os.path.dirname(__file__), os.pardir, "scripts",
))
BASE = "https://github.com/embeddedos-org/eApps/releases/download"

SCRIPTS = ["update_release_formats.py", "fix_remaining_zips.py"]


def _catalogue(*apps):
    """A valid catalogue with these apps, each given a name and a category."""
    return {
        "meta": {"total_apps": len(apps)},
        "categories": [{"id": "tools", "name": "Tools", "order": 1}],
        "apps": [dict({"name": a["id"], "category": "tools"}, **a) for a in apps],
    }


@pytest.mark.parametrize("name", SCRIPTS)
def test_no_hardcoded_windows_path(name):
    path = os.path.join(SCRIPTS_DIR, name)
    with open(path, encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source, path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.lower()
            assert "c:\\users" not in val and "c:/users" not in val, (
                f"Hardcoded Windows path found in {name} on line "
                f"{node.lineno}: {node.value!r}"
            )


def _run_in_sandbox(name, catalogue, *args):
    """Run a copy of scripts/<name> against a fixture; return (result, data)."""
    with tempfile.TemporaryDirectory() as root, \
            tempfile.TemporaryDirectory() as elsewhere:
        os.mkdir(os.path.join(root, "scripts"))
        os.mkdir(os.path.join(root, "data"))
        for helper in ("catalogue_file.py", "validate_apps.py"):
            shutil.copy(os.path.join(SCRIPTS_DIR, helper), os.path.join(root, "scripts"))
        shutil.copytree(os.path.join(SCRIPTS_DIR, os.pardir, "schemas"),
                        os.path.join(root, "schemas"))
        script = os.path.join(root, "scripts", name)
        shutil.copy(os.path.join(SCRIPTS_DIR, name), script)
        apps_json = os.path.join(root, "data", "apps.json")
        with open(apps_json, "w", encoding="utf-8") as f:
            json.dump(catalogue, f)

        result = subprocess.run(
            [sys.executable, "-I", script, *args],
            capture_output=True, text=True, timeout=30,
            cwd=elsewhere,
        )
        with open(apps_json, encoding="utf-8") as f:
            data = json.load(f)
        assert os.listdir(os.path.join(root, "data")) == ["apps.json"]
    return result, data


ONE_AND_TWO = _catalogue(
    {"id": "one", "version": "1.2.3", "platform": ["linux"]},
    {"id": "two", "version": "2.0.0", "platform": ["windows", "macos"],
     "downloadUrl": "https://example.test/two.zip"},
)
NOTE = _catalogue(
    {"id": "note", "version": "1.0.0", "platform": ["obsidian"],
     "downloadUrl": f"{BASE}/note-v1.0.0/note-1.0.0.zip"},
)


def test_update_release_formats_rewrites_script_relative_catalogue():
    result, data = _run_in_sandbox("update_release_formats.py", ONE_AND_TWO, "--write")
    assert result.returncode == 0, (
        f"update_release_formats.py failed (rc={result.returncode}):\n"
        f"{result.stderr}"
    )
    one, two = data["apps"]
    assert one["downloadUrl"] == f"{BASE}/one-v1.2.3/one-1.2.3.AppImage"
    assert two["downloads"] == {
        "windows": f"{BASE}/two-v2.0.0/two-2.0.0-windows.exe",
        "macos": f"{BASE}/two-v2.0.0/two-2.0.0-macos.dmg",
    }


def test_fix_remaining_zips_rewrites_script_relative_catalogue():
    result, data = _run_in_sandbox("fix_remaining_zips.py", NOTE, "--write")
    assert result.returncode == 0, (
        f"fix_remaining_zips.py failed (rc={result.returncode}):\n"
        f"{result.stderr}"
    )
    assert data["apps"][0]["downloadUrl"] == (
        f"{BASE}/note-v1.0.0/note-1.0.0.obsidian"
    )


@pytest.mark.parametrize("name,catalogue,removed", [
    ("update_release_formats.py", ONE_AND_TWO, "https://example.test/two.zip"),
    ("fix_remaining_zips.py", NOTE, "note-1.0.0.zip"),
])
def test_without_write_the_change_is_shown_and_not_saved(name, catalogue, removed):
    result, data = _run_in_sandbox(name, catalogue)
    assert result.returncode == 0, result.stderr
    assert data == catalogue
    assert any(line.startswith("-") and removed in line for line in result.stdout.splitlines())
    assert "Nothing saved" in result.stdout


@pytest.mark.parametrize("name", SCRIPTS)
def test_an_invalid_result_is_not_saved(name):
    catalogue = _catalogue({"id": "note", "platform": ["obsidian"], "category": "no-such"})
    result, data = _run_in_sandbox(name, catalogue, "--write")
    assert result.returncode == 1
    assert "unknown category 'no-such'" in result.stderr
    assert data == catalogue


@pytest.mark.parametrize("name", SCRIPTS)
def test_an_unknown_argument_is_refused(name):
    result, data = _run_in_sandbox(name, NOTE, "--wrote")
    assert result.returncode == 2
    assert data == NOTE
