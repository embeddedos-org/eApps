"""Regression test for issue #157: .github/workflows/release-app.yml must send
extension tags to folders that exist, and must not start a mobile build for an
eos-ext-<app> browser-extension tag. parse-tag must also take the version
from after "<app id>-v": eoffice-vscode-v1.9.0 has an earlier "-v" in
"-vscode", which made parse-tag fail before build-extension could run.

The test runs the parse-tag step's script for a tag, evaluates the build jobs'
`if:` expressions on the app id it produces, and runs the build-extension
step's script from the repository root with `npm` stubbed, recording the
directory npm was started in.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "release-app.yml"

pytestmark = pytest.mark.skipif(not shutil.which("bash"),
                                reason="bash is needed to run the workflow steps")


def _jobs():
    with open(WORKFLOW, encoding="utf-8") as f:
        return yaml.safe_load(f)["jobs"]


def _run(script, cwd, env):
    return subprocess.run(["bash", "-e", "-c", script], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=60)


def _parse_tag(tmp_path, tag):
    out = tmp_path / "github_output"
    out.write_text("")
    env = dict(os.environ, GITHUB_REF=f"refs/tags/{tag}", GITHUB_OUTPUT=str(out))
    r = _run(_jobs()["parse-tag"]["steps"][0]["run"], tmp_path, env)
    assert r.returncode == 0, f"parse-tag failed for {tag}:\n{r.stdout}{r.stderr}"
    return dict(line.split("=", 1) for line in out.read_text().split())


def _app_id(tmp_path, tag):
    return _parse_tag(tmp_path, tag)["app_id"]


def _job_runs(job, app_id):
    """Evaluate the job's `if:`, which uses contains(), startsWith(), !, &&,
    || and parentheses on needs.parse-tag.outputs.app_id."""
    expr = _jobs()[job]["if"]
    py = expr.replace("needs.parse-tag.outputs.app_id", "app_id")
    py = re.sub(r"contains\(app_id, '([^']*)'\)", r"('\1' in app_id)", py)
    py = re.sub(r"startsWith\(app_id, '([^']*)'\)", r"app_id.startswith('\1')", py)
    py = py.replace("&&", " and ").replace("||", " or ")
    py = re.sub(r"!(?!=)", " not ", py)
    assert re.fullmatch(r"[\s\w'.()\-]*", py), f"unsupported if: {expr!r}"
    return eval(py, {"__builtins__": {}}, {"app_id": app_id})


def _extension_dir(tmp_path, app_id):
    step = next(s for s in _jobs()["build-extension"]["steps"]
                if s.get("name") == "Build extension")
    script = step["run"].replace("${{ needs.parse-tag.outputs.app_id }}", app_id)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    log = tmp_path / "npm_cwd"
    (stubs / "npm").write_text(f'#!/bin/sh\npwd > "{log}"\n')
    (stubs / "npm").chmod(0o755)
    env = dict(os.environ, PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}")
    r = _run(script, ROOT, env)
    assert r.returncode == 0, f"build-extension for {app_id} failed:\n{r.stderr}"
    return Path(log.read_text().strip()).resolve().relative_to(ROOT.resolve()).as_posix()


@pytest.mark.parametrize("tag,app_id,version", [
    ("eoffice-vscode-v1.9.0", "eoffice-vscode", "1.9.0"),
    ("eos-ext-etrack-v1.7.0", "eos-ext-etrack", "1.7.0"),
    ("eoffice-desktop-v1.0.0", "eoffice-desktop", "1.0.0"),
])
def test_parse_tag_splits_app_id_and_version(tmp_path, tag, app_id, version):
    """The version is what follows "<app id>-v"; the first "-v" in
    eoffice-vscode-v1.9.0 is inside "-vscode"."""
    assert _parse_tag(tmp_path, tag) == {"app_id": app_id, "version": version}


@pytest.mark.parametrize("tag,folder", [
    ("eoffice-vscode-v1.9.0", "extensions/vscode"),
    ("eoffice-chrome-v1.9.0", "extensions/browser"),
    ("eoffice-firefox-v1.9.0", "extensions/browser"),
])
def test_extension_tag_builds_an_existing_folder(tmp_path, tag, folder):
    app_id = _app_id(tmp_path, tag)
    assert _job_runs("build-extension", app_id)
    assert _extension_dir(tmp_path, app_id) == folder


def test_browser_extension_tag_does_not_start_a_mobile_build(tmp_path):
    assert not _job_runs("build-mobile", _app_id(tmp_path, "eos-ext-etrack-v1.7.0"))


@pytest.mark.parametrize("app", ["eride", "esocial", "etrack", "etravel", "ewallet"])
def test_mobile_tag_still_starts_a_mobile_build(tmp_path, app):
    app_id = _app_id(tmp_path, f"{app}-v1.0.0")
    assert _job_runs("build-mobile", app_id)
    assert (ROOT / "mobile-apps" / app_id).is_dir()
