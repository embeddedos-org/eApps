"""Every JSON file under data/ parses.

data/ is deployed as-is with the storefront (deploy-marketplace.yml), so a file
there that is not valid JSON breaks any reader that loads it.
"""
import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


class DataJsonTest(unittest.TestCase):
    def test_every_data_json_file_parses(self):
        files = sorted(DATA.glob("*.json"))
        self.assertTrue(files, f"no JSON files under {DATA}")
        for path in files:
            with self.subTest(file=path.name):
                with open(path, encoding="utf-8") as f:
                    json.load(f)


if __name__ == "__main__":
    unittest.main()
