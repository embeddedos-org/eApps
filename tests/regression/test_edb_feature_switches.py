"""EDB_AUDIT_ENABLED and EDB_EBOT_ENABLED must do what the docs say.

Both settings were loaded and then never read.
"""

import pytest
from edb_loader import edb_modules


@pytest.fixture
def load():
    with edb_modules() as load:
        yield load


@pytest.mark.parametrize(("enabled", "entries"), [(True, 1), (False, 0)])
def test_audit_enabled_controls_logging(load, enabled, entries):
    dependencies = load("edb.api.dependencies")
    # The token and encryption classes play no part here.
    dependencies.JWTHandler = dependencies.EncryptionManager = lambda *args, **kwargs: None
    config = dependencies.EDBConfig(db_path=":memory:", audit_enabled=enabled)
    state = dependencies.AppState(config)
    entry_id = state.audit.log("auth", "login_success")
    assert entry_id == entries
    assert state.audit.count() == entries


@pytest.mark.parametrize("enabled", [True, False])
def test_ebot_enabled_controls_the_route(load, enabled):
    app_module = load("edb.api.app")
    app = app_module.create_app(app_module.EDBConfig(ebot_enabled=enabled))
    assert ("/ebot" in app.routers) is enabled
    assert "/sql" in app.routers


def test_audit_logger_logs_by_default(load):
    engine = load("edb.core.engine").StorageEngine()
    assert load("edb.security.audit").AuditLogger(engine).log("auth", "login_success") == 1
