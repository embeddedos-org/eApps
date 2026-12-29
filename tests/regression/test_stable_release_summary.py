"""stable-release.yml's summary shows each job's real result."""

import os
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


def test_summary_reports_every_job_result(tmp_path):
    jobs = load("stable-release.yml")["jobs"]
    summary = jobs["summary"]
    others = [name for name in jobs if name != "summary"]
    assert sorted(summary["needs"]) == sorted(others)
    # Give each job its own result, so a mixed-up row would show.
    values = {f"needs.{name}.result": f"result-of-{name}" for name in others}
    report = tmp_path / "summary.md"
    subprocess.run(["bash", "-e", "-c", fill(summary["steps"][0]["run"], values)], check=True,
                   env=dict(os.environ, GITHUB_STEP_SUMMARY=str(report)))
    text = report.read_text(encoding="utf-8")
    assert [name for name in others if f"result-of-{name} |" not in text] == []
    assert "Passed" not in text
