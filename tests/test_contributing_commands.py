"""Regression test: the build commands in the docs must match CMake.

CONTRIBUTING.md, docs/wiki/Development.md, docs/site/index.html and the bug
report template told people to pass ``-DEAPPS_PORT=sdl2`` (an option nothing
reads), and the first two to build a ``cppcheck`` target that did not exist
because ``cmake/cppcheck.cmake`` was never included from the top-level
CMakeLists.txt.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir))
SKIP_DIRS = {".git", "build", "extern", "node_modules"}


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def _docs():
    """Every .md and .html file that shows an eApps CMake option or a build target."""
    found = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            rel = os.path.relpath(os.path.join(folder, name), ROOT)
            # The changelog also names options that are gone.
            if name.endswith((".md", ".html")) and rel != "CHANGELOG.md":
                if re.search(r"-DEAPPS_|--build \S+ --target ", _read(rel)):
                    found.append(rel)
    return sorted(found)


DOCS = _docs()


def _cmake_sources():
    """Top-level CMakeLists.txt plus every cmake/*.cmake file it includes."""
    top = _read("CMakeLists.txt")
    texts = [top]
    for inc in re.findall(r"include\(\$\{CMAKE_CURRENT_SOURCE_DIR\}/(cmake/[\w.-]+\.cmake)\)", top):
        texts.append(_read(inc))
    return "\n".join(texts)


class ContributingCommandsTest(unittest.TestCase):
    def test_the_docs_are_found(self):
        self.assertIn("CONTRIBUTING.md", DOCS)
        self.assertIn(os.path.join("docs", "wiki", "Development.md"), DOCS)

    def test_eapps_options_are_defined(self):
        cmake = _cmake_sources()
        defined = set(re.findall(r"option\((EAPPS_\w+)", cmake))
        for doc in DOCS:
            for name in re.findall(r"-D(EAPPS_\w+)=", _read(doc)):
                with self.subTest(doc=doc, option=name):
                    self.assertIn(name, defined)

    def test_documented_targets_exist(self):
        # Reads the text only: a target inside an if() counts as defined.
        cmake = _cmake_sources()
        for doc in DOCS:
            for target in re.findall(r"--target (\w+)", _read(doc)):
                with self.subTest(doc=doc, target=target):
                    self.assertTrue(
                        re.search(r"add_custom_target\(%s\b" % target, cmake),
                        "no add_custom_target(%s) in CMakeLists.txt or a cmake/*.cmake "
                        "file it includes" % target)

    @unittest.skipIf(shutil.which("cmake") is None, "cmake not installed")
    def test_asking_for_cppcheck_without_cppcheck_fails(self):
        """A warning would leave the documented target undefined."""
        for enabled, code in (("ON", 1), ("OFF", 0)):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as tmp:
                script = os.path.join(tmp, "check.cmake")
                with open(script, "w", encoding="utf-8") as f:
                    f.write("function(find_program var)\n"
                            "  set(${var} ${var}-NOTFOUND PARENT_SCOPE)\n"
                            "endfunction()\n"
                            "set(EAPPS_ENABLE_CPPCHECK %s CACHE BOOL \"\")\n"
                            "include(\"%s/cmake/cppcheck.cmake\")\n"
                            % (enabled, ROOT.replace(os.sep, "/")))
                result = subprocess.run(["cmake", "-P", script], capture_output=True,
                                        text=True, timeout=60)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual("cppcheck not found" in result.stderr, code == 1)


if __name__ == "__main__":
    unittest.main()
