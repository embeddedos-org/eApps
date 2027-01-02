"""
GitHub Actions workflows parse and only point at things that exist.

A workflow that is not valid YAML, a `run:` step that starts a script or test
file that was moved, a local `uses: ./...` that names a missing workflow or
action, a reusable-workflow call with an input the callee does not declare, or
a `needs:` naming a job that is not there all fail only when the workflow next
runs, which for tag, schedule and release workflows can be weeks later.

Checked for every file in .github/workflows/:
  - it parses as YAML and has `on` and a non-empty `jobs` mapping;
  - each `needs:` names a job in the same workflow;
  - each local `uses: ./...` (job or step) exists; a local reusable workflow
    declares `on: workflow_call`, accepts every `with:` key passed to it, and
    gets every input it marks required;
  - each script or test file started from a `run:` step by python/python3,
    pytest, bash, sh or node exists, resolved against the step's
    working-directory and any plain `cd <dir>` earlier in the same step.

Paths built from `${{ }}` expressions or shell variables cannot be resolved
statically and are skipped. Needs PyYAML; skipped when it is not installed.
"""

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))

SCRIPT = re.compile(
    r"(?:^|[\s;&|(])(?:python3?(?:\s+-[A-Za-z]+)*|pytest|bash|sh|node)\s+"
    r"(?:-m\s+pytest\s+)?((?:\./|\.\./)?[\w./-]+\.(?:py|sh|js|mjs|cjs))\b"
)
CD = re.compile(r"(?:^|[;&|]\s*|\n\s*)cd\s+([\w./-]+)\s*(?:$|&&|;|\n)", re.M)


def load(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def triggers(doc):
    # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
    return doc.get("on", doc.get(True))


def script_paths(run):
    """(path, directory it is relative to) for scripts a run: block starts."""
    found = []
    cwd = ""
    for line in run.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        for match in CD.finditer(stripped):
            target = match.group(1)
            cwd = str(Path(cwd, target)) if not target.startswith("/") else target
        for match in SCRIPT.finditer(stripped):
            found.append((match.group(1), cwd))
    return found


def problems_in(path, root=ROOT):
    doc = load(path)
    name = path.name
    out = []
    if not isinstance(doc, dict):
        return [f"{name}: not a YAML mapping"]
    if triggers(doc) is None:
        out.append(f"{name}: no `on:` triggers")
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return out + [f"{name}: no jobs"]

    for job_id, job in jobs.items():
        needs = job.get("needs") or []
        for need in [needs] if isinstance(needs, str) else needs:
            if need not in jobs:
                out.append(f"{name}: job {job_id} needs unknown job {need}")

        uses = job.get("uses")
        if isinstance(uses, str) and uses.startswith("./"):
            out += check_reusable_call(name, job_id, job, root / uses.split("@")[0], root)

        job_wd = ((job.get("defaults") or {}).get("run") or {}).get("working-directory", "")
        for index, step in enumerate(job.get("steps") or []):
            where = f"{name}: job {job_id} step {step.get('name', index)}"
            step_uses = step.get("uses")
            if isinstance(step_uses, str) and step_uses.startswith("./"):
                if not (root / step_uses).exists():
                    out.append(f"{where}: uses missing {step_uses}")
            run = step.get("run")
            if not isinstance(run, str):
                continue
            wd = step.get("working-directory", job_wd) or ""
            if "${{" in wd or "$" in wd:
                continue
            for script, cd in script_paths(run):
                if "$" in cd:
                    continue
                if not (root / wd / cd / script).exists():
                    shown = "/".join(p for p in (wd, cd, script) if p)
                    out.append(f"{where}: runs missing {shown}")
    return out


def check_reusable_call(name, job_id, job, target, root):
    where = f"{name}: job {job_id}"
    if not target.exists():
        return [f"{where}: calls missing {target.relative_to(root).as_posix()}"]
    on = triggers(load(target))
    if not isinstance(on, dict) or "workflow_call" not in on:
        return [f"{where}: {target.name} has no `on: workflow_call`"]
    declared = (on.get("workflow_call") or {}).get("inputs") or {}
    passed = job.get("with") or {}
    out = [f"{where}: passes undeclared input {k}" for k in passed if k not in declared]
    out += [
        f"{where}: does not pass required input {k}"
        for k, spec in declared.items()
        if (spec or {}).get("required") and k not in passed
    ]
    return out


def test_workflows_found():
    assert len(WORKFLOWS) >= 10
    assert any(p.name == "ci.yml" for p in WORKFLOWS)


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_parses_and_references_exist(path):
    found = problems_in(path)
    assert not found, "\n".join(found)


# --- the checker on small workflows ---------------------------------------


@pytest.fixture
def repo(tmp_path):
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_ok.py").write_text("", encoding="utf-8")
    (tmp_path / "promo").mkdir()
    (tmp_path / "promo" / "gen.py").write_text("", encoding="utf-8")
    return tmp_path


def problems(repo, body, name="w.yml"):
    path = repo / ".github" / "workflows" / name
    path.write_text(body, encoding="utf-8")
    return problems_in(path, repo)


GOOD = """
on: [push]
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: python3 -m pytest tests/test_ok.py -v
      - run: |
          cd promo
          python gen.py
      - working-directory: promo
        run: python gen.py
      - run: python3 ${{ matrix.script }}.py
  b:
    needs: a
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""


def test_checker_accepts_a_good_workflow(repo):
    assert problems(repo, GOOD) == []


def test_checker_reports_a_missing_test_file(repo):
    body = GOOD.replace("tests/test_ok.py", "tests/test_moved.py")
    assert problems(repo, body) == ["w.yml: job a step 0: runs missing tests/test_moved.py"]


def test_checker_follows_cd_and_working_directory(repo):
    body = GOOD.replace("python gen.py", "python other.py")
    assert problems(repo, body) == [
        "w.yml: job a step 1: runs missing promo/other.py",
        "w.yml: job a step 2: runs missing promo/other.py",
    ]


def test_checker_reports_unknown_needs(repo):
    body = GOOD.replace("needs: a", "needs: [a, build]")
    assert problems(repo, body) == ["w.yml: job b needs unknown job build"]


def test_checker_reports_missing_triggers_and_jobs(repo):
    assert problems(repo, "name: x\n") == ["w.yml: no `on:` triggers", "w.yml: no jobs"]


def test_checker_checks_reusable_workflow_inputs(repo):
    callee = """
on:
  workflow_call:
    inputs:
      app: {type: string, required: true}
jobs:
  x:
    runs-on: ubuntu-latest
    steps: [{run: echo}]
"""
    problems(repo, callee, name="callee.yml")
    caller = """
on: [push]
jobs:
  ok:
    uses: ./.github/workflows/callee.yml
    with: {app: one}
  bad:
    uses: ./.github/workflows/callee.yml
    with: {tool: one}
  gone:
    uses: ./.github/workflows/missing.yml
"""
    assert problems(repo, caller) == [
        "w.yml: job bad: passes undeclared input tool",
        "w.yml: job bad: does not pass required input app",
        "w.yml: job gone: calls missing .github/workflows/missing.yml",
    ]
