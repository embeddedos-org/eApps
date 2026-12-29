"""BRANCH_PROTECTION.md requires only checks that a pull request gets."""

import json
import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / ".github/BRANCH_PROTECTION.md").read_text(encoding="utf-8")


def pull_request_checks():
    names = set()
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        if "pull_request" not in (workflow[True] or {}):  # PyYAML reads `on` as True
            continue
        for job_id, job in workflow["jobs"].items():
            name = job.get("name", job_id)
            systems = job.get("strategy", {}).get("matrix", {}).get("os", [""])
            names |= {name.replace("${{ matrix.os }}", system) for system in systems}
    return names


def test_listed_checks_exist():
    listed = re.findall(r"^  - `([^`]+)` —", GUIDE, re.M)
    assert listed and set(listed) <= pull_request_checks()


def test_command_uses_the_listed_checks():
    listed = re.findall(r"^  - `([^`]+)` —", GUIDE, re.M)
    body = re.search(r"--input - <<'JSON'\n(.*?)\nJSON\n", GUIDE, re.S)
    assert body, "the command has no JSON body"
    assert json.loads(body[1])["required_status_checks"]["contexts"] == listed
