"""Tests for eDB's auth models (desktop-apps/edb/src/edb/auth/models.py).

Covers the Role and Permission enums, the ROLE_PERMISSIONS matrix (each role a
strict superset of the one below it), and the request/response models' field
defaults, length limits and type coercion.

Needs pydantic; the file is skipped when it is not installed.
"""

import os
import sys
from datetime import UTC, datetime

import pytest

pydantic = pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.auth.models import (
    ROLE_PERMISSIONS,
    LoginRequest,
    LogoutRequest,
    PasswordChangeRequest,
    Permission,
    Role,
    TokenPair,
    User,
    UserCreate,
    UserResponse,
)

ValidationError = pydantic.ValidationError


# -- enums -------------------------------------------------------------------


def test_role_values():
    assert [r.value for r in Role] == ["admin", "read_write", "read_only"]


def test_roles_are_strings():
    assert Role.ADMIN == "admin"
    assert f"{Role.READ_ONLY}" == "read_only"


def test_permission_values_are_unique_and_namespaced():
    values = [p.value for p in Permission]
    assert len(values) == len(set(values)) == 9
    for value in values:
        namespace, _, action = value.partition(":")
        assert namespace in {"db", "admin", "ebot"}
        assert action


@pytest.mark.parametrize("bad", ["Admin", "root", "", "read-only"])
def test_unknown_role_value_is_rejected(bad):
    with pytest.raises(ValueError):
        Role(bad)


# -- role matrix -------------------------------------------------------------


def test_every_role_has_an_entry():
    assert set(ROLE_PERMISSIONS) == set(Role)


def test_admin_has_every_permission():
    assert ROLE_PERMISSIONS[Role.ADMIN] == set(Permission)


def test_roles_are_strictly_nested():
    admin = ROLE_PERMISSIONS[Role.ADMIN]
    read_write = ROLE_PERMISSIONS[Role.READ_WRITE]
    read_only = ROLE_PERMISSIONS[Role.READ_ONLY]
    assert read_only < read_write < admin


def test_only_admin_holds_admin_permissions():
    admin_perms = {p for p in Permission if p.value.startswith("admin:")}
    assert admin_perms
    for role in (Role.READ_WRITE, Role.READ_ONLY):
        assert not ROLE_PERMISSIONS[role] & admin_perms


def test_read_write_cannot_drop_tables():
    assert Permission.DB_DROP_TABLE not in ROLE_PERMISSIONS[Role.READ_WRITE]


def test_read_only_cannot_change_data():
    changing = {
        Permission.DB_WRITE,
        Permission.DB_DELETE,
        Permission.DB_CREATE_TABLE,
        Permission.DB_DROP_TABLE,
    }
    assert not ROLE_PERMISSIONS[Role.READ_ONLY] & changing


# -- User --------------------------------------------------------------------


def test_user_defaults():
    user = User(id="u1", username="alice", password_hash="h")
    assert user.role is Role.READ_ONLY
    assert user.is_active is True
    assert user.created_at is None
    assert user.updated_at is None


def test_user_coerces_role_and_iso_dates():
    user = User(
        id="u1",
        username="alice",
        password_hash="h",
        role="admin",
        created_at="2026-01-02T03:04:05+00:00",
    )
    assert user.role is Role.ADMIN
    assert user.created_at == datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


@pytest.mark.parametrize("missing", ["id", "username", "password_hash"])
def test_user_requires_identity_fields(missing):
    data = {"id": "u1", "username": "alice", "password_hash": "h"}
    del data[missing]
    with pytest.raises(ValidationError):
        User(**data)


def test_user_rejects_unknown_role():
    with pytest.raises(ValidationError):
        User(id="u1", username="alice", password_hash="h", role="root")


# -- UserCreate --------------------------------------------------------------


def test_user_create_defaults_to_read_only():
    assert UserCreate(username="alice", password="password1").role is Role.READ_ONLY


@pytest.mark.parametrize("username", ["abc", "a" * 50, "ünï", "user_name-1.x"])
def test_user_create_accepts_usernames_within_limits(username):
    assert UserCreate(username=username, password="password1").username == username


@pytest.mark.parametrize("username", ["", "ab", "a" * 51])
def test_user_create_rejects_usernames_outside_limits(username):
    with pytest.raises(ValidationError):
        UserCreate(username=username, password="password1")


def test_user_create_accepts_eight_character_password():
    assert UserCreate(username="alice", password="12345678").password == "12345678"


@pytest.mark.parametrize("password", ["", "1234567", "p" * 129])
def test_user_create_rejects_passwords_outside_limits(password):
    with pytest.raises(ValidationError):
        UserCreate(username="alice", password=password)


@pytest.mark.parametrize("field", ["username", "password"])
def test_user_create_rejects_none(field):
    data = {"username": "alice", "password": "password1"}
    data[field] = None
    with pytest.raises(ValidationError):
        UserCreate(**data)


def test_user_create_rejects_unknown_role():
    with pytest.raises(ValidationError):
        UserCreate(username="alice", password="password1", role="superuser")


# -- other request / response models -----------------------------------------


def test_user_response_has_no_password_field():
    assert "password_hash" not in UserResponse.model_fields
    assert "password" not in UserResponse.model_fields


def test_user_response_ignores_password_hash_when_built_from_user():
    user = User(id="u1", username="alice", password_hash="secret-hash", role=Role.ADMIN)
    response = UserResponse(**user.model_dump())
    assert "secret-hash" not in response.model_dump_json()
    assert response.role is Role.ADMIN


def test_token_pair_defaults():
    pair = TokenPair(access_token="a", refresh_token="r")
    assert pair.token_type == "bearer"
    assert pair.expires_in == 3600


def test_token_pair_requires_both_tokens():
    with pytest.raises(ValidationError):
        TokenPair(access_token="a")


def test_login_request_has_no_length_limits():
    # Login must accept whatever was stored; limits belong to account creation.
    assert LoginRequest(username="", password="").password == ""


@pytest.mark.parametrize("new_password", ["", "1234567", "p" * 129])
def test_password_change_rejects_new_password_outside_limits(new_password):
    with pytest.raises(ValidationError):
        PasswordChangeRequest(current_password="whatever", new_password=new_password)


def test_password_change_accepts_any_current_password():
    request = PasswordChangeRequest(current_password="x", new_password="newpass12")
    assert request.current_password == "x"


@pytest.mark.parametrize("token", [None, "r"])
def test_logout_refresh_token_is_optional(token):
    assert LogoutRequest(refresh_token=token).refresh_token == token
    assert LogoutRequest().refresh_token is None
