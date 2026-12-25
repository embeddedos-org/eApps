"""Regression tests: the ebot sanitizer must apply the same permissions as RBAC.

``PromptSanitizer.validate_translation`` kept its own list of write actions
and only refused them for the role "read_only". That list missed
``create_table``, so a read-only user could create tables through ebot, and
it let "read_write" run ``drop_table`` although ``ROLE_PERMISSIONS`` gives
that role no ``db:drop_table``. Any role name other than "read_only" was
allowed everything.

The eDB package cannot be imported as a whole (``edb.core`` is missing,
see issue #176), so the modules are loaded straight from the source tree.
They only need pydantic.
"""

import os
import sys

import pytest

pytest.importorskip("pydantic")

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

from edb.ebot.models import TranslationResult
from edb.ebot.sanitizer import PromptSanitizer


def validate(query, role):
    result = TranslationResult(
        original_text="q", translated_query=query, confidence=0.8
    )
    return PromptSanitizer().validate_translation(result, role)


CREATE = {
    "type": "sql",
    "action": "create_table",
    "table": "t",
    "data": {"columns": []},
}
DROP = {"type": "sql", "action": "drop_table", "table": "users"}


def test_read_only_cannot_create_table():
    validated = validate(CREATE, "read_only")
    assert validated.error is not None
    assert "Permission denied" in validated.error


def test_read_write_cannot_drop_table():
    validated = validate(DROP, "read_write")
    assert validated.error is not None
    assert "Permission denied" in validated.error


def test_unknown_role_cannot_write():
    validated = validate({"type": "sql", "action": "delete", "table": "users"}, "guest")
    assert validated.error is not None
    assert "Permission denied" in validated.error


@pytest.mark.parametrize(
    "query, role",
    [
        (CREATE, "read_write"),
        (DROP, "admin"),
        (
            {"type": "sql", "action": "insert", "table": "t", "data": {"a": 1}},
            "read_write",
        ),
        ({"type": "kv", "action": "set", "key": "k", "value": 1}, "read_write"),
        (
            {"type": "sql", "action": "delete", "table": "t", "where": {"a": 1}},
            "read_write",
        ),
        ({"type": "sql", "action": "select", "table": "t"}, "read_only"),
        ({"type": "kv", "action": "get", "key": "k"}, "read_only"),
    ],
)
def test_allowed_actions_still_pass(query, role):
    assert validate(query, role).error is None


@pytest.mark.parametrize("action", ["insert", "update", "delete", "set", "drop_table"])
def test_read_only_still_refused_writes(action):
    validated = validate({"type": "sql", "action": action, "table": "t"}, "read_only")
    assert validated.error is not None
    assert "Permission denied" in validated.error
