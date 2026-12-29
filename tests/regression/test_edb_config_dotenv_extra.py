"""A line in .env that is not an eDB setting must not stop eDB.

pydantic-settings rejects unknown .env names by default, so another tool's
variable in a shared .env made ``EDBConfig()`` raise a ValidationError.
"""

import pytest
from edb_loader import edb_modules


def test_unknown_settings_are_ignored():
    with edb_modules() as load:
        assert load("edb.config").EDBConfig.model_config.get("extra") == "ignore"


def test_dotenv_shared_with_another_tool(tmp_path, monkeypatch):
    """Through real pydantic-settings; skipped where it is not installed."""
    pytest.importorskip("pydantic_settings")
    monkeypatch.delenv("EDB_API_PORT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("OTHER_SERVICE_TOKEN=abc\nEDB_API_PORT=8123\n")
    with edb_modules(real_packages=True) as load:
        assert load("edb.config").EDBConfig().api_port == 8123
