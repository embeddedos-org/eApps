"""The first eDB admin must get the configured password, also from .env.

pydantic-settings reads .env into ``EDBConfig.admin_password`` but not into the
process environment. ``ensure_admin_exists`` only looked at the environment, so
it created the admin with a random password instead.
"""

import asyncio
import sys
import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def load(monkeypatch):
    monkeypatch.delenv("EDB_ADMIN_PASSWORD", raising=False)
    with edb_modules() as load:
        yield load


def new_users(load):
    engine = load("edb.core.engine").StorageEngine()
    return load("edb.auth.users").UserManager(engine)


def test_given_password_is_used(load):
    users = new_users(load)
    users.ensure_admin_exists("FromDotEnv123")
    assert users.authenticate("admin", "FromDotEnv123") is not None


def test_environment_variable_is_still_used(load, monkeypatch):
    monkeypatch.setenv("EDB_ADMIN_PASSWORD", "FromEnviron123")
    users = new_users(load)
    users.ensure_admin_exists()
    assert users.authenticate("admin", "FromEnviron123") is not None


def test_a_password_is_generated_and_logged_when_none_is_set(load, caplog):
    users = new_users(load)
    users.ensure_admin_exists("")
    (record,) = caplog.records
    assert users.authenticate("admin", record.args[0]) is not None


def test_startup_passes_the_setting_on(load):
    app_module = load("edb.api.app")
    passwords = []
    app_module.EDBConfig.admin_password = "FromDotEnv123"
    app_module.AppState = lambda config: types.SimpleNamespace(
        user_manager=types.SimpleNamespace(
            ensure_admin_exists=lambda *args: passwords.extend(args)
        ),
        database=types.SimpleNamespace(close=lambda: None),
    )
    app = app_module.create_app()

    async def run():
        async with app_module.lifespan(app):
            pass

    asyncio.run(run())
    assert passwords == ["FromDotEnv123"]


def test_edb_init_passes_the_setting_on(load, monkeypatch):
    cli = load("edb.cli")
    passwords = []
    load("edb.config").EDBConfig.admin_password = "FromDotEnv123"
    load("edb.auth.users").UserManager = lambda engine: types.SimpleNamespace(
        ensure_admin_exists=lambda *args: passwords.extend(args)
    )
    monkeypatch.setattr(sys, "argv", ["edb", "init", "--db", ":memory:"])
    cli.main()
    assert passwords == ["FromDotEnv123"]
