"""Tests for eDB's JWTHandler (desktop-apps/edb/src/edb/auth/jwt_handler.py).

Covers the claims each token carries, expiry, the refresh flow's
``decode_expired_token``, the reserved-claim filter on ``extra_claims``,
tampered and foreign tokens, and the shape of ``create_token_pair``.

Needs PyJWT; the file is skipped when it is not installed.
"""

import os
import sys
from datetime import UTC, datetime, timedelta

import pytest

jwt = pytest.importorskip("jwt")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.auth.jwt_handler import JWTHandler

SECRET = "unit-test-secret-" + "x" * 64


def _handler(**kwargs):
    return JWTHandler(secret_key=SECRET, **kwargs)


def _expired_access_token(handler, user_id="u1"):
    """A correctly signed access token whose exp is an hour ago."""
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "username": "alice",
        "role": "admin",
        "type": "access",
        "iat": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


# -- access tokens -----------------------------------------------------------


def test_access_token_carries_identity_and_type():
    payload = _handler().verify_token(_handler().create_access_token("u1", "alice", "read_only"))
    assert payload["sub"] == "u1"
    assert payload["username"] == "alice"
    assert payload["role"] == "read_only"
    assert payload["type"] == "access"


def test_access_token_expiry_follows_configured_minutes():
    handler = _handler(access_token_expire_minutes=5)
    payload = handler.verify_token(handler.create_access_token("u1", "alice", "admin"))
    assert payload["exp"] - payload["iat"] == 5 * 60


def test_refresh_token_expiry_follows_configured_days():
    handler = _handler(refresh_token_expire_days=3)
    payload = handler.verify_token(handler.create_refresh_token("u1"))
    assert payload["exp"] - payload["iat"] == 3 * 24 * 3600
    assert payload["type"] == "refresh"
    assert "username" not in payload
    assert "role" not in payload


def test_unicode_username_round_trips():
    handler = _handler()
    payload = handler.verify_token(handler.create_access_token("u1", "Zoë 用户", "admin"))
    assert payload["username"] == "Zoë 用户"


# -- extra claims ------------------------------------------------------------


def test_extra_claims_are_added():
    handler = _handler()
    token = handler.create_access_token("u1", "alice", "admin", extra_claims={"tenant": "t-9"})
    assert handler.verify_token(token)["tenant"] == "t-9"


@pytest.mark.parametrize("claim", ["sub", "exp", "iat", "type", "username", "role"])
def test_extra_claims_cannot_override_reserved_claims(claim):
    handler = _handler()
    token = handler.create_access_token("u1", "alice", "read_only", extra_claims={claim: "forged"})
    payload = handler.verify_token(token)
    assert payload is not None
    assert payload[claim] != "forged"


def test_reserved_filter_keeps_role_when_mixed_with_allowed_claims():
    handler = _handler()
    token = handler.create_access_token(
        "u1", "alice", "read_only", extra_claims={"role": "admin", "tenant": "t-1"}
    )
    payload = handler.verify_token(token)
    assert payload["role"] == "read_only"
    assert payload["tenant"] == "t-1"


@pytest.mark.parametrize("extra", [None, {}])
def test_empty_extra_claims_add_nothing(extra):
    handler = _handler()
    payload = handler.verify_token(
        handler.create_access_token("u1", "alice", "admin", extra_claims=extra)
    )
    assert set(payload) == {"sub", "username", "role", "type", "iat", "exp"}


# -- verification failures ---------------------------------------------------


def test_expired_token_is_rejected():
    handler = _handler()
    assert handler.verify_token(_expired_access_token(handler)) is None


def test_zero_minute_expiry_is_already_expired():
    handler = _handler(access_token_expire_minutes=0)
    assert handler.verify_token(handler.create_access_token("u1", "alice", "admin")) is None


@pytest.mark.parametrize("token", ["", "not-a-jwt", "a.b.c", "....", "é.é.é"])
def test_malformed_tokens_are_rejected(token):
    assert _handler().verify_token(token) is None


def test_token_signed_with_other_secret_is_rejected():
    other = JWTHandler(secret_key="a-completely-different-secret-value")
    assert _handler().verify_token(other.create_access_token("u1", "alice", "admin")) is None


def test_tampered_payload_is_rejected():
    handler = _handler()
    header, _payload, signature = handler.create_access_token("u1", "alice", "read_only").split(".")
    forged_payload = jwt.utils.base64url_encode(
        b'{"sub":"u1","username":"alice","role":"admin","type":"access","exp":9999999999}'
    ).decode()
    assert handler.verify_token(f"{header}.{forged_payload}.{signature}") is None


def test_unsigned_alg_none_token_is_rejected():
    payload = {"sub": "u1", "role": "admin", "type": "access", "exp": 9999999999}
    token = jwt.encode(payload, None, algorithm="none")
    assert _handler().verify_token(token) is None


def test_token_with_other_algorithm_is_rejected():
    token = jwt.encode(
        {"sub": "u1", "type": "access", "exp": 9999999999}, SECRET, algorithm="HS512"
    )
    assert _handler().verify_token(token) is None


# -- refresh flow ------------------------------------------------------------


def test_decode_expired_token_reads_expired_payload():
    handler = _handler()
    payload = handler.decode_expired_token(_expired_access_token(handler, user_id="u7"))
    assert payload["sub"] == "u7"
    assert payload["type"] == "access"


def test_decode_expired_token_still_checks_signature():
    other = JWTHandler(secret_key="a-completely-different-secret-value")
    assert _handler().decode_expired_token(other.create_refresh_token("u1")) is None


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
def test_decode_expired_token_rejects_malformed(token):
    assert _handler().decode_expired_token(token) is None


# -- token pair --------------------------------------------------------------


def test_token_pair_shape_and_expires_in_seconds():
    handler = _handler(access_token_expire_minutes=15)
    pair = handler.create_token_pair("u1", "alice", "admin")
    assert set(pair) == {"access_token", "refresh_token", "token_type", "expires_in"}
    assert pair["token_type"] == "bearer"
    assert pair["expires_in"] == 15 * 60
    assert handler.access_expire_minutes == 15


def test_token_pair_tokens_belong_to_same_user_and_differ():
    handler = _handler()
    pair = handler.create_token_pair("u42", "bob", "read_write")
    access = handler.verify_token(pair["access_token"])
    refresh = handler.verify_token(pair["refresh_token"])
    assert access["sub"] == refresh["sub"] == "u42"
    assert access["type"] == "access"
    assert refresh["type"] == "refresh"
    assert pair["access_token"] != pair["refresh_token"]


def test_default_constructor_produces_verifiable_tokens():
    handler = JWTHandler()
    assert handler.access_expire_minutes == 60
    assert handler.verify_token(handler.create_access_token("u1", "a", "admin"))["sub"] == "u1"
