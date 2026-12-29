"""POST /auth/password must check its body like the other eDB routes.

The route took a plain dict: a missing field was a KeyError (HTTP 500) and a
new password of one character was accepted.
"""

import inspect
import types

import pytest
from edb_loader import edb_modules

AUDIT = types.SimpleNamespace(log=lambda **entry: None)


@pytest.fixture
def load():
    with edb_modules() as load:
        yield load


def test_route_uses_the_password_change_model(load):
    auth = load("edb.api.routes.auth")
    body = inspect.signature(auth.change_password).parameters["body"]
    assert body.annotation == "PasswordChangeRequest"
    assert auth.PasswordChangeRequest is load("edb.auth.models").PasswordChangeRequest


def test_route_passes_both_passwords_on(load):
    auth = load("edb.api.routes.auth")
    calls = []
    users = types.SimpleNamespace(change_password=lambda *args: calls.append(args) or True)
    body = auth.PasswordChangeRequest(current_password="old-pass", new_password="new-pass-1")
    state = types.SimpleNamespace(user_manager=users, audit=AUDIT)
    auth.change_password(body, {"sub": "u1"}, state)
    assert calls == [("u1", "old-pass", "new-pass-1")]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"current_password": "old-pass"},
        {"current_password": "old-pass", "new_password": "x"},
    ],
)
def test_bad_bodies_are_rejected_with_422(body):
    """Through real FastAPI; skipped where eDB's packages are not installed."""
    fastapi = pytest.importorskip("fastapi")
    for package in ("pydantic_settings", "httpx", "bcrypt", "jwt", "cryptography"):
        pytest.importorskip(package)
    from fastapi.testclient import TestClient

    with edb_modules(real_packages=True) as load:
        auth = load("edb.api.routes.auth")
        users = types.SimpleNamespace(change_password=lambda *args: True)
        app = fastapi.FastAPI()
        app.include_router(auth.router, prefix="/auth")
        app.dependency_overrides[auth.get_current_user] = lambda: {"sub": "u1"}
        app.dependency_overrides[auth.get_app_state] = lambda: types.SimpleNamespace(
            user_manager=users, audit=AUDIT
        )
        client = TestClient(app, raise_server_exceptions=False)
        assert client.post("/auth/password", json=body).status_code == 422
        good = {"current_password": "old-pass", "new_password": "new-pass-1"}
        assert client.post("/auth/password", json=good).status_code == 200
