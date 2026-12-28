"""Tests for eDB's RBACManager (desktop-apps/edb/src/edb/auth/rbac.py).

Covers the built-in role matrix, string and unknown roles, custom roles,
``check_permission``'s error, the convenience helpers, and isolation: one
manager's roles must not change through a returned or passed-in set, and must
not leak into other managers or into ``ROLE_PERMISSIONS``.

Needs pydantic (``edb.auth.models`` is built on it); the file is skipped when
it is not installed.
"""

import os
import sys

import pytest

pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.auth.models import ROLE_PERMISSIONS, Permission, Role
from edb.auth.rbac import PermissionDeniedError, RBACManager

READ_WRITE = {
    Permission.DB_READ,
    Permission.DB_WRITE,
    Permission.DB_DELETE,
    Permission.DB_CREATE_TABLE,
    Permission.EBOT_QUERY,
}
READ_ONLY = {Permission.DB_READ, Permission.EBOT_QUERY}


@pytest.mark.parametrize(
    ("role", "expected"),
    [(Role.ADMIN, set(Permission)), (Role.READ_WRITE, READ_WRITE), (Role.READ_ONLY, READ_ONLY)],
)
def test_full_permission_matrix(role, expected):
    rbac = RBACManager()
    for perm in Permission:
        assert rbac.has_permission(role, perm) is (perm in expected), (role, perm)
    assert rbac.get_permissions(role) == expected


@pytest.mark.parametrize("role", list(Role))
def test_string_role_matches_enum_role(role):
    rbac = RBACManager()
    assert rbac.get_permissions(role.value) == rbac.get_permissions(role)
    for perm in Permission:
        assert rbac.has_permission(role.value, perm) == rbac.has_permission(role, perm)


@pytest.mark.parametrize("name", ["", "superuser", "ADMIN", " admin", "admin ", "管理者"])
def test_unknown_role_has_no_permissions(name):
    rbac = RBACManager()
    assert rbac.get_permissions(name) == set()
    for perm in Permission:
        assert not rbac.has_permission(name, perm)


def test_check_permission_passes_silently_when_allowed():
    assert RBACManager().check_permission(Role.READ_WRITE, Permission.DB_WRITE) is None


def test_check_permission_error_names_role_and_permission():
    with pytest.raises(PermissionDeniedError, match=r"read_only.*db:drop_table"):
        RBACManager().check_permission(Role.READ_ONLY, Permission.DB_DROP_TABLE)


def test_check_permission_on_unknown_role_raises():
    with pytest.raises(PermissionDeniedError, match="ghost"):
        RBACManager().check_permission("ghost", Permission.DB_READ)


def test_custom_role_permissions():
    rbac = RBACManager()
    rbac.create_custom_role("auditor", {Permission.ADMIN_AUDIT})
    assert rbac.get_permissions("auditor") == {Permission.ADMIN_AUDIT}
    assert rbac.has_permission("auditor", Permission.ADMIN_AUDIT)
    assert not rbac.can_read("auditor")
    with pytest.raises(PermissionDeniedError):
        rbac.check_permission("auditor", Permission.DB_READ)


def test_custom_role_with_no_permissions():
    rbac = RBACManager()
    rbac.create_custom_role("nobody", set())
    assert rbac.get_permissions("nobody") == set()
    assert not rbac.has_permission("nobody", Permission.DB_READ)


def test_redefining_custom_role_replaces_permissions():
    rbac = RBACManager()
    rbac.create_custom_role("ops", {Permission.DB_READ})
    rbac.create_custom_role("ops", {Permission.DB_WRITE})
    assert rbac.get_permissions("ops") == {Permission.DB_WRITE}


def test_custom_role_cannot_shadow_builtin_role():
    rbac = RBACManager()
    rbac.create_custom_role("read_only", set(Permission))
    assert not rbac.is_admin("read_only")
    assert rbac.get_permissions(Role.READ_ONLY) == READ_ONLY


def test_custom_roles_are_per_manager():
    first = RBACManager()
    first.create_custom_role("analyst", {Permission.DB_READ})
    assert not RBACManager().has_permission("analyst", Permission.DB_READ)


@pytest.mark.parametrize(
    ("role", "read", "write", "delete", "admin"),
    [
        (Role.ADMIN, True, True, True, True),
        (Role.READ_WRITE, True, True, True, False),
        (Role.READ_ONLY, True, False, False, False),
        ("unknown", False, False, False, False),
    ],
)
def test_convenience_helpers(role, read, write, delete, admin):
    rbac = RBACManager()
    assert rbac.can_read(role) is read
    assert rbac.can_write(role) is write
    assert rbac.can_delete(role) is delete
    assert rbac.is_admin(role) is admin


def test_permission_denied_error_is_an_exception():
    assert issubclass(PermissionDeniedError, Exception)


# -- isolation (regression) --------------------------------------------------


def test_changing_returned_set_does_not_grant_permission():
    rbac = RBACManager()
    rbac.get_permissions(Role.READ_ONLY).add(Permission.ADMIN_USERS)
    assert not rbac.is_admin(Role.READ_ONLY)


def test_changing_returned_set_does_not_leak_to_other_managers():
    RBACManager().get_permissions(Role.READ_WRITE).add(Permission.DB_DROP_TABLE)
    assert not RBACManager().has_permission(Role.READ_WRITE, Permission.DB_DROP_TABLE)
    assert Permission.DB_DROP_TABLE not in ROLE_PERMISSIONS[Role.READ_WRITE]


def test_changing_returned_custom_role_set_does_not_grant_permission():
    rbac = RBACManager()
    rbac.create_custom_role("analyst", {Permission.DB_READ})
    rbac.get_permissions("analyst").add(Permission.DB_DELETE)
    assert not rbac.can_delete("analyst")


def test_changing_passed_in_set_after_creation_does_not_change_role():
    rbac = RBACManager()
    perms = {Permission.DB_READ}
    rbac.create_custom_role("analyst", perms)
    perms.add(Permission.ADMIN_USERS)
    assert not rbac.is_admin("analyst")
