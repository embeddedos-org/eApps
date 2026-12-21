"""Regression test for issue #154: the eOffice browser builds must write a
version browsers accept.

build-chrome-eoffice and build-firefox-eoffice in
.github/workflows/build-browser-extensions.yml run on master pushes as well as
on tags. On a branch the tag prefix does not strip, and the step used to set
the manifest version to "0.0.0-dev", which Chrome and Firefox reject (Chrome:
one to four dot-separated integers). This runs each step's shell script, as
written in the workflow, against a copy of extensions/browser with `zip` and
`web-ext` stubbed out, and checks the version it leaves in manifest.json.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "build-browser-extensions.yml"
SOURCE = ROOT / "extensions" / "browser"

# Chrome: 1-4 dot-separated integers, each 0-65535, no leading zeros.
CHROME_VERSION_RE = re.compile(r"^(0|[1-9]\d{0,4})(\.(0|[1-9]\d{0,4})){0,3}$")

STEPS = [
    ("build-chrome-eoffice", "Build Chrome extension", "eoffice-chrome-v"),
    ("build-firefox-eoffice", "Build Firefox extension (.xpi)", "eoffice-firefox-v"),
]

pytestmark = pytest.mark.skipif(
    not (shutil.which("bash") and shutil.which("jq")),
    reason="bash and jq are needed to run the workflow step",
)


def _step_script(job, step_name):
    with open(WORKFLOW, encoding="utf-8") as f:
        wf = yaml.safe_load(f)
    for step in wf["jobs"][job]["steps"]:
        if step.get("name") == step_name:
            return step["run"]
    raise AssertionError(f"{job}: step {step_name!r} not found")


def _run_step(tmp_path, job, step_name, ref_name):
    work = tmp_path / "extensions" / "browser"
    shutil.copytree(SOURCE, work)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for tool in ("zip", "web-ext"):
        stub = stubs / tool
        stub.write_text("#!/bin/sh\nexit 0\n")
        stub.chmod(0o755)
    env = dict(os.environ, GITHUB_REF_NAME=ref_name,
               PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}")
    result = subprocess.run(
        ["bash", "-e", "-c", _step_script(job, step_name)],
        cwd=work, env=env, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    with open(work / "manifest.json", encoding="utf-8") as f:
        return json.load(f)["version"]


@pytest.mark.parametrize("job,step_name,prefix", STEPS, ids=[s[0] for s in STEPS])
def test_branch_build_writes_a_valid_version(tmp_path, job, step_name, prefix):
    version = _run_step(tmp_path, job, step_name, "master")
    assert CHROME_VERSION_RE.match(version), \
        f"{job}: a master build writes version {version!r}, which browsers reject"


@pytest.mark.parametrize("job,step_name,prefix", STEPS, ids=[s[0] for s in STEPS])
def test_tag_build_uses_the_tag_version(tmp_path, job, step_name, prefix):
    assert _run_step(tmp_path, job, step_name, f"{prefix}2.3.4") == "2.3.4"
