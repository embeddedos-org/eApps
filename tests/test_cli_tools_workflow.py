"""
build-cli-tools.yml: a failing install or a failing test stops the build.

The shell of the install and test steps is taken from the workflow and run the
way GitHub Actions runs it (bash -e), with stand-ins for pip, python and npm on
the PATH that note how they were called and end with a chosen exit status. So
this checks which commands run and that a failure stops the step; the tools'
own tests do not run here. Skipped without bash.
"""

import json
import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "build-cli-tools.yml"
BASH = shutil.which("bash")
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")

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
    return run(tmp_path, script, **codes)[0]


def run(tmp_path, script, **codes):
    """Like status(), and also return the calls of the stand-ins, in order."""
    log = tmp_path / "calls.txt"
    log.write_text("", encoding="utf-8")
    for name in ("pip", "python", "npm"):
        tool = tmp_path / name
        tool.write_text(
            f'#!/bin/sh\necho "{name} $*" >> "{log}"\nexit {codes.get(name, 0)}\n',
            encoding="utf-8")
        tool.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    proc = subprocess.run([BASH, "-e", "-c", script], cwd=tmp_path, env=env, check=False, timeout=60)
    return proc.returncode, log.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("pytest_status, expected", [
    (0, 0),  # tests passed
    (1, 1),  # a test failed
    (2, 2),  # a test file could not be loaded
    (5, 0),  # the tool has no tests
])
def test_python_tool_tests(tmp_path, pytest_status, expected):
    assert status(tmp_path, step("build-python", "Run tests"), python=pytest_status) == expected


def test_python_tool_install_failure_stops_the_build(tmp_path):
    code, calls = run(tmp_path, step("build-python", "Run tests"), pip=1)
    assert code != 0
    assert calls == ["pip install -e . pytest"]


@pytest.mark.parametrize("npm_status", [0, 1])
def test_node_tool_install(tmp_path, npm_status):
    script = step("build-node", "Install dependencies")
    assert run(tmp_path, script, npm=npm_status) == (npm_status, ["npm install"])


JEST = "npm install --no-save --ignore-scripts jest@29.7.0"


def installed_jest(tmp_path):
    jest = tmp_path / "node_modules" / ".bin" / "jest"
    jest.parent.mkdir(parents=True)
    jest.write_text("#!/bin/sh\n", encoding="utf-8")
    jest.chmod(0o755)


@needs_node
@pytest.mark.parametrize("scripts, calls", [
    ({"test": "jest"}, [JEST, "npm test -- --passWithNoTests"]),
    ({"test": "jest --ci"}, [JEST, "npm test -- --passWithNoTests"]),
    ({"test": "vitest run"}, ["npm test"]),          # another runner is not bypassed
    ({"test": "node setup.js && jest"}, ["npm test"]),
    ({"start": "node index.js"}, []),                 # nothing to run
    (None, []),
])
def test_node_tool_runs_its_own_test_script(tmp_path, scripts, calls):
    package = {"name": "probe"} if scripts is None else {"name": "probe", "scripts": scripts}
    (tmp_path / "package.json").write_text(json.dumps(package), encoding="utf-8")
    assert run(tmp_path, step("build-node", "Run tests")) == (0, calls)


@needs_node
@pytest.mark.parametrize("test_script", ["jest", "vitest run"])
def test_node_tool_test_failure_stops_the_build(tmp_path, test_script):
    package = {"name": "probe", "scripts": {"test": test_script}}
    (tmp_path / "package.json").write_text(json.dumps(package), encoding="utf-8")
    installed_jest(tmp_path)  # so that the failing npm call is the test, not the install
    code, calls = run(tmp_path, step("build-node", "Run tests"), npm=1)
    assert code != 0
    assert [call.split(" --")[0] for call in calls] == ["npm test"]


@needs_node
def test_a_failing_jest_install_stops_the_build(tmp_path):
    package = {"name": "probe", "scripts": {"test": "jest"}}
    (tmp_path / "package.json").write_text(json.dumps(package), encoding="utf-8")
    code, calls = run(tmp_path, step("build-node", "Run tests"), npm=1)
    assert code != 0
    assert calls == [JEST]


@needs_node
def test_a_declared_jest_is_not_replaced(tmp_path):
    package = {"name": "probe", "scripts": {"test": "jest"}}
    (tmp_path / "package.json").write_text(json.dumps(package), encoding="utf-8")
    installed_jest(tmp_path)
    assert run(tmp_path, step("build-node", "Run tests")) == (0, ["npm test -- --passWithNoTests"])
