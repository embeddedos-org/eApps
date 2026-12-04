"""Regression: generate_apps_json must include meta.total_apps.

The validator (validate_apps.py) requires meta.total_apps to be an
integer matching the actual app count.  The generator omits this field,
so a freshly generated apps.json fails the project's own validation.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


class TestGeneratorMetaTotalApps(unittest.TestCase):
    def test_generated_json_has_total_apps(self):
        """Run the generator and check that meta.total_apps is set."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "generate_apps_json.py")],
            capture_output=True, text=True,
            cwd=str(SCRIPTS.parent),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        apps_json = SCRIPTS.parent / "data" / "apps.json"
        data = json.loads(apps_json.read_text(encoding="utf-8"))

        self.assertIn("total_apps", data["meta"],
                       "meta.total_apps missing from generated apps.json")
        self.assertIsInstance(data["meta"]["total_apps"], int)
        actual = len(data.get("apps", []))
        self.assertEqual(data["meta"]["total_apps"], actual,
                         f"total_apps={data['meta']['total_apps']} != {actual} apps")

    def test_validator_passes_on_generated_json(self):
        """The generator's output must pass the project's own validator."""
        # First generate
        subprocess.run(
            [sys.executable, str(SCRIPTS / "generate_apps_json.py")],
            capture_output=True, text=True,
            cwd=str(SCRIPTS.parent),
        )
        # Then validate
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_apps.py")],
            capture_output=True, text=True,
            cwd=str(SCRIPTS.parent),
        )
        self.assertEqual(result.returncode, 0,
                         f"Validator failed: {result.stdout}\n{result.stderr}")


if __name__ == "__main__":
    unittest.main()
