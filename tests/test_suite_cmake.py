"""Regression: the suite must link each app under the category that builds it.

apps/suite/CMakeLists.txt links app libraries per EAPPS_BUILD_<CATEGORY>
option. The top-level CMakeLists.txt adds each app's directory under one of
those options too. If the suite links an app under a different option than
the one that builds it, switching that app's category off leaves the suite
asking the linker for a bare library name ("cannot find -letrack").

etrack is built under EAPPS_BUILD_CONNECTIVITY but was linked under
EAPPS_BUILD_PRODUCTIVITY, so -DEAPPS_BUILD_CONNECTIVITY=OFF broke the link of
anything that links the suite.
"""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CATEGORIES = ("PRODUCTIVITY", "MEDIA", "GAMES", "CONNECTIVITY", "SECURITY", "WEB")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def blocks(text, category):
    """Bodies of every `if(EAPPS_BUILD_<category>) ... endif()` block."""
    pattern = r"^\s*if\(EAPPS_BUILD_%s\)\s*$(.*?)^\s*endif\(\)" % category
    return re.findall(pattern, text, re.M | re.S)


def built_apps(category):
    """Apps the top-level CMakeLists.txt adds under EAPPS_BUILD_<category>."""
    apps = set()
    for body in blocks(read("CMakeLists.txt"), category):
        apps.update(re.findall(r"add_subdirectory\(apps/(\w+)\)", body))
    return apps


def suite_linked_apps(category):
    """Libraries apps/suite/CMakeLists.txt links under EAPPS_BUILD_<category>."""
    apps = set()
    for body in blocks(read("apps/suite/CMakeLists.txt"), category):
        for args in re.findall(r"list\(APPEND SUITE_LINK_LIBS([^)]*)\)", body):
            apps.update(args.split())
    return apps


class TestSuiteLinksMatchBuiltApps(unittest.TestCase):
    def test_categories_found(self):
        for category in CATEGORIES:
            self.assertTrue(built_apps(category), "no apps found for %s" % category)

    def test_suite_links_only_apps_built_in_the_same_category(self):
        for category in CATEGORIES:
            with self.subTest(category=category):
                extra = suite_linked_apps(category) - built_apps(category)
                self.assertEqual(
                    extra, set(),
                    "apps/suite links %s under EAPPS_BUILD_%s, but the top-level "
                    "CMakeLists.txt does not build them under that option"
                    % (sorted(extra), category))


if __name__ == "__main__":
    unittest.main()
