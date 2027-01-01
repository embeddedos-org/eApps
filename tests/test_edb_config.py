"""Tests for eDB's settings (``edb.config.EDBConfig``).

``EDBConfig`` reads ``EDB_``-prefixed environment variables and a ``.env`` file
in the working directory. The tests pin the defaults (including that the API
binds to loopback only), the prefix, case-insensitive names, type parsing,
rejection of bad values, and the order of precedence: arguments, then the
environment, then ``.env``, then the defaults.

Every test removes all ``EDB_*`` variables and runs in an empty temporary
directory, so a developer's own environment or ``.env`` cannot change the
outcome. Needs pydantic and pydantic-settings; skipped without them.
"""

import os
import sys

import pytest

pydantic = pytest.importorskip("pydantic")
pytest.importorskip("pydantic_settings")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.config import EDBConfig  # noqa: E402


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    for name in list(os.environ):
        if name.upper().startswith("EDB_"):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_defaults():
    c = EDBConfig()
    assert c.db_path == "edb_data.db"
    assert (c.api_host, c.api_port, c.api_reload) == ("127.0.0.1", 8000, False)
    assert (c.jwt_access_expire_minutes, c.jwt_refresh_expire_days) == (60, 7)
    assert c.log_level == "INFO"
    assert (c.audit_enabled, c.create_admin, c.admin_password) == (True, True, "")
    assert (c.rate_limit_enabled, c.rate_limit_requests, c.rate_limit_window_seconds) == (
        True,
        100,
        60,
    )
    assert (c.ebot_enabled, c.ebot_provider, c.ebot_openai_api_key) == (True, "rule_based", "")


def test_api_binds_to_loopback_by_default():
    # A database server must not listen on every interface unless asked to.
    assert EDBConfig().api_host in {"127.0.0.1", "localhost", "::1"}


def test_environment_overrides_defaults(monkeypatch):
    monkeypatch.setenv("EDB_DB_PATH", "/data/prod.db")
    monkeypatch.setenv("EDB_API_PORT", "9001")
    monkeypatch.setenv("EDB_JWT_SECRET", "s3cret")
    monkeypatch.setenv("EDB_EBOT_PROVIDER", "openai")
    c = EDBConfig()
    assert (c.db_path, c.api_port, c.jwt_secret, c.ebot_provider) == (
        "/data/prod.db",
        9001,
        "s3cret",
        "openai",
    )


def test_variable_names_are_case_insensitive(monkeypatch):
    monkeypatch.setenv("edb_log_level", "DEBUG")
    monkeypatch.setenv("Edb_Api_Port", "8123")
    c = EDBConfig()
    assert (c.log_level, c.api_port) == ("DEBUG", 8123)


def test_unprefixed_variables_are_ignored(monkeypatch):
    monkeypatch.setenv("API_PORT", "1")
    monkeypatch.setenv("DB_PATH", "elsewhere.db")
    c = EDBConfig()
    assert (c.api_port, c.db_path) == (8000, "edb_data.db")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("true", True), ("1", True), ("yes", True), ("false", False), ("0", False), ("no", False)],
)
def test_boolean_variables(monkeypatch, raw, expected):
    monkeypatch.setenv("EDB_AUDIT_ENABLED", raw)
    monkeypatch.setenv("EDB_API_RELOAD", raw)
    c = EDBConfig()
    assert c.audit_enabled is expected
    assert c.api_reload is expected


@pytest.mark.parametrize(
    ("name", "raw"),
    [
        ("EDB_API_PORT", "eighty"),
        ("EDB_API_PORT", "80.5"),
        ("EDB_RATE_LIMIT_REQUESTS", ""),
        ("EDB_AUDIT_ENABLED", "maybe"),
    ],
)
def test_bad_values_are_rejected(monkeypatch, name, raw):
    monkeypatch.setenv(name, raw)
    with pytest.raises(pydantic.ValidationError):
        EDBConfig()


def test_dotenv_file_in_working_directory_is_read(clean_env):
    (clean_env / ".env").write_text(
        "EDB_DB_PATH=from_dotenv.db\nEDB_API_PORT=7000\n# a comment\nEDB_LOG_LEVEL=WARNING\n",
        encoding="utf-8",
    )
    c = EDBConfig()
    assert (c.db_path, c.api_port, c.log_level) == ("from_dotenv.db", 7000, "WARNING")


def test_dotenv_file_is_read_as_utf8(clean_env):
    (clean_env / ".env").write_text("EDB_ADMIN_PASSWORD=pässwörd-🔑\n", encoding="utf-8")
    assert EDBConfig().admin_password == "pässwörd-🔑"


def test_environment_beats_dotenv(clean_env, monkeypatch):
    (clean_env / ".env").write_text("EDB_DB_PATH=from_dotenv.db\n", encoding="utf-8")
    monkeypatch.setenv("EDB_DB_PATH", "from_env.db")
    assert EDBConfig().db_path == "from_env.db"


def test_arguments_beat_environment(monkeypatch):
    monkeypatch.setenv("EDB_API_PORT", "9001")
    assert EDBConfig(api_port=1234).api_port == 1234


def test_missing_dotenv_is_not_an_error(clean_env):
    assert not (clean_env / ".env").exists()
    assert EDBConfig().db_path == "edb_data.db"


def test_instances_are_independent(monkeypatch):
    first = EDBConfig()
    monkeypatch.setenv("EDB_API_PORT", "9999")
    second = EDBConfig()
    assert (first.api_port, second.api_port) == (8000, 9999)
