"""release-native.yml names its packages after the tag it releases."""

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


VALUES = {
    "inputs.tag": "v0.2.0",
    "github.ref_name": "master",
    "matrix.platform": "linux-x64",
    "matrix.ext": "tar.gz",
}


def test_suite_package_is_named_after_the_tag(tmp_path):
    (tmp_path / "build/apps").mkdir(parents=True)
    script = step(load("release-native.yml")["jobs"]["build-suite"], "Package Suite (Unix)")["run"]
    subprocess.run(["bash", "-e", "-c", fill(script, VALUES)], cwd=tmp_path, check=True)
    assert [p.name for p in tmp_path.glob("*.tar.gz")] == ["eapps-suite-v0.2.0-linux-x64.tar.gz"]


def test_no_package_uses_the_branch_name():
    scripts = [s["run"] for j in load("release-native.yml")["jobs"].values() for s in j["steps"] if "run" in s]
    assert not [s for s in scripts if "github.ref_name" in s]
