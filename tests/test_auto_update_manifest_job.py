"""Regression test for issue #155: the update-auto-update-manifest job in
.github/workflows/build-browser-extensions.yml must be able to push, and must
only write an update manifest for the browser whose tag was pushed.

The job runs only on tags. actions/checkout checks out github.ref unless the
step sets `ref`, and a tag checkout leaves HEAD detached, so the final
`git push` failed with "You are not currently on a branch". This test runs the
job's steps, as written in the workflow, in a clone of a local bare repository:
the checkout step is modelled (its `ref`, or a detached checkout of the tag),
the steps' `if:` conditions are evaluated for the tag, and the test then looks
at what reached the remote's master.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "build-browser-extensions.yml"
JOB = "update-auto-update-manifest"

pytestmark = pytest.mark.skipif(
    not (shutil.which("bash") and shutil.which("git")),
    reason="bash and git are needed to run the job's steps",
)

STARTS_WITH = re.compile(r"startsWith\(github\.ref, '([^']*)'\)")


def _condition_holds(expr, ref):
    """Evaluate the `if:` forms this job uses: startsWith(github.ref, '...')
    terms joined by `||`."""
    if expr is None:
        return True
    terms = [t.strip() for t in expr.split("||")]
    for term in terms:
        m = STARTS_WITH.fullmatch(term)
        assert m, f"unsupported if: expression {expr!r}"
        if ref.startswith(m.group(1)):
            return True
    return False


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout.strip()


def _run_job(tmp_path, tag):
    with open(WORKFLOW, encoding="utf-8") as f:
        job = yaml.safe_load(f)["jobs"][JOB]
    ref = f"refs/tags/{tag}"
    if not _condition_holds(job.get("if"), ref):
        return None

    seed = tmp_path / "seed"
    seed.mkdir()
    shutil.copytree(ROOT / "updates", seed / "updates")
    _git(seed, "init", "-q", "-b", "master")
    _git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    _git(seed, "-c", "user.name=t", "-c", "user.email=t@t",
         "commit", "-q", "-m", "seed")
    _git(seed, "tag", tag)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "clone", "-q", "--bare", str(seed), str(origin))

    work = tmp_path / "work"
    _git(tmp_path, "clone", "-q", str(origin), str(work))
    env = dict(os.environ, GITHUB_REF=ref, GITHUB_REF_NAME=tag)
    results = []
    for step in job["steps"]:
        if not _condition_holds(step.get("if"), ref):
            continue
        if step.get("uses", "").startswith("actions/checkout@"):
            checkout_ref = (step.get("with") or {}).get("ref")
            if checkout_ref:
                _git(work, "checkout", "-q", checkout_ref)
            else:
                _git(work, "checkout", "-q", "--detach", ref)
            continue
        r = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=work,
                           env=env, capture_output=True, text=True, timeout=60)
        results.append((step.get("name"), r))
        if r.returncode != 0:
            break
    return origin, results


def _remote_file(origin, path):
    return _git(origin, "show", f"master:{path}")


@pytest.mark.parametrize("tag,path", [
    ("eoffice-firefox-v2.3.4", "updates/firefox-updates.json"),
    ("eoffice-chrome-v2.3.4", "updates/chrome-updates.xml"),
])
def test_job_pushes_to_master(tmp_path, tag, path):
    origin, results = _run_job(tmp_path, tag)
    for name, r in results:
        assert r.returncode == 0, f"step {name!r} failed:\n{r.stderr}"
    assert f"{tag}/" in _remote_file(origin, path), \
        f"{path} on the remote's master does not point at the {tag} release"


def test_chrome_tag_leaves_firefox_manifest_alone(tmp_path):
    origin, results = _run_job(tmp_path, "eoffice-chrome-v2.3.4")
    for name, r in results:
        assert r.returncode == 0, f"step {name!r} failed:\n{r.stderr}"
    before = (ROOT / "updates" / "firefox-updates.json").read_text().strip()
    assert _remote_file(origin, "updates/firefox-updates.json") == before


def test_firefox_tag_leaves_chrome_manifest_alone(tmp_path):
    origin, results = _run_job(tmp_path, "eoffice-firefox-v2.3.4")
    for name, r in results:
        assert r.returncode == 0, f"step {name!r} failed:\n{r.stderr}"
    before = (ROOT / "updates" / "chrome-updates.xml").read_text().strip()
    assert _remote_file(origin, "updates/chrome-updates.xml") == before


@pytest.mark.parametrize("tag", ["eos-ext-ezip-v1.7.0", "eoffice-safari-v2.3.4"])
def test_job_skips_tags_that_build_no_eoffice_package(tmp_path, tag):
    assert _run_job(tmp_path, tag) is None
