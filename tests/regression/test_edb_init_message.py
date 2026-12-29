"""``edb init`` must not print a password that does not work.

It always printed "admin / admin1234", while the admin really gets
EDB_ADMIN_PASSWORD or a generated password.
"""

import sys

from edb_loader import EDB_ROOT, edb_modules


def test_init_does_not_print_a_made_up_password(monkeypatch, capsys, caplog):
    monkeypatch.delenv("EDB_ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(sys, "argv", ["edb", "init", "--db", ":memory:"])
    with edb_modules() as load:
        load("edb.cli").main()
    out = capsys.readouterr().out
    assert "admin1234" not in out
    assert "EDB_ADMIN_PASSWORD" in out
    # The generated password is still logged for the operator.
    assert "generated admin password" in caplog.text


def test_getting_started_does_not_use_it_either():
    guide = (EDB_ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")
    assert "admin1234" not in guide
