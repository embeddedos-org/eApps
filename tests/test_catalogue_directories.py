"""
The marketplace catalogue (data/apps.json) and the app folders agree.

Checked in the direction the existing tests do not cover: from the folders to
the catalogue. A native app that is built (root CMakeLists.txt adds
apps/<name>) or a web app that ships (web-apps/<name>/index.html) should have a
catalogue entry, or the marketplace never lists it. Native entries are also
checked to be named after their folder, and every local icon path to exist.

Whether each entry's `source` folder exists is the subject of #158 / PR #308
and is not repeated here.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APPS_JSON = ROOT / "data" / "apps.json"
ROOT_CMAKE = ROOT / "CMakeLists.txt"

# Built native apps with no catalogue entry of their own, each with the issue
# that tracks it. The test fails when an entry is added, so this list cannot go
# stale silently.
NATIVE_WITHOUT_ENTRY = {
    # apps/etrack is built under EAPPS_BUILD_CONNECTIVITY, but the only
    # "etrack" entry is the mobile (Flutter) app, with no source folder.
    "etrack": "#438",
}


def load_catalogue(path=APPS_JSON):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def built_native_apps(cmake_text):
    """apps/<name> folders added by the root CMakeLists.txt, suite excluded."""
    names = re.findall(r"^\s*add_subdirectory\(\s*apps/([A-Za-z0-9_-]+)\s*\)", cmake_text, re.M)
    return sorted(set(names) - {"suite"})


def native_sources(catalogue):
    """{folder name: [entry ids]} for entries whose source is apps/<folder>/."""
    found = {}
    for app in catalogue["apps"]:
        source = (app.get("source") or "").strip()
        match = re.fullmatch(r"apps/([A-Za-z0-9_-]+)/?", source)
        if match:
            found.setdefault(match.group(1), []).append(app["id"])
    return found


def native_apps_missing_entries(catalogue, built):
    have = native_sources(catalogue)
    return sorted(name for name in built if name not in have)


def shipped_web_apps(root=ROOT):
    return sorted(p.parent.name for p in (root / "web-apps").glob("*/index.html"))


@pytest.fixture(scope="module")
def catalogue():
    return load_catalogue()


@pytest.fixture(scope="module")
def built():
    return built_native_apps(ROOT_CMAKE.read_text(encoding="utf-8"))


def test_root_cmake_builds_native_apps(built):
    # Guards the parser: if the CMake layout changes and nothing is found,
    # every test below would pass vacuously.
    assert len(built) >= 40, built
    assert {"ecal", "snake", "ewifi", "ehmi", "esettings"} <= set(built)


def test_every_built_native_app_has_a_catalogue_entry(catalogue, built):
    missing = native_apps_missing_entries(catalogue, built)
    unexpected = sorted(set(missing) - set(NATIVE_WITHOUT_ENTRY))
    assert not unexpected, f"built native apps with no catalogue entry: {unexpected}"


def test_known_gaps_are_still_gaps(catalogue, built):
    missing = set(native_apps_missing_entries(catalogue, built))
    fixed = sorted(set(NATIVE_WITHOUT_ENTRY) - missing)
    assert not fixed, f"now catalogued, remove from NATIVE_WITHOUT_ENTRY: {fixed}"


def test_native_entries_are_named_after_their_folder(catalogue):
    wrong = sorted(
        f"{folder}: {ids}" for folder, ids in native_sources(catalogue).items() if folder not in ids
    )
    assert not wrong, wrong


def test_every_native_entry_is_built(catalogue, built):
    # An entry pointing at apps/<x>/ that CMake never builds would be listed
    # in the store with nothing behind it.
    catalogued = set(native_sources(catalogue)) - {"suite"}
    assert sorted(catalogued - set(built)) == []


def test_every_web_app_has_a_catalogue_entry(catalogue):
    ids = {app["id"] for app in catalogue["apps"]}
    web = shipped_web_apps()
    assert len(web) >= 30, web
    assert sorted(set(web) - ids) == []


def test_local_icons_exist(catalogue):
    missing = sorted(
        f"{app['id']}: {app['icon']}"
        for app in catalogue["apps"]
        if app.get("icon")
        and not re.match(r"^[a-z]+:", app["icon"])
        and not (ROOT / app["icon"]).is_file()
    )
    assert not missing, missing


# --- the helpers on small inputs ---------------------------------------------


def test_parser_reads_indented_and_conditional_subdirectories():
    text = (
        "if(X)\n    add_subdirectory(apps/one)\nendif()\n"
        "add_subdirectory( apps/two )\n"
        "# add_subdirectory(apps/commented) is not at line start after #\n"
        "add_subdirectory(apps/suite)\nadd_subdirectory(core/common)\n"
    )
    assert built_native_apps(text) == ["one", "two"]


def test_missing_entry_is_reported():
    cat = {"apps": [{"id": "one", "source": "apps/one/"}, {"id": "w", "source": None}]}
    assert native_apps_missing_entries(cat, ["one", "two"]) == ["two"]


def test_source_without_trailing_slash_counts():
    cat = {"apps": [{"id": "one", "source": "apps/one"}]}
    assert native_apps_missing_entries(cat, ["one"]) == []
