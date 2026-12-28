"""Regression: every Python tool in cli-tools/ must be buildable and installable.

Each cli-tools/<tool>/pyproject.toml named the build backend
"setuptools.backends._legacy:_Backend", a module setuptools does not ship, so
`pip wheel` stopped with ModuleNotFoundError before building anything. Each
console script pointed at "<tool>.cli:main" while cli.py sits at the top of the
tool's folder with no <tool>/ package, so even a successful build would have
installed a script that could not import its module.

These tests read the metadata only, so they need no network and no third-party
packages. The build-cli-tools job in ci.yml builds and installs every tool.
Python 3.11+ is needed for tomllib.
"""
import ast
import importlib.util
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CLI_TOOLS = REPO / "cli-tools"

# Every Python tool. A new one is added here, so that none escapes these checks.
TOOLS = {
    "ecleaner", "efiles", "eftp", "eguard", "epdf", "eremote", "eserial", "eslice",
    "essh", "etunnel", "evnc", "evpn", "ewifi", "ezip",
}

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None


def _module_file(tool_dir, setuptools_cfg, module):
    """Map a dotted module name to the file setuptools would install for it."""
    package, _, rest = module.partition(".")
    package_dir = setuptools_cfg.get("package-dir", {})
    if package not in setuptools_cfg.get("packages", []) or not rest:
        return None
    base = tool_dir / package_dir.get(package, package)
    return base.joinpath(*rest.split(".")).with_suffix(".py")


@unittest.skipIf(tomllib is None, "tomllib needs Python 3.11+")
class TestCliToolsPackaging(unittest.TestCase):
    def setUp(self):
        self.projects = sorted(CLI_TOOLS.glob("*/pyproject.toml"))

    def _load(self, path):
        with path.open("rb") as fh:
            return tomllib.load(fh)

    def test_python_tools_found(self):
        self.assertEqual({p.parent.name for p in self.projects}, TOOLS)

    def test_build_backend_is_importable(self):
        for path in self.projects:
            with self.subTest(tool=path.parent.name):
                backend = self._load(path)["build-system"]["build-backend"]
                self.assertEqual(backend, "setuptools.build_meta")
                # Where setuptools is installed, also check the module is real.
                if importlib.util.find_spec("setuptools") is not None:
                    self.assertIsNotNone(
                        importlib.util.find_spec(backend.partition(":")[0]), backend
                    )

    def test_license_is_an_spdx_string(self):
        """setuptools deprecated `license = {text = ...}`, with a deadline of 2027-02-18."""
        for path in self.projects:
            with self.subTest(tool=path.parent.name):
                data = self._load(path)
                self.assertIsInstance(data["project"]["license"], str)
                # The first setuptools that reads the string
                self.assertEqual(data["build-system"]["requires"], ["setuptools>=77.0"])

    def test_console_scripts_resolve_to_main(self):
        for path in self.projects:
            tool_dir = path.parent
            data = self._load(path)
            setuptools_cfg = data.get("tool", {}).get("setuptools", {})
            scripts = data["project"]["scripts"]
            self.assertTrue(scripts, f"{tool_dir.name}: no console script")
            for name, target in scripts.items():
                with self.subTest(tool=tool_dir.name, script=name):
                    module, _, func = target.partition(":")
                    source = _module_file(tool_dir, setuptools_cfg, module)
                    self.assertIsNotNone(
                        source, f"{target}: package not listed in [tool.setuptools]"
                    )
                    self.assertTrue(source.is_file(), f"{target}: {source} missing")
                    tree = ast.parse(source.read_text(encoding="utf-8"))
                    defined = {
                        node.name
                        for node in tree.body
                        if isinstance(node, ast.FunctionDef)
                    }
                    self.assertIn(func, defined, f"{target}: no {func}() in {source}")


if __name__ == "__main__":
    unittest.main()
