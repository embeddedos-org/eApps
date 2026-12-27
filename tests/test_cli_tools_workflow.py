"""
build-cli-tools.yml: a failing install or a failing test stops the build.

The shell of the install and test steps is taken from the workflow and run the
way GitHub Actions runs it (bash -e), with stand-ins for pip, python, npm and
npx on the PATH that end with a chosen exit status. Skipped without bash.
"""

import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "build-cli-tools.yml"
BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None or os.name == "nt", reason="needs bash")


def step(job, name):
    """The shell of one step, read as text so that the test needs no YAML library."""
    text = WORKFLOW.read_text(encoding="utf-8")
    body = re.search(rf"^  {job}:\n(.*?)(?=^  \S|\Z)", text, re.MULTILINE | re.DOTALL).group(1)
    found = re.search(rf"^      - name: {name}\n(.*?)(?=^      - |\Z)", body, re.MULTILINE | re.DOTALL)
    run = re.search(
        r"^        run: (?:\|\n((?:          .*\n|\n)+)|(.*)\n)", found.group(1), re.MULTILINE)
    return textwrap.dedent(run.group(1)) if run.group(1) else run.group(2)


def status(tmp_path, script, **codes):
    """Run the script with a stand-in for each command and return its exit status."""
    for name in ("pip", "python", "npm", "npx"):
        tool = tmp_path / name
        tool.write_text(f"#!/bin/sh\nexit {codes.get(name, 0)}\n", encoding="utf-8")
        tool.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    return subprocess.run([BASH, "-e", "-c", script], env=env, check=False, timeout=60).returncode


@pytest.mark.parametrize("pytest_status, expected", [
    (0, 0),  # tests passed
    (1, 1),  # a test failed
    (2, 2),  # a test file could not be loaded
    (5, 0),  # the tool has no tests
])
def test_python_tool_tests(tmp_path, pytest_status, expected):
    assert status(tmp_path, step("build-python", "Run tests"), python=pytest_status) == expected


def test_python_tool_install_failure_stops_the_build(tmp_path):
    assert status(tmp_path, step("build-python", "Run tests"), pip=1) != 0


@pytest.mark.parametrize("name, codes, passes", [
    ("Install dependencies", {}, True),
    ("Install dependencies", {"npm": 1}, False),
    ("Run tests", {}, True),
    ("Run tests", {"npx": 1}, False),
])
def test_node_tool_steps(tmp_path, name, codes, passes):
    assert (status(tmp_path, step("build-node", name), **codes) == 0) is passes
