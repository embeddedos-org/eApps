"""``edb restore`` must give the backup's data, also after a crash.

A crashed process leaves its write-ahead log (<db>-wal) beside the database.
Restore replaced only the main file, so SQLite replayed the old log over it.
"""

import shutil
import sqlite3
import subprocess
import sys

import pytest
from edb_loader import edb_modules

CRASH = """
import os, sqlite3
conn = sqlite3.connect("live.db")
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("CREATE TABLE t (v TEXT)")
conn.executemany("INSERT INTO t VALUES (?)", [("old",)] * 500)
conn.commit()
os._exit(0)
"""


@pytest.fixture
def restore(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    backup = sqlite3.connect("backup.db")
    with backup:
        backup.execute("CREATE TABLE t (v TEXT)")
        backup.execute("INSERT INTO t VALUES ('restored')")
    backup.close()
    subprocess.run([sys.executable, "-c", CRASH], check=True)
    assert (tmp_path / "live.db-wal").stat().st_size > 0

    def run(source):
        argv = ["edb", "restore", "--source", source, "--db", "live.db"]
        monkeypatch.setattr(sys, "argv", argv)
        with edb_modules() as load:
            load("edb.cli").main()

    return run


def rows():
    conn = sqlite3.connect("live.db")
    try:
        return conn.execute("SELECT DISTINCT v FROM t").fetchall()
    finally:
        conn.close()


def test_a_leftover_log_does_not_undo_the_restore(restore):
    restore("backup.db")
    assert rows() == [("restored",)]


@pytest.mark.parametrize(
    ("source", "error"),
    [("missing.db", FileNotFoundError), ("live.db", shutil.SameFileError)],
)
def test_a_failed_restore_keeps_the_database_and_its_log(restore, source, error):
    with pytest.raises(error):
        restore(source)
    assert rows() == [("old",)]
