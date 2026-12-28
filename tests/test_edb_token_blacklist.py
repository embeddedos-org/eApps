"""Tests for eDB's TokenBlacklist (desktop-apps/edb/src/edb/auth/token_blacklist.py).

Covers revoking and checking tokens, repeated revokes, the per-user revoke
marker and ``cleanup_expired``.

``edb.core`` (the storage engine) is missing from the repository (issue
#176). TokenBlacklist only calls ``execute``, ``commit`` and ``fetchone`` on
it, so when the real module cannot be imported a minimal sqlite3-backed
stand-in is registered for ``edb.core.engine``. The module under test only
uses the standard library, so this file needs nothing beyond pytest.
"""

import os
import sqlite3
import sys
import types
from datetime import UTC, datetime, timedelta

import pytest

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)


class _SqliteEngine:
    def __init__(self, conn=None):
        self.conn = conn or sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.commits = 0

    def execute(self, sql, params=()):
        return self.conn.execute(sql, params)

    def commit(self):
        self.commits += 1
        self.conn.commit()

    def fetchone(self, sql, params=()):
        return self.conn.execute(sql, params).fetchone()


try:
    import edb.core.engine  # noqa: F401
except ImportError:
    core = types.ModuleType("edb.core")
    core.__path__ = []
    engine_mod = types.ModuleType("edb.core.engine")
    engine_mod.StorageEngine = _SqliteEngine
    sys.modules["edb.core"] = core
    sys.modules["edb.core.engine"] = engine_mod

from edb.auth.token_blacklist import BLACKLIST_TABLE, TokenBlacklist


def _iso(delta):
    return (datetime.now(UTC) + delta).isoformat()


@pytest.fixture
def engine():
    return _SqliteEngine()


@pytest.fixture
def blacklist(engine):
    return TokenBlacklist(engine)


def _rows(engine):
    return engine.conn.execute(f'SELECT * FROM "{BLACKLIST_TABLE}"').fetchall()


def test_table_is_created_and_committed(engine):
    TokenBlacklist(engine)
    names = [r[0] for r in engine.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    assert BLACKLIST_TABLE in names
    assert engine.commits == 1


def test_creating_twice_keeps_existing_entries(engine):
    TokenBlacklist(engine).revoke("jti-1")
    assert TokenBlacklist(engine).is_revoked("jti-1")


def test_unknown_token_is_not_revoked(blacklist):
    assert blacklist.is_revoked("never-seen") is False


def test_revoked_token_is_reported(blacklist):
    blacklist.revoke("jti-1", user_id="u1", expires_at=_iso(timedelta(hours=1)))
    assert blacklist.is_revoked("jti-1") is True


def test_revoke_only_affects_that_token(blacklist):
    blacklist.revoke("jti-1")
    assert blacklist.is_revoked("jti-2") is False
    assert blacklist.is_revoked("jti-") is False
    assert blacklist.is_revoked("JTI-1") is False


def test_revoke_stores_user_and_times(engine, blacklist):
    expires = _iso(timedelta(hours=1))
    blacklist.revoke("jti-1", user_id="u1", expires_at=expires)
    (row,) = _rows(engine)
    assert row["user_id"] == "u1"
    assert row["expires_at"] == expires
    revoked_at = datetime.fromisoformat(row["revoked_at"])
    assert abs(datetime.now(UTC) - revoked_at) < timedelta(minutes=1)


def test_revoke_without_optional_fields(engine, blacklist):
    blacklist.revoke("jti-1")
    (row,) = _rows(engine)
    assert row["user_id"] is None
    assert row["expires_at"] is None


def test_revoking_twice_keeps_one_row_and_first_values(engine, blacklist):
    blacklist.revoke("jti-1", user_id="u1")
    blacklist.revoke("jti-1", user_id="u2")
    rows = _rows(engine)
    assert len(rows) == 1
    assert rows[0]["user_id"] == "u1"


@pytest.mark.parametrize(
    "jti",
    ["", "x", "ü-ñ-漢字", "a" * 4096, "'; DROP TABLE _edb_token_blacklist; --", 'q"uote'],
)
def test_unusual_token_ids_round_trip(blacklist, jti):
    blacklist.revoke(jti)
    assert blacklist.is_revoked(jti) is True
    assert blacklist.is_revoked(jti + "!") is False


def test_revoke_all_for_user_adds_one_marker_row(engine, blacklist):
    assert blacklist.revoke_all_for_user("u9") == 1
    (row,) = _rows(engine)
    assert row["user_id"] == "u9"
    assert row["token_jti"].startswith("user_revoke_u9_")
    assert row["expires_at"] is None


def test_cleanup_removes_only_expired_entries(engine, blacklist):
    blacklist.revoke("old", expires_at=_iso(-timedelta(hours=1)))
    blacklist.revoke("fresh", expires_at=_iso(timedelta(hours=1)))
    blacklist.revoke("forever")
    assert blacklist.cleanup_expired() == 1
    assert blacklist.is_revoked("old") is False
    assert blacklist.is_revoked("fresh") is True
    assert blacklist.is_revoked("forever") is True


def test_cleanup_keeps_user_revoke_markers(blacklist):
    blacklist.revoke_all_for_user("u1")
    assert blacklist.cleanup_expired() == 0


def test_cleanup_on_empty_table(blacklist):
    assert blacklist.cleanup_expired() == 0


def test_cleanup_removes_every_expired_entry(blacklist):
    for i in range(5):
        blacklist.revoke(f"old-{i}", expires_at=_iso(-timedelta(minutes=i + 1)))
    assert blacklist.cleanup_expired() == 5
    assert blacklist.cleanup_expired() == 0


def test_revoke_and_cleanup_commit(engine, blacklist):
    before = engine.commits
    blacklist.revoke("jti-1")
    blacklist.cleanup_expired()
    assert engine.commits == before + 2


def test_revocation_is_visible_through_another_connection(tmp_path):
    path = str(tmp_path / "bl.db")
    TokenBlacklist(_SqliteEngine(sqlite3.connect(path))).revoke("jti-1")
    assert TokenBlacklist(_SqliteEngine(sqlite3.connect(path))).is_revoked("jti-1")
