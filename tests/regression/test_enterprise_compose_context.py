"""docker-compose builds each enterprise image as build-enterprise.yml does."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
APPS = sorted(p.parent.parent for p in ROOT.glob("enterprise/*/docker/docker-compose.yml"))


def service(app):
    compose = yaml.safe_load((app / "docker/docker-compose.yml").read_text(encoding="utf-8"))
    return next(iter(compose["services"].values()))


@pytest.mark.parametrize("app", APPS, ids=lambda p: p.name)
def test_compose_builds_from_the_app_folder(app):
    build = service(app)["build"]
    if isinstance(build, str):
        build = {"context": build}
    # Compose resolves the context from the compose file, and the Dockerfile from the context.
    context = (app / "docker" / build["context"]).resolve()
    assert context == app.resolve()
    assert (context / build.get("dockerfile", "Dockerfile")).resolve() == (app / "docker/Dockerfile").resolve()


def test_workflow_uses_the_same_context():
    workflow = yaml.safe_load((ROOT / ".github/workflows/build-enterprise.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build-docker"]["steps"]
    build = next(s["with"] for s in steps if s.get("uses", "").startswith("docker/build-push-action@"))
    assert build["context"] == "enterprise/${{ matrix.app }}"
    assert build["file"] == "enterprise/${{ matrix.app }}/docker/Dockerfile"
