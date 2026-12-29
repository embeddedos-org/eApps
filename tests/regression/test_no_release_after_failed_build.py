"""The release jobs do not publish when a job they need has failed."""

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


JOBS = [
    ("build-desktop.yml", "release"),
    ("build-enterprise.yml", "release"),
    ("build-browser-extensions.yml", "release"),
    ("build-cli-tools.yml", "release"),
    ("release-app.yml", "create-release"),
]


def runs(workflow, name, results, ref="refs/tags/app-v1.0.0"):
    """Evaluate the job's `if:` for the given results of the jobs it needs."""
    job = load(workflow)["jobs"][name]
    results = {**dict.fromkeys(job["needs"], "skipped"), **results}
    code = str(job["if"])
    code = re.sub(r"contains\(needs\.\*\.result, '(\w+)'\)", lambda m: str(m[1] in results.values()), code)
    code = re.sub(r"startsWith\(github\.ref, '([^']+)'\)", lambda m: str(ref.startswith(m[1])), code)
    code = code.replace("always()", "True").replace("cancelled()", "False")
    code = code.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
    assert re.fullmatch(r"(True|False|and|or|not|[()\s])+", code), f"cannot evaluate {code!r}"
    return eval(code)


@pytest.mark.parametrize("workflow, name", JOBS)
def test_release_depends_on_the_builds(workflow, name):
    first, *_, last = load(workflow)["jobs"][name]["needs"]
    # Jobs for other apps are skipped; that must not stop a release.
    assert runs(workflow, name, {first: "success"})
    assert not runs(workflow, name, {first: "success", last: "failure"})
    assert not runs(workflow, name, {first: "failure"})
