"""An eDB admin must not be able to give up their own admin role.

With one admin, that left nobody who could undo it, and the next start failed:
no admin was found, and creating "admin" again hit the existing username.
"""

import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def call():
    with edb_modules() as load:
        admin = load("edb.api.routes.admin")
        updates = []
        state = types.SimpleNamespace(
            user_manager=types.SimpleNamespace(
                update_role=lambda user_id, role: updates.append((user_id, role.value)) or True
            ),
            audit=types.SimpleNamespace(log=lambda **entry: None),
        )

        def call(user_id, role):
            request = admin.UpdateRoleRequest(role=admin.Role(role))
            return admin.update_user_role(user_id, request, state, {"sub": "admin-1"})

        call.updates = updates
        call.HTTPException = admin.HTTPException
        yield call


@pytest.mark.parametrize("role", ["read_only", "read_write"])
def test_own_admin_role_cannot_be_removed(call, role):
    with pytest.raises(call.HTTPException) as error:
        call("admin-1", role)
    assert error.value.status_code == 400
    assert call.updates == []


def test_another_user_can_be_demoted(call):
    assert call("user-2", "read_only") == {"message": "Role updated to read_only"}
    assert call.updates == [("user-2", "read_only")]


def test_setting_your_own_role_to_admin_is_allowed(call):
    assert call("admin-1", "admin") == {"message": "Role updated to admin"}
