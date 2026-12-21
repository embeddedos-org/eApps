"""Regression test: extensions/github/app.yml must be valid YAML.

The file was written as one physical line with the two characters ``\\n``
where the line breaks belong, so YAML parsers stopped at
"mapping values are not allowed here".
"""

import os
import unittest

try:
    import yaml
except ImportError:  # PyYAML is not installed in every environment.
    yaml = None

APP_YML = os.path.normpath(os.path.join(
    os.path.dirname(__file__), os.pardir,
    "extensions", "github", "app.yml",
))


class GithubAppYmlTest(unittest.TestCase):
    def test_no_literal_backslash_n(self):
        with open(APP_YML, encoding="utf-8") as f:
            self.assertNotIn("\\n", f.read())

    @unittest.skipIf(yaml is None, "PyYAML not installed")
    def test_parses_as_yaml(self):
        with open(APP_YML, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        self.assertEqual(data["name"], "eOffice GitHub App")
        self.assertEqual(data["jobs"]["check"]["runs-on"], "ubuntu-latest")


if __name__ == "__main__":
    unittest.main()
