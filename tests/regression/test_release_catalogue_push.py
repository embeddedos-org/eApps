"""The jobs that update data/apps.json after a tagged release can push it.

A tag checkout leaves HEAD detached, where a plain `git push` fails. Each job's
scripts run here in a clone of a local bare repository.
"""

import json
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


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.mark.parametrize("workflow, job, parse, tag", [
    ("build-mobile.yml", "release", "parse", "eride-v2.0.0"),
    ("build-desktop.yml", "release", "parse", "ebrowser-v2.0.0"),
    ("release-app.yml", "update-catalog", "parse-tag", "eride-v2.0.0"),
])
def test_new_version_reaches_master(tmp_path, workflow, job, parse, tag):
    app = tag.split("-v")[0]
    seed, origin, work = tmp_path / "seed", tmp_path / "origin.git", tmp_path / "work"
    (seed / "data").mkdir(parents=True)
    (seed / "data/apps.json").write_text(json.dumps({"meta": {}, "apps": [{"id": app, "version": "1.0.0"}]}))
    git(seed, "init", "-q", "-b", "master")
    git(seed, "add", ".")
    git(seed, "commit", "-q", "-m", "seed")
    git(seed, "tag", tag)
    git(tmp_path, "clone", "-q", "--bare", str(seed), str(origin))
    git(tmp_path, "clone", "-q", str(origin), str(work))

    values = {f"needs.{parse}.outputs.app_id": app, f"needs.{parse}.outputs.version": "2.0.0"}
    for step in load(workflow)["jobs"][job]["steps"]:
        if step.get("uses", "").startswith("actions/checkout@"):
            git(work, "checkout", "-q", (step.get("with") or {}).get("ref") or f"refs/tags/{tag}")
        elif "run" in step:
            done = subprocess.run(["bash", "-e", "-c", fill(step["run"], values)], cwd=work,
                                  capture_output=True, text=True)
            assert done.returncode == 0, done.stderr
    data = json.loads(git(origin, "show", "master:data/apps.json"))
    assert data["apps"][0]["version"] == "2.0.0"
