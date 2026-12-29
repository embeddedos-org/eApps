"""A manual release-suite.yml run has no tag, so it must not create a release."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def test_release_job_needs_a_tag():
    job = load("release-suite.yml")["jobs"]["create-release"]
    assert job.get("if") == "startsWith(github.ref, 'refs/tags/')"


def test_manual_runs_still_build():
    workflow = load("release-suite.yml")
    # PyYAML reads the key `on` as True.
    assert "workflow_dispatch" in workflow[True]
    assert "if" not in workflow["jobs"]["build-release"]
