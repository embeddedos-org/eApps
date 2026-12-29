"""build-mobile.yml uploads the .ipa, so the release job can attach it."""

import fnmatch

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def test_archived_ipa_is_uploaded():
    steps = load("build-mobile.yml")["jobs"]["build-ios"]["steps"]
    archive = next(i for i, s in enumerate(steps) if s.get("name") == "Archive IPA")
    target = re.search(r"dist/\S+\.ipa", steps[archive]["run"]).group()
    uploads = [s["with"] for s in steps[archive + 1:]
               if s.get("uses", "").startswith("actions/upload-artifact@")]
    assert any(fnmatch.fnmatch(target, u["path"]) for u in uploads)


def test_missing_ipa_does_not_fail_the_job():
    # Without a signing certificate "Archive IPA" is skipped.
    steps = load("build-mobile.yml")["jobs"]["build-ios"]["steps"]
    upload = next(s["with"] for s in steps if s.get("uses", "").startswith("actions/upload-artifact@"))
    assert upload["if-no-files-found"] == "ignore"
