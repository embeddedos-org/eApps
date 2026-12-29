"""The eDB app must start with the settings given to create_app().

``lifespan`` built a new ``EDBConfig()``, so the server opened the default
database file whatever ``create_app(config)`` was told.
"""

import asyncio
import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def load():
    with edb_modules() as load:
        yield load


def start(app_module, config):
    """Run the startup and shutdown code; return the config it started with."""
    seen = []

    class AppState:
        def __init__(self, config):
            seen.append(config)
            self.user_manager = types.SimpleNamespace(
                ensure_admin_exists=lambda *args: seen.append("admin created")
            )
            self.database = types.SimpleNamespace(close=lambda: None)

    app_module.AppState = AppState
    app = app_module.create_app(config)

    async def run():
        async with app_module.lifespan(app):
            pass

    asyncio.run(run())
    return seen


def test_startup_uses_the_given_config(load):
    app_module = load("edb.api.app")
    config = app_module.EDBConfig(db_path="mine.db", create_admin=False)
    (used,) = start(app_module, config)
    assert used is config
    assert used.db_path == "mine.db"


def test_startup_without_a_config_uses_the_defaults(load):
    app_module = load("edb.api.app")
    used, admin = start(app_module, None)
    assert used.db_path == "edb_data.db"
    assert admin == "admin created"
