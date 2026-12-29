"""build-mobile.yml builds and packages the app named by the tag."""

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


PARSED = {"needs.parse.outputs.app_id": "eride", "needs.parse.outputs.version": "2.0.0"}


def test_flutter_steps_run_in_the_tagged_app():
    jobs = load("build-mobile.yml")["jobs"]
    dirs = [fill(s["working-directory"], PARSED) for j in jobs.values()
            for s in j["steps"] if "working-directory" in s]
    assert dirs and set(dirs) == {"mobile-apps/eride"}


def test_android_files_come_from_the_tagged_app(tmp_path):
    for app in ("mobile-apps/eride", "mobile-apps/esocial", "service-apps"):
        out = tmp_path / app / "build/app/outputs"
        for f in ("flutter-apk/app-release.apk", "bundle/release/app-release.aab"):
            (out / f).parent.mkdir(parents=True, exist_ok=True)
            (out / f).write_text(app)
    script = step(load("build-mobile.yml")["jobs"]["build-android"], "Rename artifacts")["run"]
    subprocess.run(["bash", "-e", "-c", fill(script, PARSED)], cwd=tmp_path, check=True)
    assert (tmp_path / "dist/eride-2.0.0.apk").read_text() == "mobile-apps/eride"
    assert (tmp_path / "dist/eride-2.0.0.aab").read_text() == "mobile-apps/eride"


def test_ipa_is_archived_from_the_tagged_app(tmp_path):
    app = tmp_path / "mobile-apps/eride/build/ios/iphoneos/Runner.app"
    app.mkdir(parents=True)
    (app / "Info.plist").write_text("eride")
    script = step(load("build-mobile.yml")["jobs"]["build-ios"], "Archive IPA")["run"]
    subprocess.run(["bash", "-e", "-c", fill(script, PARSED)], cwd=tmp_path, check=True)
    assert (tmp_path / "dist/eride-2.0.0.ipa").is_file()
