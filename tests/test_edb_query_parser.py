"""Tests for eDB's query DSL parser (``edb.query.parser.QueryParser``).

The parser turns a query dict, as sent to the API or produced by the ebot
translator, into a typed ``UnifiedQuery`` for the planner. These tests cover
every query type and its aliases, every action, the required-field checks and
the errors raised for bad input.

The parser and its models only need pydantic, so the tests are skipped when
pydantic is not installed. They do not touch ``edb.core``.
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

from edb.query.models import QueryType  # noqa: E402
from edb.query.parser import QueryParseError, QueryParser  # noqa: E402


@pytest.fixture
def parser():
    return QueryParser()


# --- type resolution -------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("sql", QueryType.SQL),
        ("relational", QueryType.SQL),
        ("document", QueryType.DOCUMENT),
        ("doc", QueryType.DOCUMENT),
        ("nosql", QueryType.DOCUMENT),
        ("kv", QueryType.KV),
        ("key_value", QueryType.KV),
        ("keyvalue", QueryType.KV),
    ],
)
def test_every_type_alias_resolves(parser, raw, expected):
    payload = {
        QueryType.SQL: {"action": "select", "table": "t"},
        QueryType.DOCUMENT: {"action": "find", "collection": "c"},
        QueryType.KV: {"action": "get", "key": "k"},
    }[expected]
    q = parser.parse({"type": raw, **payload})
    assert q.type == expected


def test_type_and_action_are_case_insensitive(parser):
    q = parser.parse({"type": "SQL", "action": "SELECT", "table": "users"})
    assert q.type == QueryType.SQL
    assert q.sql.action == "select"


@pytest.mark.parametrize("raw", ["graph", "", "sql ", "sqlite"])
def test_unknown_type_is_rejected(parser, raw):
    with pytest.raises(QueryParseError, match="Invalid query type"):
        parser.parse({"type": raw, "action": "select", "table": "t"})


def test_missing_type_is_rejected(parser):
    with pytest.raises(QueryParseError, match="Invalid query type"):
        parser.parse({"action": "select", "table": "t"})


# Regression: a non-string "type" or "action" (null, a number, a list) used to
# reach str.lower() and escape as AttributeError instead of QueryParseError.
@pytest.mark.parametrize("bad", [None, 1, ["sql"], {"sql": True}])
def test_non_string_type_raises_parse_error(parser, bad):
    with pytest.raises(QueryParseError, match="Invalid query type"):
        parser.parse({"type": bad, "action": "select", "table": "t"})


@pytest.mark.parametrize(
    "base",
    [
        {"type": "sql", "table": "t"},
        {"type": "document", "collection": "c"},
        {"type": "kv", "key": "k"},
    ],
)
@pytest.mark.parametrize("bad", [None, 7, ["select"]])
def test_non_string_action_raises_parse_error(parser, base, bad):
    with pytest.raises(QueryParseError, match="action"):
        parser.parse({**base, "action": bad})


# --- SQL -------------------------------------------------------------------


@pytest.mark.parametrize("action", sorted(QueryParser.VALID_SQL_ACTIONS - {"raw"}))
def test_sql_actions_with_table_are_accepted(parser, action):
    q = parser.parse({"type": "sql", "action": action, "table": "users"})
    assert q.sql.action == action
    assert q.sql.table == "users"
    assert q.document is None and q.kv is None


def test_sql_fields_are_carried_through(parser):
    q = parser.parse(
        {
            "type": "sql",
            "action": "select",
            "table": "users",
            "columns": ["id", "name"],
            "where": {"id": 3},
            "order_by": "name",
            "limit": 10,
            "offset": 20,
        }
    )
    assert q.sql.columns == ["id", "name"]
    assert q.sql.where == {"id": 3}
    assert q.sql.order_by == "name"
    assert (q.sql.limit, q.sql.offset) == (10, 20)
    assert q.sql.data is None and q.sql.raw_sql is None


def test_sql_raw_needs_no_table(parser):
    q = parser.parse({"type": "sql", "action": "raw", "raw_sql": "SELECT ?", "params": [1]})
    assert q.sql.table == ""
    assert q.sql.raw_sql == "SELECT ?"
    assert q.sql.params == [1]


@pytest.mark.parametrize("table", [None, ""])
def test_sql_without_table_is_rejected(parser, table):
    query = {"type": "sql", "action": "select"}
    if table is not None:
        query["table"] = table
    with pytest.raises(QueryParseError, match="'table'"):
        parser.parse(query)


@pytest.mark.parametrize("action", ["", "drop", "truncate", "find"])
def test_unknown_sql_action_is_rejected(parser, action):
    with pytest.raises(QueryParseError, match="Invalid SQL action"):
        parser.parse({"type": "sql", "action": action, "table": "t"})


# --- document --------------------------------------------------------------


@pytest.mark.parametrize("action", sorted(QueryParser.VALID_DOC_ACTIONS))
def test_document_actions_are_accepted(parser, action):
    q = parser.parse({"type": "document", "action": action, "collection": "notes"})
    assert q.document.action == action
    assert q.document.collection == "notes"


def test_document_merge_defaults_to_true_and_can_be_turned_off(parser):
    base = {"type": "doc", "action": "update", "collection": "c", "doc_id": "1"}
    assert parser.parse(base).document.merge is True
    assert parser.parse({**base, "merge": False}).document.merge is False


def test_document_fields_are_carried_through(parser):
    q = parser.parse(
        {
            "type": "document",
            "action": "find",
            "collection": "notes",
            "filter": {"tag": "x"},
            "limit": 5,
            "offset": 1,
        }
    )
    assert q.document.filter == {"tag": "x"}
    assert (q.document.limit, q.document.offset) == (5, 1)


def test_list_collections_needs_no_collection(parser):
    q = parser.parse({"type": "document", "action": "list_collections"})
    assert q.document.collection == ""


def test_document_without_collection_is_rejected(parser):
    with pytest.raises(QueryParseError, match="'collection'"):
        parser.parse({"type": "document", "action": "find"})


def test_unknown_document_action_is_rejected(parser):
    with pytest.raises(QueryParseError, match="Invalid document action"):
        parser.parse({"type": "document", "action": "select", "collection": "c"})


# --- key-value -------------------------------------------------------------


@pytest.mark.parametrize("action", sorted(QueryParser.VALID_KV_ACTIONS))
def test_kv_actions_are_accepted(parser, action):
    q = parser.parse({"type": "kv", "action": action})
    assert q.kv.action == action


def test_kv_fields_are_carried_through(parser):
    q = parser.parse({"type": "kv", "action": "set", "key": "k", "value": {"a": [1, 2]}, "ttl": 30})
    assert q.kv.key == "k"
    assert q.kv.value == {"a": [1, 2]}
    assert q.kv.ttl == 30


def test_kv_keeps_unicode_keys_and_values(parser):
    q = parser.parse({"type": "kv", "action": "set", "key": "clé-🔑", "value": "värde"})
    assert (q.kv.key, q.kv.value) == ("clé-🔑", "värde")


def test_unknown_kv_action_is_rejected(parser):
    with pytest.raises(QueryParseError, match="Invalid KV action"):
        parser.parse({"type": "kv", "action": "put", "key": "k"})


def test_parse_does_not_modify_the_input(parser):
    query = {"type": "SQL", "action": "Select", "table": "t", "where": {"a": 1}}
    snapshot = {**query, "where": dict(query["where"])}
    parser.parse(query)
    assert query == snapshot
