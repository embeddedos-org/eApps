"""Regression tests: eDB's audit hash chain must cover every stored field.

``AuditLogger`` stores ``username`` and ``ip_address`` with each entry but
left both out of the string it hashes, so ``verify_chain`` reported an
edited username or IP address as intact.

``edb.core`` (the storage engine) is missing from the repository (issue
#176). ``AuditLogger`` only calls ``execute``, ``commit``, ``fetchone`` and
``fetchall`` on it, so when the real module cannot be imported a minimal
sqlite3-backed stand-in is registered for ``edb.core.engine``. The audit
module itself only uses the standard library.
"""

import os
import sqlite3
import sys
import types

EDB_SRC = os.path.normpath(
    os.path.join(
        os.path.dirname(__file__),
        os.pardir,
        "desktop-apps",
        "edb",
        "src",
    )
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)


class _SqliteEngine:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row

    def execute(self, sql, params=()):
        return self.conn.execute(sql, params)

    def commit(self):
        self.conn.commit()

    def fetchone(self, sql, params=()):
        return self.conn.execute(sql, params).fetchone()

    def fetchall(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()


try:
    import edb.core.engine  # noqa: F401
except ImportError:
    core = types.ModuleType("edb.core")
    core.__path__ = []
    engine_mod = types.ModuleType("edb.core.engine")
    engine_mod.StorageEngine = _SqliteEngine
    sys.modules["edb.core"] = core
    sys.modules["edb.core.engine"] = engine_mod

from edb.security.audit import AUDIT_TABLE, AuditLogger


def _logger_with_entries():
    engine = _SqliteEngine()
    audit = AuditLogger(engine)
    audit.log(
        "auth", "login_failed", user_id="u1", username="mallory", ip_address="10.0.0.5"
    )
    audit.log(
        "auth", "login_success", user_id="u2", username="alice", ip_address="10.0.0.6"
    )
    return engine, audit


def test_untouched_chain_verifies():
    _, audit = _logger_with_entries()
    ok, message = audit.verify_chain()
    assert ok, message


def test_edited_username_is_detected():
    engine, audit = _logger_with_entries()
    engine.execute(f'UPDATE "{AUDIT_TABLE}" SET username = ? WHERE id = 1', ("alice",))
    ok, message = audit.verify_chain()
    assert not ok, "changing a stored username must break the chain"
    assert "1" in message


def test_edited_ip_address_is_detected():
    engine, audit = _logger_with_entries()
    engine.execute(
        f'UPDATE "{AUDIT_TABLE}" SET ip_address = ? WHERE id = 2', ("127.0.0.1",)
    )
    ok, message = audit.verify_chain()
    assert not ok, "changing a stored IP address must break the chain"
    assert "2" in message


def test_edited_action_is_still_detected():
    engine, audit = _logger_with_entries()
    engine.execute(
        f'UPDATE "{AUDIT_TABLE}" SET action = ? WHERE id = 1', ("login_success",)
    )
    ok, _ = audit.verify_chain()
    assert not ok
