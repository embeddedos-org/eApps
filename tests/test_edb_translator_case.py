"""Regression tests: eDB ebot must keep the case of the values it is given.

``NLQueryTranslator._rule_based_translate`` lower-cased the whole query
before matching it, and took the captured groups from that lower-cased
copy. Every value therefore reached the database in lower case:
"add name=Alice to users" inserted "alice", and
"delete from users where name=Bob" looked for "bob", which matches no row
in a case-sensitive comparison.

The eDB package cannot be imported as a whole (``edb.core`` is missing,
see issue #176), so the translator is loaded straight from its source tree.
It only needs pydantic.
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

from edb.ebot.translator import NLQueryTranslator


def translate(text):
    result = NLQueryTranslator().translate(text)
    assert result.error is None, result.error
    return result.translated_query


def test_insert_keeps_value_case():
    q = translate("add name=Alice city=NYC to users")
    assert q["action"] == "insert"
    assert q["data"] == {"name": "Alice", "city": "NYC"}


def test_insert_keyword_case_still_ignored():
    q = translate("INSERT name=Alice INTO users")
    assert q["action"] == "insert"
    assert q["table"] == "users"
    assert q["data"] == {"name": "Alice"}


def test_delete_keeps_where_value_case():
    q = translate("delete from users where name='Bob Smith'")
    assert q["action"] == "delete"
    assert q["where"] == {"name": "Bob Smith"}


def test_kv_get_keeps_key_case():
    q = translate("get 'Session:ABC'")
    assert q == {"type": "kv", "action": "get", "key": "Session:ABC"}


def test_upper_case_keywords_still_understood():
    assert translate("SHOW ALL users")["action"] == "select"
    assert translate("Count orders")["action"] == "count"
