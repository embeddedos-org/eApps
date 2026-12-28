"""Tests for eDB's field-level encryption (``edb.security.encryption``).

``EncryptionManager`` has three modes: a random key, a raw 32-byte key, and a
password from which the key is derived with PBKDF2. These tests cover the
round trip in each mode, data written by one instance being read by another
(the "at rest" case), tampering, wrong keys, malformed input, unicode and the
dict helpers.

The ``edb`` package cannot be imported as a whole (``edb.core`` is missing,
see issue #176), so the module is loaded straight from the source tree. It
needs the ``cryptography`` package; without it the tests are skipped.
"""

import base64
import logging
import os
import sys

import pytest

pytest.importorskip("cryptography")

from cryptography.exceptions import InvalidTag

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.security.encryption import EncryptionManager

# PBKDF2 with 480000 iterations takes a noticeable fraction of a second, so
# password-mode managers are built once per module.
PASSWORD = "correct horse battery staple"


@pytest.fixture(scope="module")
def pw_mgr():
    return EncryptionManager(PASSWORD)


@pytest.fixture(scope="module")
def pw_mgr_again():
    return EncryptionManager(PASSWORD)


@pytest.fixture(scope="module")
def other_pw_mgr():
    return EncryptionManager("a different password")


def _key_mgr():
    return EncryptionManager(bytes(range(32)))


# --- key handling -----------------------------------------------------------


def test_generated_key_is_256_bit_and_unique():
    a, b = EncryptionManager(), EncryptionManager()
    assert len(a.key) == 32
    assert a.key != b.key


def test_raw_key_is_used_as_given():
    key = bytes(range(32))
    assert EncryptionManager(key).key == key


def test_password_key_is_derived_deterministically(pw_mgr, pw_mgr_again, other_pw_mgr):
    assert len(pw_mgr.key) == 32
    assert pw_mgr.key == pw_mgr_again.key
    assert pw_mgr.key != other_pw_mgr.key
    assert pw_mgr.key != PASSWORD.encode()


def test_raw_key_of_wrong_length_is_rejected():
    with pytest.raises(ValueError):
        EncryptionManager(b"short key")


# --- round trips --------------------------------------------------------------


@pytest.mark.parametrize(
    "plaintext",
    [
        "",
        "a",
        "Hello, eDB!",
        "naïve café ✓ 日本語 🔐",
        "line1\nline2\x00end",
        "x" * 100_000,
    ],
    ids=["empty", "one-char", "ascii", "unicode", "control-chars", "100k"],
)
def test_round_trip_with_raw_key(plaintext):
    mgr = _key_mgr()
    assert mgr.decrypt(mgr.encrypt(plaintext)) == plaintext


@pytest.mark.parametrize("plaintext", ["", "secret", "naïve café ✓ 🔐"])
def test_round_trip_with_password(pw_mgr, plaintext):
    assert pw_mgr.decrypt(pw_mgr.encrypt(plaintext)) == plaintext


def test_round_trip_with_generated_key():
    mgr = EncryptionManager()
    assert mgr.decrypt(mgr.encrypt("payload")) == "payload"


def test_ciphertext_is_base64_text_and_not_the_plaintext():
    mgr = _key_mgr()
    token = mgr.encrypt("visible secret")
    assert isinstance(token, str)
    raw = base64.b64decode(token, validate=True)
    assert b"visible secret" not in raw
    # nonce (12) + plaintext (14) + GCM tag (16)
    assert len(raw) == 12 + 14 + 16


def test_password_ciphertext_carries_salt_prefix(pw_mgr):
    raw = base64.b64decode(pw_mgr.encrypt("abc"))
    # salt (16) + nonce (12) + plaintext (3) + tag (16)
    assert len(raw) == 16 + 12 + 3 + 16


def test_same_plaintext_encrypts_differently_each_time():
    mgr = _key_mgr()
    tokens = {mgr.encrypt("same") for _ in range(20)}
    assert len(tokens) == 20


# --- data at rest: another instance must read it -----------------------------


def test_another_instance_with_same_raw_key_decrypts():
    token = _key_mgr().encrypt("persisted")
    assert _key_mgr().decrypt(token) == "persisted"


def test_another_instance_with_same_password_decrypts(pw_mgr, pw_mgr_again):
    token = pw_mgr.encrypt("persisted")
    assert pw_mgr_again.decrypt(token) == "persisted"


# --- failure cases ------------------------------------------------------------


def test_wrong_raw_key_fails():
    token = _key_mgr().encrypt("secret")
    with pytest.raises(InvalidTag):
        EncryptionManager(bytes(32)).decrypt(token)


def test_wrong_password_fails(pw_mgr, other_pw_mgr):
    token = pw_mgr.encrypt("secret")
    with pytest.raises(InvalidTag):
        other_pw_mgr.decrypt(token)


@pytest.mark.parametrize("index", [0, 12, -1], ids=["nonce", "ciphertext", "tag"])
def test_tampered_ciphertext_fails(index):
    mgr = _key_mgr()
    raw = bytearray(base64.b64decode(mgr.encrypt("integrity matters")))
    raw[index] ^= 0x01
    with pytest.raises(InvalidTag):
        mgr.decrypt(base64.b64encode(bytes(raw)).decode())


def test_truncated_ciphertext_fails():
    mgr = _key_mgr()
    raw = base64.b64decode(mgr.encrypt("integrity matters"))
    with pytest.raises(InvalidTag):
        mgr.decrypt(base64.b64encode(raw[:-1]).decode())


def test_input_that_is_not_base64_fails():
    with pytest.raises(ValueError):
        _key_mgr().decrypt("not base64 at all!!")


# --- dict helpers ---------------------------------------------------------------


def test_dict_fields_round_trip_and_leave_others_alone():
    mgr = _key_mgr()
    data = {"name": "Alice", "ssn": "123-45-6789", "card": "4111", "age": 30}
    enc = mgr.encrypt_dict_fields(data, ["ssn", "card"])
    assert enc["name"] == "Alice" and enc["age"] == 30
    assert enc["ssn"] != "123-45-6789" and enc["card"] != "4111"
    assert mgr.decrypt_dict_fields(enc, ["ssn", "card"]) == data


def test_dict_helpers_do_not_mutate_input():
    mgr = _key_mgr()
    data = {"ssn": "123"}
    enc = mgr.encrypt_dict_fields(data, ["ssn"])
    assert data == {"ssn": "123"}
    mgr.decrypt_dict_fields(enc, ["ssn"])
    assert enc["ssn"] != "123"


def test_dict_helpers_skip_missing_and_non_string_fields():
    mgr = _key_mgr()
    data = {"age": 30, "tags": ["a"], "none": None}
    assert mgr.encrypt_dict_fields(data, ["age", "tags", "none", "missing"]) == data
    assert mgr.decrypt_dict_fields(data, ["age", "tags", "none", "missing"]) == data


def test_decrypt_dict_fields_keeps_undecryptable_value_and_logs(caplog):
    mgr = _key_mgr()
    enc = EncryptionManager(bytes(32)).encrypt_dict_fields({"ssn": "123"}, ["ssn"])
    with caplog.at_level(logging.WARNING, logger="edb.security.encryption"):
        out = mgr.decrypt_dict_fields(enc, ["ssn"])
    assert out["ssn"] == enc["ssn"]
    assert "ssn" in caplog.text
