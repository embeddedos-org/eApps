"""Regression: every VS Code extension in dev-tools/ must have a usable tsconfig.json.

Each dev-tools/<tool>/vscode/package.json compiles with `tsc -p ./` and loads
"main": "./out/extension.js", but none of the 14 folders had a tsconfig.json,
so `npm run compile` stopped with TS5057 and the extension had nothing to load.

These tests check the configuration without running tsc, so they need no Node
and no network: the tsconfig parses, and compiling src/ into outDir produces
the file package.json names as "main". The compile-vscode-extensions job in
ci.yml runs the packaging script, which includes tsc, on every extension.
"""
import json
import unittest
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parent.parent
EXTENSIONS = sorted(p.parent for p in (REPO / "dev-tools").glob("*/vscode/package.json"))

# Every extension. A new one is added here, so that none escapes these checks.
TOOLS = {
    "ebot", "econverter", "efiles", "eftp", "enote", "epdf", "erunner", "eserial",
    "eslice", "essh", "etimer", "etools", "eviewer", "ezip",
}

PREPUBLISH = (
    "npm run compile && "
    "node -e \"require('fs').copyFileSync('../../../LICENSE','LICENSE')\""
)
IGNORED = ["src/**", "tsconfig.json", "package-lock.json", ".gitignore", "**/*.map"]


class TestVscodeTsconfig(unittest.TestCase):
    def test_extensions_found(self):
        self.assertEqual({ext.parent.name for ext in EXTENSIONS}, TOOLS)

    def test_tsconfig_present_and_parses(self):
        for ext in EXTENSIONS:
            with self.subTest(extension=ext.parent.name):
                path = ext / "tsconfig.json"
                self.assertTrue(path.is_file(), f"{path} missing")
                json.loads(path.read_text(encoding="utf-8"))

    def test_compile_output_matches_main(self):
        for ext in EXTENSIONS:
            with self.subTest(extension=ext.parent.name):
                path = ext / "tsconfig.json"
                if not path.is_file():
                    self.fail(f"{path} missing")
                options = json.loads(path.read_text(encoding="utf-8"))["compilerOptions"]
                package = json.loads((ext / "package.json").read_text(encoding="utf-8"))
                main = PurePosixPath(package["main"])
                out_dir = PurePosixPath(options["outDir"])
                root_dir = ext / options["rootDir"]
                # tsc writes <rootDir>/<rel>.ts to <outDir>/<rel>.js.
                self.assertTrue(
                    main.is_relative_to(out_dir), f"main {main} is not under outDir {out_dir}"
                )
                rel = main.relative_to(out_dir)
                source = root_dir / rel.with_suffix(".ts")
                self.assertTrue(source.is_file(), f"{main} would need {source}")
                self.assertEqual(options["module"].lower(), "commonjs")

    def test_packaging_compiles_and_adds_the_license(self):
        """out/ is not in git, so `vsce package` has to build it. The license is the repository's."""
        self.assertTrue((REPO / "LICENSE").is_file())
        for ext in EXTENSIONS:
            with self.subTest(extension=ext.parent.name):
                package = json.loads((ext / "package.json").read_text(encoding="utf-8"))
                self.assertEqual(package["scripts"].get("vscode:prepublish"), PREPUBLISH)
                self.assertEqual(package.get("license"), "SEE LICENSE IN LICENSE")

    def test_compiler_version_is_fixed(self):
        """Without a lock file, a range would let a new TypeScript release fail the CI job."""
        for ext in EXTENSIONS:
            with self.subTest(extension=ext.parent.name):
                package = json.loads((ext / "package.json").read_text(encoding="utf-8"))
                self.assertRegex(package["devDependencies"]["typescript"], r"^\d+\.\d+\.\d+$")

    def test_sources_are_not_packaged(self):
        for ext in EXTENSIONS:
            with self.subTest(extension=ext.parent.name):
                path = ext / ".vscodeignore"
                self.assertTrue(path.is_file(), f"{path} missing")
                lines = path.read_text(encoding="utf-8").splitlines()
                ignored = [line for line in lines if line and not line.startswith("#")]
                # The whole list: another pattern could leave out/extension.js out.
                self.assertEqual(ignored, IGNORED)


if __name__ == "__main__":
    unittest.main()
