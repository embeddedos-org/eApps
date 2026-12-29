"""build-web-apps.yml always deploys every web app.

A Pages deploy replaces the whole site, so deploying one app removes the others.
"""

import json
import os
import shutil
import re
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def fill(script, values):
    """Replace each ${{ expression }} with its value for this test."""
    return re.sub(r"\$\{\{\s*(.*?)\s*\}\}", lambda m: values.get(m.group(1), ""), script)


def step(job, name):
    return next(s for s in job["steps"] if s.get("name") == name)


@pytest.mark.skipif(not shutil.which("jq"), reason="jq is needed to run the step")
def test_every_app_is_deployed(tmp_path):
    script = step(load("build-web-apps.yml")["jobs"]["discover"], "Discover web apps")["run"]
    output = tmp_path / "output"
    subprocess.run(["bash", "-e", "-c", fill(script, {"inputs.app": "snake"})], cwd=ROOT, check=True,
                   env=dict(os.environ, GITHUB_OUTPUT=str(output)))
    found = dict(line.split("=", 1) for line in output.read_text().splitlines())
    apps = sorted(p.name for p in (ROOT / "web-apps").iterdir() if p.is_dir())
    assert sorted(json.loads(found["app_list"])) == apps
    assert sorted(json.loads(found["matrix"])["app"]) == apps
