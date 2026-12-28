"""Regression test: desktop-apps/ebrowser/CMakeLists.txt must parse.

Its first line held the two characters ``\\n`` between the two commands
instead of a line break, so ``cmake -S desktop-apps/ebrowser`` stopped with
"Parse error. Expected a command name".
"""

import os
import shutil
import subprocess
import tempfile
import unittest

SOURCE = os.path.normpath(os.path.join(
    os.path.dirname(__file__), os.pardir, "desktop-apps", "ebrowser",
))
CMAKELISTS = os.path.join(SOURCE, "CMakeLists.txt")


class EbrowserCMakeListsTest(unittest.TestCase):
    def test_has_real_line_breaks(self):
        with open(CMAKELISTS, encoding="utf-8") as f:
            self.assertGreater(len(f.read().splitlines()), 1)

    @unittest.skipIf(shutil.which("cmake") is None, "cmake not installed")
    def test_configures(self):
        with tempfile.TemporaryDirectory() as build:
            result = subprocess.run(
                ["cmake", "-S", SOURCE, "-B", build],
                capture_output=True, text=True, timeout=300,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
