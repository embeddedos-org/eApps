"""Every job that signs with keyless cosign may request the OIDC token it needs."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def signing_jobs():
    for path in sorted(WORKFLOWS.glob("*.yml")):
        workflow = load(path.name)
        for name, job in workflow["jobs"].items():
            if any("cosign sign-blob" in s.get("run", "") for s in job.get("steps", [])):
                # A job's own permissions replace the workflow's.
                yield pytest.param(job.get("permissions", workflow.get("permissions")), id=f"{path.name}:{name}")


@pytest.mark.parametrize("permissions", signing_jobs())
def test_signing_job_can_request_a_token(permissions):
    assert permissions.get("id-token") == "write"
    assert permissions.get("contents") == "write"  # it also creates the release
