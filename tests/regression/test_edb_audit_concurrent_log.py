"""Concurrent eDB audit entries must form one unbroken hash chain.

``AuditLogger.log`` read the last hash and inserted the new entry without a
lock. Two requests at once stored the same previous hash, and ``verify_chain``
then reported tampering that never happened.
"""

import threading
import time

from edb_loader import SqliteEngine, edb_modules


class SlowEngine(SqliteEngine):
    """Pauses after a read, so that overlapping log() calls really overlap."""

    def fetchone(self, sql, params=()):
        row = super().fetchone(sql, params)
        time.sleep(0.005)
        return row


def test_entries_logged_by_several_threads_verify():
    with edb_modules() as load:
        audit = load("edb.security.audit").AuditLogger(SlowEngine())
    start = threading.Barrier(4)
    ids = []

    def work():
        start.wait()
        for _ in range(5):
            ids.append(audit.log("query", "kv_set"))

    threads = [threading.Thread(target=work) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert audit.count() == 20
    assert sorted(ids) == list(range(1, 21))
    ok, message = audit.verify_chain()
    assert ok, message


def test_every_field_is_still_stored():
    with edb_modules() as load:
        audit = load("edb.security.audit").AuditLogger(SqliteEngine())
    audit.log(
        "auth",
        "login_success",
        user_id="u1",
        username="alice",
        details={"a": 1},
        ip_address="10.0.0.5",
    )
    (entry,) = audit.get_logs()
    assert entry["event_type"] == "auth"
    assert entry["action"] == "login_success"
    assert entry["user_id"] == "u1"
    assert entry["username"] == "alice"
    assert entry["details"] == {"a": 1}
    assert entry["ip_address"] == "10.0.0.5"
