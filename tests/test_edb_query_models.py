"""Tests for eDB's query DSL models (``edb.query.models``).

These pydantic models are the contract between the query parser, the planner
and the JSON the API returns. The tests pin the enum values clients send, the
defaults, the required fields, type validation, the JSON round trip, and that
a mutable default is not shared between results.

The module only needs pydantic, so the tests are skipped without it.
"""

import json
import os
import sys

import pytest

pydantic = pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.query.models import (  # noqa: E402
    DocumentQuery,
    KVQuery,
    QueryType,
    SQLQuery,
    UnifiedQuery,
    UnifiedQueryResult,
)

ValidationError = pydantic.ValidationError


def test_query_type_values_are_the_wire_strings():
    assert [t.value for t in QueryType] == ["sql", "document", "kv"]
    assert QueryType("document") is QueryType.DOCUMENT
    # StrEnum: members compare and format as their plain string.
    assert QueryType.KV == "kv"
    assert f"{QueryType.SQL}" == "sql"


def test_unknown_query_type_is_rejected():
    with pytest.raises(ValueError):
        QueryType("graph")
    with pytest.raises(ValidationError):
        UnifiedQuery(type="graph")


def test_each_query_model_defaults_its_own_type():
    assert SQLQuery(action="select", table="t").type == QueryType.SQL
    assert DocumentQuery(action="find", collection="c").type == QueryType.DOCUMENT
    assert KVQuery(action="get").type == QueryType.KV


def test_sql_query_optional_fields_default_to_none():
    q = SQLQuery(action="select", table="t")
    for name in ("columns", "data", "where", "order_by", "limit", "offset", "raw_sql", "params"):
        assert getattr(q, name) is None, name


def test_document_query_defaults():
    q = DocumentQuery(action="find", collection="c")
    assert q.merge is True
    assert (q.data, q.filter, q.doc_id, q.limit, q.offset) == (None,) * 5


def test_kv_query_defaults_and_any_value():
    assert KVQuery(action="get").model_dump() == {
        "type": QueryType.KV,
        "action": "get",
        "key": None,
        "value": None,
        "ttl": None,
        "prefix": None,
    }
    for value in (0, False, "", [], {"nested": [1, {"a": None}]}, "ünïcödé"):
        assert KVQuery(action="set", key="k", value=value).value == value


@pytest.mark.parametrize(
    ("model", "kwargs", "missing"),
    [
        (SQLQuery, {"table": "t"}, "action"),
        (SQLQuery, {"action": "select"}, "table"),
        (DocumentQuery, {"collection": "c"}, "action"),
        (DocumentQuery, {"action": "find"}, "collection"),
        (KVQuery, {}, "action"),
        (UnifiedQueryResult, {}, "query_type"),
    ],
)
def test_required_fields(model, kwargs, missing):
    with pytest.raises(ValidationError) as exc:
        model(**kwargs)
    errors = exc.value.errors()
    assert [e["loc"] for e in errors] == [(missing,)]
    assert errors[0]["type"] == "missing"


@pytest.mark.parametrize(
    ("model", "kwargs"),
    [
        (SQLQuery, {"action": "select", "table": "t", "limit": "ten"}),
        (SQLQuery, {"action": "select", "table": "t", "columns": "id"}),
        (SQLQuery, {"action": "select", "table": "t", "where": ["id", 1]}),
        (DocumentQuery, {"action": "find", "collection": "c", "offset": 1.5}),
        (DocumentQuery, {"action": "find", "collection": "c", "filter": "x"}),
        (KVQuery, {"action": "set", "ttl": "soon"}),
    ],
)
def test_wrong_field_types_are_rejected(model, kwargs):
    with pytest.raises(ValidationError):
        model(**kwargs)


def test_unified_query_round_trips_through_json():
    original = UnifiedQuery(
        type=QueryType.SQL,
        sql=SQLQuery(
            action="select",
            table="users",
            columns=["id"],
            where={"name": "Zoë"},
            limit=10,
            params=[1, "two", None],
        ),
    )
    text = original.model_dump_json()
    payload = json.loads(text)
    assert payload["type"] == "sql"
    assert payload["sql"]["type"] == "sql"
    assert payload["document"] is None and payload["kv"] is None
    assert UnifiedQuery.model_validate_json(text) == original


def test_unified_query_accepts_nested_dicts():
    q = UnifiedQuery.model_validate(
        {"type": "kv", "kv": {"action": "set", "key": "k", "value": [1]}}
    )
    assert isinstance(q.kv, KVQuery)
    assert q.kv.value == [1]


def test_result_defaults():
    r = UnifiedQueryResult(query_type=QueryType.DOCUMENT)
    assert (r.success, r.data, r.error, r.row_count, r.metadata) == (True, None, None, 0, {})


def test_result_metadata_is_not_shared_between_results():
    first = UnifiedQueryResult(query_type=QueryType.SQL)
    second = UnifiedQueryResult(query_type=QueryType.SQL)
    first.metadata["columns"] = ["id"]
    assert second.metadata == {}


def test_result_json_dump_uses_plain_strings():
    r = UnifiedQueryResult(success=False, query_type=QueryType.KV, error="boom", metadata={"k": 1})
    assert r.model_dump(mode="json") == {
        "success": False,
        "query_type": "kv",
        "data": None,
        "error": "boom",
        "row_count": 0,
        "metadata": {"k": 1},
    }
