"""Regression test: the build commands in the contributor docs must match CMake.

CONTRIBUTING.md and docs/wiki/Development.md told contributors to pass
``-DEAPPS_PORT=sdl2`` (an option nothing reads) and to build a ``cppcheck``
target that did not exist because ``cmake/cppcheck.cmake`` was never
included from the top-level CMakeLists.txt.
"""

import os
import re
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir))
DOCS = ["CONTRIBUTING.md", os.path.join("docs", "wiki", "Development.md")]


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def _cmake_sources():
    """Top-level CMakeLists.txt plus every cmake/*.cmake file it includes."""
    top = _read("CMakeLists.txt")
    texts = [top]
    for inc in re.findall(r"include\(\$\{CMAKE_CURRENT_SOURCE_DIR\}/(cmake/[\w.-]+\.cmake)\)", top):
        texts.append(_read(inc))
    return "\n".join(texts)


class ContributingCommandsTest(unittest.TestCase):
    def test_eapps_options_are_defined(self):
        cmake = _cmake_sources()
        defined = set(re.findall(r"option\((EAPPS_\w+)", cmake))
        for doc in DOCS:
            for name in re.findall(r"-D(EAPPS_\w+)=", _read(doc)):
                with self.subTest(doc=doc, option=name):
                    self.assertIn(name, defined)

    def test_documented_targets_exist(self):
        cmake = _cmake_sources()
        for doc in DOCS:
            for target in re.findall(r"--target (\w+)", _read(doc)):
                with self.subTest(doc=doc, target=target):
                    self.assertTrue(
                        re.search(r"add_custom_target\(%s\b" % target, cmake),
                        "no add_custom_target(%s) reachable from CMakeLists.txt" % target)


if __name__ == "__main__":
    unittest.main()
