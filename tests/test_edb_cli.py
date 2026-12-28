"""Tests for the ``edb`` command line (``edb.cli.main``).

Covers argument parsing, ``version``, ``restore``, ``backup``, the interactive
``shell`` and ``serve`` (without starting a server: ``uvicorn`` is replaced by
a recorder, which is the boundary ``_cmd_serve`` hands off to).

``edb.core`` (the storage engine) is missing from the repository (issue #176).
``shell`` and ``backup`` only use ``Database(path)``, its ``sql``, ``docs``,
``graph`` and ``engine`` attributes and ``close()``, so a recording stand-in is
registered for ``edb.core.database`` when the real one cannot be imported.
``init`` needs the real engine (UserManager and AuditLogger write tables
through it) and is not covered here.

``serve`` reads ``EDBConfig`` and so needs pydantic-settings; those tests are
skipped without it. Every test removes ``EDB_*`` variables and runs in an empty
temporary directory, so the caller's environment and ``.env`` do not leak in.
"""

import builtins
import os
import sys
import types
from typing import ClassVar

import pytest

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

import edb  # noqa: E402
from edb import cli  # noqa: E402


class _Result:
    def __init__(self, rows=None, columns=None, row_count=0, affected_rows=0):
        self.rows = rows or []
        self.columns = columns or []
        self.row_count = row_count
        self.affected_rows = affected_rows


class _FakeSQL:
    def __init__(self, log):
        self.log = log

    def list_tables(self):
        return ["users", "pets"]

    def execute_raw(self, query, params=None):
        self.log.append(("sql", query))
        if query.startswith("SELECT"):
            return _Result(
                rows=[{"id": 1, "name": "Ann"}, {"id": 2, "name": "Bö"}],
                columns=["id", "name"],
                row_count=2,
            )
        if query.startswith("BAD"):
            raise ValueError("near BAD: syntax error")
        return _Result(affected_rows=3)


class _FakeDatabase:
    instances: ClassVar[list] = []

    def __init__(self, path):
        self.path = path
        self.log = []
        self.closed = False
        self.sql = _FakeSQL(self.log)
        self.docs = types.SimpleNamespace(list_collections=lambda: ["notes"])
        self.graph = types.SimpleNamespace(node_count=lambda: 4, edge_count=lambda: 5)
        self.engine = types.SimpleNamespace(backup=lambda dest: self.log.append(("backup", dest)))
        _FakeDatabase.instances.append(self)

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    for name in list(os.environ):
        if name.upper().startswith("EDB_"):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def fake_db(monkeypatch):
    _FakeDatabase.instances = []
    core = types.ModuleType("edb.core")
    core.__path__ = []
    database_mod = types.ModuleType("edb.core.database")
    database_mod.Database = _FakeDatabase
    monkeypatch.setitem(sys.modules, "edb.core", core)
    monkeypatch.setitem(sys.modules, "edb.core.database", database_mod)
    return _FakeDatabase


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["edb", *argv])
    cli.main()


# --- parsing, help and version ------------------------------------------------


def test_no_command_prints_help(monkeypatch, capsys):
    run_cli(monkeypatch)
    out = capsys.readouterr().out
    assert out.startswith("usage: edb")
    for command in ("serve", "init", "shell", "backup", "restore", "version"):
        assert command in out


def test_version_prints_the_package_version(monkeypatch, capsys):
    run_cli(monkeypatch, "version")
    assert capsys.readouterr().out == f"eDB v{edb.__version__}\n"


@pytest.mark.parametrize(
    "argv",
    [
        ["backup"],  # --dest is required
        ["restore"],  # --source is required
        ["serve", "--port", "eighty"],
        ["frobnicate"],
    ],
)
def test_bad_arguments_exit_with_status_2(monkeypatch, capsys, argv):
    with pytest.raises(SystemExit) as exc:
        run_cli(monkeypatch, *argv)
    assert exc.value.code == 2
    assert "usage: edb" in capsys.readouterr().err


# --- restore and backup -----------------------------------------------------------


def test_restore_copies_the_backup_over_the_database(monkeypatch, capsys, isolated):
    backup = isolated / "backup.db"
    backup.write_bytes(b"SQLite format 3\x00" + bytes(range(256)))
    target = isolated / "live.db"
    target.write_bytes(b"old contents")
    run_cli(monkeypatch, "restore", "--source", str(backup), "--db", str(target))
    assert target.read_bytes() == backup.read_bytes()
    assert f"restored from {backup} to {target}" in capsys.readouterr().out


def test_restore_defaults_to_edb_data_db(monkeypatch, isolated):
    (isolated / "b.db").write_bytes(b"x")
    run_cli(monkeypatch, "restore", "--source", "b.db")
    assert (isolated / "edb_data.db").read_bytes() == b"x"


def test_restore_from_a_missing_file_fails_and_keeps_the_database(monkeypatch, isolated):
    target = isolated / "live.db"
    target.write_bytes(b"keep me")
    with pytest.raises(FileNotFoundError):
        run_cli(monkeypatch, "restore", "--source", "nope.db", "--db", str(target))
    assert target.read_bytes() == b"keep me"


def test_backup_asks_the_engine_and_closes(monkeypatch, capsys, fake_db):
    run_cli(monkeypatch, "backup", "--db", "src.db", "--dest", "copy.db")
    (db,) = fake_db.instances
    assert db.path == "src.db"
    assert db.log == [("backup", "copy.db")]
    assert db.closed
    assert "Backup created: copy.db" in capsys.readouterr().out


# --- shell ------------------------------------------------------------------------


def feed(monkeypatch, lines):
    it = iter(lines)

    def fake_input(prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr(builtins, "input", fake_input)


def test_shell_runs_queries_and_dot_commands(monkeypatch, capsys, fake_db):
    feed(
        monkeypatch,
        ["", "   ", ".tables", ".collections", ".graph", "SELECT * FROM users", "DELETE FROM t"],
    )
    run_cli(monkeypatch, "shell", "--db", "my.db")
    out = capsys.readouterr().out
    (db,) = fake_db.instances
    assert db.path == "my.db"
    assert "Connected to: my.db" in out
    assert "  users\n  pets\n" in out
    assert "  notes\n" in out
    assert "Nodes: 4, Edges: 5" in out
    assert "  id | name\n" in out
    assert "  1 | Ann\n  2 | Bö\n  (2 rows)" in out
    assert "OK (affected: 3)" in out
    # Blank lines are skipped, not sent as SQL.
    assert db.log == [("sql", "SELECT * FROM users"), ("sql", "DELETE FROM t")]
    assert db.closed


def test_shell_reports_an_error_and_keeps_going(monkeypatch, capsys, fake_db):
    feed(monkeypatch, ["BAD SQL", "DELETE FROM t"])
    run_cli(monkeypatch, "shell")
    out = capsys.readouterr().out
    assert "Error: near BAD: syntax error" in out
    assert "OK (affected: 3)" in out
    assert fake_db.instances[0].path == "edb_data.db"


@pytest.mark.parametrize("word", ["exit", "quit", "EXIT", "\\q"])
def test_shell_exit_words_stop_before_later_input(monkeypatch, capsys, fake_db, word):
    feed(monkeypatch, [word, "SELECT 1"])
    run_cli(monkeypatch, "shell")
    (db,) = fake_db.instances
    assert db.log == []
    assert db.closed
    assert "Bye!" in capsys.readouterr().out


def test_shell_closes_the_database_on_ctrl_c(monkeypatch, fake_db):
    def interrupted(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr(builtins, "input", interrupted)
    run_cli(monkeypatch, "shell")
    assert fake_db.instances[0].closed


# --- serve ----------------------------------------------------------------------


@pytest.fixture
def uvicorn_calls(monkeypatch):
    pytest.importorskip("pydantic_settings")
    calls = []
    fake = types.ModuleType("uvicorn")
    fake.run = lambda app, **kwargs: calls.append((app, kwargs, dict(os.environ)))
    monkeypatch.setitem(sys.modules, "uvicorn", fake)
    return calls


def test_serve_defaults(monkeypatch, capsys, uvicorn_calls):
    run_cli(monkeypatch, "serve")
    ((app, kwargs, env),) = uvicorn_calls
    assert app == "edb.api.app:create_app"
    assert kwargs == {"host": "127.0.0.1", "port": 8000, "reload": False, "factory": True}
    assert env["EDB_DB_PATH"] == "edb_data.db"
    assert env["EDB_API_HOST"] == "127.0.0.1"
    assert env["EDB_API_PORT"] == "8000"
    out = capsys.readouterr().out
    assert "127.0.0.1:8000" in out and "Database: edb_data.db" in out


def test_serve_flags_reach_uvicorn_and_the_app(monkeypatch, uvicorn_calls):
    run_cli(monkeypatch, "serve", "--host", "0.0.0.0", "--port", "9100", "--db", "a.db", "--reload")
    ((_, kwargs, env),) = uvicorn_calls
    assert kwargs == {"host": "0.0.0.0", "port": 9100, "reload": True, "factory": True}
    assert (env["EDB_DB_PATH"], env["EDB_API_HOST"], env["EDB_API_PORT"]) == (
        "a.db",
        "0.0.0.0",
        "9100",
    )


# Regression: ``serve`` used os.environ.setdefault, so an exported EDB_DB_PATH
# (or host/port) silently beat the flag. The app served the variable's database
# while the command printed the one named on the command line.
def test_serve_flags_win_over_environment(monkeypatch, capsys, uvicorn_calls):
    monkeypatch.setenv("EDB_DB_PATH", "from_env.db")
    monkeypatch.setenv("EDB_API_HOST", "10.0.0.1")
    monkeypatch.setenv("EDB_API_PORT", "7000")
    run_cli(monkeypatch, "serve", "--db", "flag.db", "--host", "127.0.0.2", "--port", "9200")
    ((_, kwargs, env),) = uvicorn_calls
    assert env["EDB_DB_PATH"] == "flag.db"
    assert (env["EDB_API_HOST"], env["EDB_API_PORT"]) == ("127.0.0.2", "9200")
    assert (kwargs["host"], kwargs["port"]) == ("127.0.0.2", 9200)
    assert "Database: flag.db" in capsys.readouterr().out


# Regression: without flags, ``serve`` printed and bound the built-in defaults
# even when EDB_* variables said otherwise, so the address printed was not the
# one the app's settings described.
def test_serve_without_flags_uses_environment(monkeypatch, capsys, uvicorn_calls):
    monkeypatch.setenv("EDB_DB_PATH", "from_env.db")
    monkeypatch.setenv("EDB_API_PORT", "7000")
    run_cli(monkeypatch, "serve")
    ((_, kwargs, env),) = uvicorn_calls
    assert (kwargs["host"], kwargs["port"]) == ("127.0.0.1", 7000)
    assert env["EDB_DB_PATH"] == "from_env.db"
    out = capsys.readouterr().out
    assert "127.0.0.1:7000" in out and "Database: from_env.db" in out


# Regression: the defaults written into the environment by setdefault hid the
# .env file from the app, so EDB_DB_PATH in .env was never used by ``serve``.
def test_serve_without_flags_uses_dotenv(monkeypatch, isolated, uvicorn_calls):
    (isolated / ".env").write_text("EDB_DB_PATH=dotenv.db\nEDB_API_PORT=7100\n", encoding="utf-8")
    run_cli(monkeypatch, "serve")
    ((_, kwargs, env),) = uvicorn_calls
    assert kwargs["port"] == 7100
    assert env["EDB_DB_PATH"] == "dotenv.db"
