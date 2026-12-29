"""eDB must report the version it was installed as.

The package said 0.1.0 in three places while pyproject.toml said 3.0.1.
"""

import importlib.metadata

import pytest
from edb_loader import edb_modules


def installed_as(monkeypatch, version):
    def lookup(name):
        assert name == "edb"
        if version is None:
            raise importlib.metadata.PackageNotFoundError(name)
        return version

    monkeypatch.setattr(importlib.metadata, "version", lookup)


@pytest.mark.parametrize(("version", "shown"), [("9.8.7", "9.8.7"), (None, "unknown")])
def test_version_comes_from_the_installed_package(monkeypatch, capsys, version, shown):
    installed_as(monkeypatch, version)
    with edb_modules() as load:
        assert load("edb").__version__ == shown
        load("edb.cli")._cmd_version()
        assert load("edb.api.app").create_app().options["version"] == shown
    assert capsys.readouterr().out == f"eDB v{shown}\n"


def test_health_reports_the_same_version(monkeypatch):
    installed_as(monkeypatch, "9.8.7")
    with edb_modules() as load:
        app_module = load("edb.api.app")
        routes = {}

        class App(app_module.FastAPI):
            def get(self, path, **kwargs):
                return lambda function: routes.setdefault(path, function)

        app_module.FastAPI = App
        app_module.create_app()
        assert routes["/health"]() == {"status": "healthy", "version": "9.8.7"}
