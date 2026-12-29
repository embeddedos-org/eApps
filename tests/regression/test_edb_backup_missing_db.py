"""``edb backup`` of a database that does not exist must fail.

SQLite creates a missing file when it is opened, so a mistyped --db path gave
an empty backup, "Backup created" and exit status 0.
"""

import sqlite3
import sys
import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def backup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with edb_modules() as load:

        class Database:
            def __init__(self, path):
                self.conn = sqlite3.connect(path)
                self.engine = types.SimpleNamespace(backup=self.copy)

            def copy(self, dest):
                target = sqlite3.connect(dest)
                self.conn.backup(target)
                target.close()

            def close(self):
                self.conn.close()

        load("edb.core.database").Database = Database
        cli = load("edb.cli")

        def run(db):
            monkeypatch.setattr(sys, "argv", ["edb", "backup", "--db", db, "--dest", "copy.db"])
            cli.main()

        yield run


def test_missing_database_is_an_error(backup, tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        backup("typo.db")
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert "typo.db" in captured.err
    assert "Backup created" not in captured.out
    assert list(tmp_path.iterdir()) == []


def test_existing_database_is_backed_up(backup, capsys):
    source = sqlite3.connect("live.db")
    with source:
        source.execute("CREATE TABLE t (v TEXT)")
        source.execute("INSERT INTO t VALUES ('kept')")
    source.close()
    backup("live.db")
    assert "Backup created: copy.db" in capsys.readouterr().out
    copy = sqlite3.connect("copy.db")
    assert copy.execute("SELECT v FROM t").fetchall() == [("kept",)]
    copy.close()
