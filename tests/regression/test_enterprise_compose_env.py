"""The variables in each enterprise guide reach the container."""

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
APPS = sorted(p.parent.parent for p in ROOT.glob("enterprise/*/docker/docker-compose.yml"))


def service(app):
    compose = yaml.safe_load((app / "docker/docker-compose.yml").read_text(encoding="utf-8"))
    return next(iter(compose["services"].values()))


@pytest.mark.parametrize("app", APPS, ids=lambda p: p.name)
def test_documented_variables_are_passed_on(app):
    guide = (app / "docs/deployment-guide.md").read_text(encoding="utf-8")
    documented = dict(re.findall(r"^\| ([A-Z_]+) \|[^|]*\| (\S+) \|$", guide, re.M))
    assert documented
    passed = dict(e.split("=", 1) for e in service(app)["environment"])
    for name, default in documented.items():
        expected = f"${{{name}}}" if default == "required" else f"${{{name}:-{default}}}"
        assert passed.get(name) == expected
