"""
tests/CMakeLists.txt registers the C tests that exist, and the app lifecycle
test checks every app the build produces.

Checked:
  - every name in TEST_SOURCES, and every source given to add_executable(),
    is a file in tests/;
  - every tests/test_*.c is built by tests/CMakeLists.txt, apart from the
    files listed in NOT_BUILT with the reason;
  - every app the root CMakeLists.txt adds under an EAPPS_BUILD_<CATEGORY>
    option is linked into test_app_lifecycle for that category and checked
    with CHECK_APP() in tests/test_app_lifecycle.c, and so is every system app
    the root CMakeLists.txt always builds (ehmi, esettings).

A C test file that is not registered compiles nowhere and fails nowhere; an
app left out of the lifecycle lists can lose its info or lifecycle struct
without any test noticing (apps/etrack and apps/ehmi were missing before this
test was added).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
TESTS_CMAKE = (TESTS / "CMakeLists.txt").read_text(encoding="utf-8")
ROOT_CMAKE = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
LIFECYCLE_C = (TESTS / "test_app_lifecycle.c").read_text(encoding="utf-8")

CATEGORIES = ("PRODUCTIVITY", "MEDIA", "GAMES", "CONNECTIVITY", "SECURITY", "WEB")

# C files in tests/ that are deliberately not built. Each one is a standalone
# demo that includes no project header and calls no project code, so building
# it would add a test that cannot fail because of eApps.
NOT_BUILT = {
    "test_emulation_simulation": "asserts a local constant; no project code",
    "test_performance_benchmarks": "times a local loop; no project code",
}


def strip_comments(cmake):
    return re.sub(r"#[^\n]*", "", cmake)


def listed_test_sources(cmake):
    match = re.search(r"set\(\s*TEST_SOURCES\s+([^)]*)\)", strip_comments(cmake))
    return match.group(1).split() if match else []


def executable_sources(cmake):
    found = re.findall(r"add_executable\(\s*\S+\s+([^)\s]+\.c)", strip_comments(cmake))
    # The foreach() over TEST_SOURCES adds ${test}.c; those are checked by name.
    return [src for src in found if "${" not in src]


def registered_names(cmake):
    names = set(listed_test_sources(cmake))
    names |= {Path(src).stem for src in executable_sources(cmake)}
    return names


def root_apps_by_category(cmake):
    """{CATEGORY: [apps]} from if(EAPPS_BUILD_<CATEGORY>) blocks, and
    {"SYSTEM": [apps]} for apps added outside any if()."""
    text = strip_comments(cmake)
    found = {}
    for cat in CATEGORIES:
        block = re.search(rf"if\(\s*EAPPS_BUILD_{cat}\s*\)(.*?)endif\(\)", text, re.S)
        found[cat] = (
            re.findall(r"add_subdirectory\(\s*apps/([\w-]+)\s*\)", block.group(1)) if block else []
        )
    depth = 0
    system = []
    for line in text.splitlines():
        if re.match(r"\s*if\s*\(", line):
            depth += 1
        elif re.match(r"\s*endif\s*\(", line):
            depth -= 1
        elif depth == 0:
            system += re.findall(r"add_subdirectory\(\s*apps/([\w-]+)\s*\)", line)
    found["SYSTEM"] = system
    return found


def lifecycle_libs_by_category(cmake):
    text = strip_comments(cmake)
    found = {}
    for cat in CATEGORIES:
        block = re.search(
            rf"if\(\s*EAPPS_BUILD_{cat}\s*\)\s*list\(\s*APPEND\s+LIFECYCLE_LIBS\s+([^)]*)\)", text
        )
        found[cat] = block.group(1).split() if block else []
    return found


def checked_apps(c_source):
    return set(re.findall(r"^\s*CHECK_APP\(\s*(\w+)\s*\)", c_source, re.M))


# --- registration --------------------------------------------------------------


def test_parser_finds_the_test_lists():
    assert "test_expr_parser" in listed_test_sources(TESTS_CMAKE)
    assert "test_app_lifecycle.c" in executable_sources(TESTS_CMAKE)


def test_every_listed_test_source_exists():
    missing = [n for n in listed_test_sources(TESTS_CMAKE) if not (TESTS / f"{n}.c").is_file()]
    missing += [s for s in executable_sources(TESTS_CMAKE) if not (TESTS / s).is_file()]
    assert not missing, missing


def test_every_c_test_file_is_registered():
    on_disk = {p.stem for p in TESTS.glob("test_*.c")}
    unregistered = sorted(on_disk - registered_names(TESTS_CMAKE) - set(NOT_BUILT))
    assert not unregistered, f"tests/*.c not built by tests/CMakeLists.txt: {unregistered}"


def test_not_built_list_is_current():
    on_disk = {p.stem for p in TESTS.glob("test_*.c")}
    stale = sorted(n for n in NOT_BUILT if n not in on_disk or n in registered_names(TESTS_CMAKE))
    assert not stale, f"remove from NOT_BUILT: {stale}"


# --- lifecycle coverage -----------------------------------------------------------


def test_root_cmake_parser_finds_every_category():
    apps = root_apps_by_category(ROOT_CMAKE)
    for cat in CATEGORIES:
        assert apps[cat], f"no apps found under EAPPS_BUILD_{cat}"
    assert {"ehmi", "esettings"} <= set(apps["SYSTEM"])


def test_every_category_app_is_linked_into_the_lifecycle_test():
    apps = root_apps_by_category(ROOT_CMAKE)
    libs = lifecycle_libs_by_category(TESTS_CMAKE)
    missing = {cat: sorted(set(apps[cat]) - set(libs[cat])) for cat in CATEGORIES}
    missing = {cat: names for cat, names in missing.items() if names}
    assert not missing, missing


def test_every_built_app_is_checked_by_the_lifecycle_test():
    apps = root_apps_by_category(ROOT_CMAKE)
    built = {a for names in apps.values() for a in names} - {"suite"}
    unchecked = sorted(built - checked_apps(LIFECYCLE_C))
    assert not unchecked, f"apps with no CHECK_APP() in test_app_lifecycle.c: {unchecked}"


def test_system_apps_are_linked_where_they_are_checked():
    libs = lifecycle_libs_by_category(TESTS_CMAKE)
    linked = {a for names in libs.values() for a in names}
    system = set(root_apps_by_category(ROOT_CMAKE)["SYSTEM"]) - {"suite"}
    assert sorted(system - linked) == []


def test_every_checked_app_is_declared():
    declared = set(re.findall(r"extern const eapps_app_info_t (\w+)_info;", LIFECYCLE_C))
    lifecycles = set(
        re.findall(r"extern const eapps_app_lifecycle_t (\w+)_lifecycle;", LIFECYCLE_C)
    )
    checked = checked_apps(LIFECYCLE_C)
    assert sorted(checked - declared) == []
    assert sorted(checked - lifecycles) == []


# --- the parsers on small inputs ---------------------------------------------------


def test_root_parser_splits_categories_and_system_apps():
    text = (
        "if(EAPPS_BUILD_GAMES)\n  add_subdirectory(apps/snake)\nendif()\n"
        "# add_subdirectory(apps/commented)\n"
        "add_subdirectory(apps/ehmi)\n"
        "if(EAPPS_BUILD_SUITE)\n  add_subdirectory(apps/suite)\nendif()\n"
    )
    got = root_apps_by_category(text)
    assert got["GAMES"] == ["snake"]
    assert got["SYSTEM"] == ["ehmi"]
    assert got["WEB"] == []


def test_registration_parser_ignores_comments():
    text = (
        "set(TEST_SOURCES\n  test_a\n  # test_b\n)\n"
        "add_executable(test_c test_c.c)\n"
        "# add_executable(test_d test_d.c)\n"
    )
    assert registered_names(text) == {"test_a", "test_c"}
