"""Regression: the suite launcher must link every app that the build builds.

apps/suite/CMakeLists.txt repeats, per EAPPS_BUILD_<CATEGORY> option, the apps
the top-level CMakeLists.txt adds under that option. eBot was added to the
build but not to the suite's lists, so it was built and tested and still
missing from the launcher and from the standalone install rules.
"""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CATEGORIES = ("PRODUCTIVITY", "MEDIA", "GAMES", "CONNECTIVITY", "SECURITY", "WEB")

# etrack is linked, but under EAPPS_BUILD_PRODUCTIVITY instead of the option
# that builds it (#348).
KNOWN = {"CONNECTIVITY": {"etrack"}}


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def blocks(text, category):
    """Bodies of every `if(EAPPS_BUILD_<category>) ... endif()` block."""
    pattern = r"^\s*if\(EAPPS_BUILD_%s\)\s*$(.*?)^\s*endif\(\)" % category
    return re.findall(pattern, text, re.M | re.S)


class TestSuiteLinksBuiltApps(unittest.TestCase):
    def test_every_built_app_is_linked_under_the_same_option(self):
        root, suite = read("CMakeLists.txt"), read("apps/suite/CMakeLists.txt")
        for category in CATEGORIES:
            built = set(re.findall(
                r"add_subdirectory\(apps/(\w+)\)", "".join(blocks(root, category))))
            linked = set(" ".join(re.findall(
                r"list\(APPEND SUITE_LINK_LIBS([^)]*)\)",
                "".join(blocks(suite, category)))).split())
            with self.subTest(category=category):
                self.assertTrue(built, "no apps found in CMakeLists.txt")
                self.assertEqual(built - linked - KNOWN.get(category, set()), set())

    def test_every_linked_app_has_an_install_rule(self):
        suite = read("apps/suite/CMakeLists.txt")
        linked = set(" ".join(re.findall(
            r"list\(APPEND SUITE_LINK_LIBS([^)]*)\)", suite)).split())
        apps = {a for a in linked if os.path.isdir(os.path.join(ROOT, "apps", a))}
        installed = set(" ".join(re.findall(r"foreach\(app([^)]*)\)", suite)).split())
        installed |= set(re.findall(r"install\(TARGETS (\w+)_standalone", suite))
        self.assertTrue(apps)
        self.assertEqual(apps - installed, set())


if __name__ == "__main__":
    unittest.main()
