"""Regression: every Python CLI tool reports the version of its package.

Each cli-tools/<tool>/cli.py had "1.0.0" typed in twice while pyproject.toml
said 3.0.1, so an installed tool named the wrong release. The number is now
read from the installed package's metadata.

`click` is replaced by a small stand-in and the metadata lookup by a fake, so
the test needs neither third-party packages nor an installed tool.
"""
import importlib.metadata
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

CLI_TOOLS = Path(__file__).resolve().parent.parent / "cli-tools"
PROJECTS = sorted(CLI_TOOLS.glob("*/pyproject.toml"))


def fake_click(seen):
    """The parts of click the tools use; records versions and output in `seen`."""
    click = types.ModuleType("click")

    def group(*_args, **_kwargs):
        def wrap(func):
            func.command = lambda *_a, **_k: lambda sub: sub
            return func
        return wrap

    def version_option(version=None, **_kwargs):
        seen["version"] = version
        return lambda func: func

    click.group = group
    click.version_option = version_option
    click.echo = lambda text="", **_kwargs: seen.setdefault("echo", []).append(text)
    return click


def run_tool(project, installed):
    """Load the tool's cli.py, call `status`, and return what it reported."""
    seen = {}

    def lookup(name):
        if name not in installed:
            raise importlib.metadata.PackageNotFoundError(name)
        return installed[name]

    path = project.parent / "cli.py"
    module = types.ModuleType(project.parent.name + "_cli")
    with mock.patch.dict(sys.modules, {"click": fake_click(seen)}), \
            mock.patch.object(importlib.metadata, "version", lookup):
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
        module.status()
    return seen["version"], seen["echo"][0]


class TestCliToolsVersion(unittest.TestCase):
    def test_tools_found(self):
        self.assertEqual(len(PROJECTS), 14)

    def test_version_and_status_match_the_installed_package(self):
        for project in PROJECTS:
            text = project.read_text(encoding="utf-8")
            name = re.search(r'^name = "(.+)"$', text, re.M).group(1)
            number = re.search(r'^version = "(.+)"$', text, re.M).group(1)
            with self.subTest(tool=name):
                version, status = run_tool(project, {name: number})
                self.assertEqual(version, number)
                self.assertTrue(status.endswith(" v" + number), status)

    def test_a_tool_that_is_not_installed_still_starts(self):
        for project in PROJECTS:
            with self.subTest(tool=project.parent.name):
                version, _ = run_tool(project, {})
                self.assertEqual(version, "unknown (not installed)")


if __name__ == "__main__":
    unittest.main()
