"""Regression: generate_apps_json must include meta.total_apps.

The validator (validate_apps.py) requires meta.total_apps to be an
integer matching the actual app count.  The generator omitted this field,
so a freshly generated apps.json failed the project's own validation.

These tests run the generator in a temporary working directory. The
generator writes the literal relative path "data/apps.json" (line 343)
and reads nothing from the repository, so giving it a different cwd is
enough to isolate it completely. That matters here: the generator does
NOT reproduce the checked-in catalogue -- it currently emits 114 apps in
8 categories while data/apps.json holds 124 apps in 12 categories -- so a
test that let it write into the repo would silently destroy the catalogue
and any local edits to it.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GENERATOR = REPO / "scripts" / "generate_apps_json.py"
VALIDATOR = REPO / "scripts" / "validate_apps.py"


class TestGeneratorMetaTotalApps(unittest.TestCase):
    def _generate(self):
        """Run the generator into a throwaway cwd and return its apps.json path.

        Returns the parsed document. Fails the test if the generator exits
        non-zero or produces no file, so a broken generator cannot be
        mistaken for a passing regression test.
        """
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out_dir = Path(tmp.name)
        (out_dir / "data").mkdir()

        result = subprocess.run(
            [sys.executable, str(GENERATOR)],
            capture_output=True, text=True, cwd=str(out_dir),
        )
        self.assertEqual(result.returncode, 0,
                         f"generator failed:\n{result.stdout}\n{result.stderr}")

        produced = out_dir / "data" / "apps.json"
        self.assertTrue(produced.is_file(),
                        "generator exited 0 but wrote no data/apps.json")
        return produced

    def test_a_catalogue_with_more_in_it_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "data" / "apps.json"
            target.parent.mkdir()
            before = (REPO / "data" / "apps.json").read_bytes()
            target.write_bytes(before)
            result = subprocess.run([sys.executable, str(GENERATOR)],
                                    capture_output=True, text=True, cwd=tmp)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("categories: extensions, health, mobile, web", result.stderr)
            self.assertEqual(target.read_bytes(), before)

    def test_its_own_output_can_be_generated_again(self):
        produced = self._generate()
        result = subprocess.run([sys.executable, str(GENERATOR)],
                                capture_output=True, text=True, cwd=str(produced.parent.parent))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_generated_json_has_total_apps(self):
        produced = self._generate()
        data = json.loads(produced.read_text(encoding="utf-8"))

        self.assertIn("total_apps", data["meta"],
                      "meta.total_apps missing from generated apps.json")
        self.assertIsInstance(data["meta"]["total_apps"], int)
        actual = len(data.get("apps", []))
        self.assertEqual(data["meta"]["total_apps"], actual,
                         f"total_apps={data['meta']['total_apps']} != {actual} apps")

    def test_validator_passes_on_generated_json(self):
        """The generator's output must pass the project's own validator.

        The validator is pointed at the generated file explicitly. Letting
        it default to the repo's data/apps.json would pass on the
        checked-in catalogue no matter what the generator produced.
        """
        produced = self._generate()
        result = subprocess.run(
            [sys.executable, str(VALIDATOR), str(produced)],
            capture_output=True, text=True, cwd=str(REPO),
        )
        self.assertEqual(result.returncode, 0,
                         f"validator failed: {result.stdout}\n{result.stderr}")

    def test_repo_catalogue_is_not_modified(self):
        """Guard the isolation itself.

        If someone later drops the temporary cwd, this fails instead of
        quietly rewriting 6691 lines of data/apps.json.
        """
        catalogue = REPO / "data" / "apps.json"
        before = catalogue.read_bytes()
        self._generate()
        self.assertEqual(catalogue.read_bytes(), before,
                         "running the generator modified the checked-in catalogue")


if __name__ == "__main__":
    unittest.main()
