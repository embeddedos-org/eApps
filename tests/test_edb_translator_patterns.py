"""Regression tests: eDB ebot must reach its "find ... where" and "get key" rules.

``NLQueryTranslator._rule_based_translate`` tries a generic
``(show|list|get|display|find) <table>`` -> SELECT rule before the more
specific rules for "find <collection> where <k>=<v>" and "get key <k>".
Because the generic rule also matches those phrases, the specific rules
were never reached: "find users where name=alice" became an unfiltered
SELECT of every row, and "get key session" became a SELECT from a table
called "key".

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


def test_find_where_keeps_the_filter():
    q = translate("find users where name=alice")
    assert q == {
        "type": "document",
        "action": "find",
        "collection": "users",
        "filter": {"name": "alice"},
    }


def test_find_in_where_keeps_the_filter():
    q = translate("find in orders where status = 'open'")
    assert q["action"] == "find"
    assert q["collection"] == "orders"
    assert q["filter"] == {"status": "open"}


def test_get_key_is_a_kv_lookup():
    q = translate("get key session")
    assert q == {"type": "kv", "action": "get", "key": "session"}


def test_plain_show_find_get_still_select():
    for text, table in [
        ("show all users", "users"),
        ("find orders", "orders"),
        ("get products", "products"),
        ("list from items", "items"),
    ]:
        q = translate(text)
        assert q["type"] == "sql", text
        assert q["action"] == "select", text
        assert q["table"] == table, text
