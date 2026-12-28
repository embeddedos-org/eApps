"""Tests for eDB's UserManager (desktop-apps/edb/src/edb/auth/users.py).

Covers creating, looking up, listing, authenticating, re-roling, deactivating
and re-passwording users, the default admin bootstrap, and passwords longer
than bcrypt's 72-byte input limit.

``edb.core`` (the storage engine) is missing from the repository (issue
#176). UserManager only calls ``execute``, ``commit``, ``fetchone`` and
``fetchall`` on it, so when the real module cannot be imported a minimal
sqlite3-backed stand-in is registered for ``edb.core.engine``.

Needs bcrypt and pydantic; the file is skipped when either is missing.
"""

import logging
import os
import sqlite3
import sys
import types

import pytest

bcrypt = pytest.importorskip("bcrypt")
pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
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

from edb.auth.models import Role, UserCreate
from edb.auth.users import USERS_TABLE, UserManager

PASSWORD = "correct horse"


@pytest.fixture(autouse=True)
def _fast_bcrypt(monkeypatch):
    """Use the cheapest bcrypt cost so the suite stays fast; hashing is unchanged."""
    real_gensalt = bcrypt.gensalt
    monkeypatch.setattr(bcrypt, "gensalt", lambda *a, **k: real_gensalt(rounds=4))


@pytest.fixture
def engine():
    return _SqliteEngine()


@pytest.fixture
def users(engine):
    return UserManager(engine)


def _create(users, username="alice", password=PASSWORD, role=Role.READ_ONLY):
    return users.create_user(UserCreate(username=username, password=password, role=role))


# -- create / look up --------------------------------------------------------


def test_create_user_returns_response_without_password(users):
    created = _create(users, role=Role.READ_WRITE)
    assert created.username == "alice"
    assert created.role is Role.READ_WRITE
    assert created.is_active is True
    assert created.created_at is not None
    assert "password" not in created.model_dump_json()


def test_password_is_stored_hashed(engine, users):
    _create(users)
    (stored,) = engine.conn.execute(f'SELECT password_hash FROM "{USERS_TABLE}"').fetchone()
    assert PASSWORD not in stored
    assert stored.startswith("$2")
    assert bcrypt.checkpw(PASSWORD.encode(), stored.encode())


def test_same_password_gets_different_salts(engine, users):
    _create(users, "alice")
    _create(users, "bobby")
    hashes = [r[0] for r in engine.conn.execute(f'SELECT password_hash FROM "{USERS_TABLE}"')]
    assert hashes[0] != hashes[1]


def test_duplicate_username_is_rejected(users):
    _create(users)
    with pytest.raises(ValueError, match="already exists"):
        _create(users, password="another pass")
    assert len(users.list_users()) == 1


def test_get_by_id_and_username_agree(users):
    created = _create(users)
    by_id = users.get_by_id(created.id)
    by_name = users.get_by_username("alice")
    assert by_id == by_name
    assert by_id.id == created.id
    assert by_id.created_at is not None and by_id.updated_at is not None


@pytest.mark.parametrize("lookup", ["get_by_id", "get_by_username"])
def test_lookup_of_missing_user_returns_none(users, lookup):
    assert getattr(users, lookup)("nope") is None


def test_username_lookup_is_exact(users):
    _create(users)
    assert users.get_by_username("Alice") is None
    assert users.get_by_username("alice ") is None


def test_unicode_username(users):
    _create(users, username="Zoë_用户")
    assert users.get_by_username("Zoë_用户").username == "Zoë_用户"


def test_list_users_in_creation_order_without_hashes(users):
    for name in ("carol", "alice", "bobby"):
        _create(users, name)
    listed = users.list_users()
    assert [u.username for u in listed] == ["carol", "alice", "bobby"]
    assert all(not hasattr(u, "password_hash") for u in listed)


def test_list_users_empty(users):
    assert users.list_users() == []


def test_table_survives_second_manager(engine, users):
    _create(users)
    assert UserManager(engine).get_by_username("alice") is not None


# -- authenticate ------------------------------------------------------------


def test_authenticate_with_right_password(users):
    created = _create(users)
    assert users.authenticate("alice", PASSWORD).id == created.id


@pytest.mark.parametrize("password", ["", "correct horse ", "Correct horse", "wrong"])
def test_authenticate_with_wrong_password(users, password):
    _create(users)
    assert users.authenticate("alice", password) is None


def test_authenticate_unknown_user(users):
    assert users.authenticate("ghost", PASSWORD) is None


def test_authenticate_unicode_password(users):
    _create(users, password="pässwörd-密码")
    assert users.authenticate("alice", "pässwörd-密码") is not None
    assert users.authenticate("alice", "passwort-密码") is None


def test_deactivated_user_cannot_authenticate(users):
    created = _create(users)
    assert users.deactivate_user(created.id) is True
    assert users.authenticate("alice", PASSWORD) is None
    assert users.get_by_id(created.id).is_active is False


def test_deactivate_missing_user(users):
    assert users.deactivate_user("nope") is False


# -- roles -------------------------------------------------------------------


def test_update_role(users):
    created = _create(users)
    assert users.update_role(created.id, Role.ADMIN) is True
    assert users.get_by_id(created.id).role is Role.ADMIN


def test_update_role_of_missing_user(users):
    assert users.update_role("nope", Role.ADMIN) is False


# -- change password ---------------------------------------------------------


def test_change_password(users):
    created = _create(users)
    assert users.change_password(created.id, PASSWORD, "brand new pass") is True
    assert users.authenticate("alice", PASSWORD) is None
    assert users.authenticate("alice", "brand new pass") is not None


def test_change_password_needs_current_password(users):
    created = _create(users)
    assert users.change_password(created.id, "wrong", "brand new pass") is False
    assert users.authenticate("alice", PASSWORD) is not None


def test_change_password_of_missing_user(users):
    assert users.change_password("nope", PASSWORD, "brand new pass") is False


# -- admin bootstrap ---------------------------------------------------------


def test_ensure_admin_uses_env_password(users, monkeypatch):
    monkeypatch.setenv("EDB_ADMIN_PASSWORD", "env-admin-pass")
    users.ensure_admin_exists()
    admin = users.authenticate("admin", "env-admin-pass")
    assert admin is not None and admin.role is Role.ADMIN


def test_ensure_admin_generates_and_logs_password(users, monkeypatch, caplog):
    monkeypatch.delenv("EDB_ADMIN_PASSWORD", raising=False)
    with caplog.at_level(logging.WARNING, logger="edb.auth.users"):
        users.ensure_admin_exists()
    message = caplog.records[-1].getMessage()
    generated = message.split("generated admin password: ")[1].split()[0]
    assert len(generated) >= 16
    assert users.authenticate("admin", generated) is not None


def test_ensure_admin_does_nothing_when_an_admin_exists(users, monkeypatch):
    monkeypatch.setenv("EDB_ADMIN_PASSWORD", "env-admin-pass")
    _create(users, "root_user", role=Role.ADMIN)
    users.ensure_admin_exists()
    assert users.get_by_username("admin") is None
    users.ensure_admin_exists()
    assert len(users.list_users()) == 1


# -- bcrypt's 72-byte limit (regression) -------------------------------------
#
# bcrypt only reads the first 72 bytes of a password. bcrypt 4 dropped the rest
# without a word; bcrypt 5 raises ValueError instead. UserCreate allows 128
# characters, and a character can be up to 4 bytes, so both are reachable.


def test_password_over_72_bytes_is_refused_with_a_clear_error(users):
    with pytest.raises(ValueError, match="72 bytes in UTF-8"):
        _create(users, password="a" * 73)
    assert users.get_by_username("alice") is None


def test_multibyte_password_over_72_bytes_is_refused(users):
    password = "密" * 25  # 25 characters, 75 bytes in UTF-8
    with pytest.raises(ValueError, match="72 bytes in UTF-8"):
        _create(users, password=password)


def test_password_of_exactly_72_bytes_works(users):
    password = "a" * 72
    _create(users, password=password)
    assert users.authenticate("alice", password) is not None
    assert users.authenticate("alice", "a" * 71) is None


def test_login_with_overlong_password_is_refused_not_an_error(users):
    _create(users)
    assert users.authenticate("alice", "x" * 200) is None


def test_change_to_overlong_password_is_refused_and_keeps_old(users):
    created = _create(users)
    with pytest.raises(ValueError, match="72 bytes in UTF-8"):
        users.change_password(created.id, PASSWORD, "b" * 100)
    assert users.authenticate("alice", PASSWORD) is not None


def test_hash_made_from_truncated_password_still_verifies(engine, users):
    # A hash stored by bcrypt 4 for a longer password covers its first 72 bytes.
    long_password = "c" * 72 + "tail"
    created = _create(users)
    legacy_hash = bcrypt.hashpw(long_password[:72].encode(), bcrypt.gensalt()).decode()
    engine.conn.execute(
        f'UPDATE "{USERS_TABLE}" SET password_hash = ? WHERE id = ?', (legacy_hash, created.id)
    )
    assert users.authenticate("alice", long_password) is not None
