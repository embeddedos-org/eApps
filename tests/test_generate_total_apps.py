# SPDX-License-Identifier: MIT
"""Regression: generate_apps_json must set meta.total_apps."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / "scripts" / "generate_apps_json.py"
VALIDATOR = REPO / "scripts" / "validate_apps.py"


class TestGenerateTotalApps(unittest.TestCase):
    def test_generated_file_has_total_apps(self):
        """Running the generator must produce a file with meta.total_apps."""
        subprocess.run(
            [sys.executable, str(GENERATOR)],
            cwd=str(REPO),
            check=True,
            capture_output=True,
        )
        data = json.loads((REPO / "data" / "apps.json").read_text("utf-8"))
        total = data.get("meta", {}).get("total_apps")
        self.assertIsInstance(total, int, "meta.total_apps must be an integer")
        self.assertEqual(total, len(data["apps"]),
                         "meta.total_apps must match the number of apps")

    def test_generated_file_passes_validation(self):
        """Running the generator then the validator must exit 0."""
        subprocess.run(
            [sys.executable, str(GENERATOR)],
            cwd=str(REPO),
            check=True,
            capture_output=True,
        )
        result = subprocess.run(
            [sys.executable, str(VALIDATOR)],
            cwd=str(REPO),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, f"validator failed:\n{result.stdout}")


if __name__ == "__main__":
    unittest.main()
