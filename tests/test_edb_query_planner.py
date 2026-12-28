"""Tests for eDB's query planner (``edb.query.planner.QueryPlanner``).

The planner routes a parsed ``UnifiedQuery`` to the relational, document or
key-value store of a ``Database`` and wraps the answer in a
``UnifiedQueryResult``. These tests drive it through ``QueryParser`` (the path
the ebot API route takes) against recording fake stores, and check the routing,
the arguments each store receives, the validation errors and the error path.

``edb.core`` (the storage engine) is missing from the repository (issue #176),
so ``planner.py`` cannot be imported as it stands. When the real module cannot
be imported, stand-ins for ``edb.core.database.Database`` and
``edb.core.models.ColumnDefinition`` / ``TableSchema`` are registered. That is
the boundary the planner owns: it only calls methods on ``database.sql``,
``database.docs`` and ``database.kv``. The planner itself is not mocked.
"""

import os
import sys
import types
from dataclasses import dataclass, field

import pytest

pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)


@dataclass
class ColumnDefinition:
    name: str
    col_type: str = "TEXT"
    primary_key: bool = False
    nullable: bool = True


@dataclass
class TableSchema:
    name: str
    columns: list = field(default_factory=list)


try:
    import edb.core.database
    import edb.core.models  # noqa: F401
except ImportError:
    core = types.ModuleType("edb.core")
    core.__path__ = []
    database_mod = types.ModuleType("edb.core.database")
    database_mod.Database = object
    models_mod = types.ModuleType("edb.core.models")
    models_mod.ColumnDefinition = ColumnDefinition
    models_mod.TableSchema = TableSchema
    sys.modules["edb.core"] = core
    sys.modules["edb.core.database"] = database_mod
    sys.modules["edb.core.models"] = models_mod

from edb.query.models import QueryType, UnifiedQuery  # noqa: E402
from edb.query.parser import QueryParser  # noqa: E402
from edb.query.planner import QueryPlanner  # noqa: E402

# --- fakes for the Database boundary -----------------------------------------


@dataclass
class _WriteResult:
    affected_rows: int
    last_row_id: int | None = None


@dataclass
class _QueryResult:
    rows: list
    columns: list
    row_count: int = 0
    affected_rows: int = 0


class _Dumpable:
    def __init__(self, payload):
        self.payload = payload

    def model_dump(self, mode=None):
        assert mode == "json"
        return dict(self.payload)


class _SQLStore:
    def __init__(self):
        self.calls = []
        self.tables = {}

    def select(self, **kwargs):
        self.calls.append(("select", kwargs))
        return _QueryResult(rows=list(self.tables.get(kwargs["table"], [])), columns=[])

    def insert(self, table, data):
        self.calls.append(("insert", table, data))
        rows = self.tables.setdefault(table, [])
        rows.append(dict(data))
        return _WriteResult(affected_rows=1, last_row_id=len(rows))

    def update(self, table, data, where):
        self.calls.append(("update", table, data, where))
        return _WriteResult(affected_rows=2)

    def delete(self, table, where):
        self.calls.append(("delete", table, where))
        return _WriteResult(affected_rows=3)

    def execute_raw(self, sql, params):
        self.calls.append(("raw", sql, params))
        if sql.startswith("SELECT"):
            return _QueryResult(rows=[{"x": 1}], columns=["x"], row_count=1)
        return _QueryResult(rows=[], columns=[], affected_rows=4)

    def create_table(self, schema):
        self.calls.append(("create_table", schema))

    def drop_table(self, table):
        self.calls.append(("drop_table", table))


class _DocStore:
    def __init__(self):
        self.calls = []

    def find(self, **kwargs):
        self.calls.append(("find", kwargs))
        return [_Dumpable({"_id": "a"}), _Dumpable({"_id": "b"})]

    def find_by_id(self, collection, doc_id):
        self.calls.append(("find_by_id", collection, doc_id))
        return _Dumpable({"_id": doc_id}) if doc_id == "known" else None

    def insert(self, collection, data, doc_id):
        self.calls.append(("insert", collection, data, doc_id))
        return _Dumpable({"_id": doc_id or "new", **data})

    def update(self, collection, doc_id, data, merge):
        self.calls.append(("update", collection, doc_id, data, merge))
        return _Dumpable({"_id": doc_id, **data}) if doc_id == "known" else None

    def delete(self, collection, doc_id):
        self.calls.append(("delete", collection, doc_id))
        return doc_id == "known"

    def count(self, collection, filter_dict):
        self.calls.append(("count", collection, filter_dict))
        return 7

    def list_collections(self):
        return ["logs", "notes"]


class _KVStore:
    def __init__(self):
        self.data = {}
        self.calls = []

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, ttl):
        self.calls.append(("set", key, value, ttl))
        self.data[key] = value
        return _Dumpable({"key": key, "value": value, "ttl": ttl})

    def delete(self, key):
        return self.data.pop(key, None) is not None

    def list_keys(self, prefix):
        self.calls.append(("list", prefix))
        return sorted(k for k in self.data if prefix is None or k.startswith(prefix))

    def exists(self, key):
        return key in self.data

    def count(self):
        return len(self.data)


class _Database:
    def __init__(self):
        self.sql = _SQLStore()
        self.docs = _DocStore()
        self.kv = _KVStore()


@pytest.fixture
def db():
    return _Database()


@pytest.fixture
def run(db):
    parser = QueryParser()
    planner = QueryPlanner(db)
    return lambda query: planner.execute(parser.parse(query))


# --- SQL ---------------------------------------------------------------------


def test_sql_select_passes_every_option_and_reports_columns(run, db):
    db.sql.tables["users"] = [{"id": 1, "name": "Ann"}, {"id": 2, "name": "Bo"}]
    res = run(
        {
            "type": "sql",
            "action": "select",
            "table": "users",
            "columns": ["id", "name"],
            "where": {"id": 1},
            "order_by": "name",
            "limit": 5,
            "offset": 1,
        }
    )
    assert res.success and res.query_type == QueryType.SQL
    assert res.row_count == 2
    assert res.metadata == {"columns": ["id", "name"]}
    assert db.sql.calls == [
        (
            "select",
            {
                "table": "users",
                "columns": ["id", "name"],
                "where": {"id": 1},
                "order_by": "name",
                "limit": 5,
                "offset": 1,
            },
        )
    ]


def test_sql_select_on_empty_table_has_no_columns(run):
    res = run({"type": "sql", "action": "select", "table": "empty"})
    assert res.success
    assert (res.data, res.row_count, res.metadata) == ([], 0, {"columns": []})


# Regression: the planner reported ``affected_rows`` (always 1 for one insert)
# as ``last_row_id``, so every insert after the first showed id 1.
def test_sql_insert_reports_the_new_row_id(run, db):
    first = run({"type": "sql", "action": "insert", "table": "t", "data": {"v": "a"}})
    second = run({"type": "sql", "action": "insert", "table": "t", "data": {"v": "b"}})
    third = run({"type": "sql", "action": "insert", "table": "t", "data": {"v": "c"}})
    assert [r.data["last_row_id"] for r in (first, second, third)] == [1, 2, 3]
    assert all(r.row_count == 1 for r in (first, second, third))


def test_sql_insert_without_data_is_refused_before_the_store(run, db):
    res = run({"type": "sql", "action": "insert", "table": "t"})
    assert not res.success and res.error == "Insert requires 'data'"
    assert db.sql.calls == []


def test_sql_update_and_delete_report_affected_rows(run, db):
    upd = run(
        {
            "type": "sql",
            "action": "update",
            "table": "t",
            "data": {"v": 1},
            "where": {"id": 1},
        }
    )
    dele = run({"type": "sql", "action": "delete", "table": "t", "where": {"id": 1}})
    assert (upd.row_count, dele.row_count) == (2, 3)
    assert db.sql.calls == [
        ("update", "t", {"v": 1}, {"id": 1}),
        ("delete", "t", {"id": 1}),
    ]


@pytest.mark.parametrize(
    ("query", "error"),
    [
        ({"action": "update", "data": {"v": 1}}, "Update requires 'data' and 'where'"),
        (
            {"action": "update", "where": {"id": 1}},
            "Update requires 'data' and 'where'",
        ),
        ({"action": "delete"}, "Delete requires 'where'"),
        ({"action": "delete", "where": {}}, "Delete requires 'where'"),
    ],
)
def test_sql_update_and_delete_need_a_where_clause(run, db, query, error):
    res = run({"type": "sql", "table": "t", **query})
    assert not res.success and res.error == error
    assert db.sql.calls == []


def test_sql_raw_select_and_write(run, db):
    sel = run({"type": "sql", "action": "raw", "raw_sql": "SELECT ?", "params": [1]})
    wr = run({"type": "sql", "action": "raw", "raw_sql": "DELETE FROM t"})
    assert (sel.data, sel.row_count, sel.metadata) == (
        [{"x": 1}],
        1,
        {"columns": ["x"]},
    )
    assert (wr.data, wr.row_count) == (None, 4)
    assert db.sql.calls == [("raw", "SELECT ?", (1,)), ("raw", "DELETE FROM t", None)]


def test_sql_raw_without_sql_is_refused(run, db):
    res = run({"type": "sql", "action": "raw"})
    assert not res.success and res.error == "Raw query requires 'raw_sql'"
    assert db.sql.calls == []


def test_sql_create_and_drop_table(run, db):
    created = run(
        {
            "type": "sql",
            "action": "create_table",
            "table": "pets",
            "data": {"columns": [{"name": "id", "primary_key": True}, {"name": "name"}]},
        }
    )
    dropped = run({"type": "sql", "action": "drop_table", "table": "pets"})
    assert created.data == {"table_created": "pets"}
    assert dropped.data == {"table_dropped": "pets"}
    (_, schema), drop_call = db.sql.calls
    assert schema.name == "pets"
    assert [c.name for c in schema.columns] == ["id", "name"]
    assert schema.columns[0].primary_key is True
    assert drop_call == ("drop_table", "pets")


@pytest.mark.parametrize("data", [None, {}, {"cols": []}])
def test_sql_create_table_needs_a_columns_list(run, db, data):
    query = {"type": "sql", "action": "create_table", "table": "pets"}
    if data is not None:
        query["data"] = data
    res = run(query)
    assert not res.success and "requires 'data' with 'columns'" in res.error
    assert db.sql.calls == []


# --- documents -----------------------------------------------------------------


def test_document_find_dumps_each_document(run, db):
    res = run(
        {
            "type": "document",
            "action": "find",
            "collection": "logs",
            "filter": {"lvl": "e"},
            "limit": 2,
            "offset": 0,
        }
    )
    assert (res.data, res.row_count) == ([{"_id": "a"}, {"_id": "b"}], 2)
    assert db.docs.calls == [
        (
            "find",
            {
                "collection": "logs",
                "filter_dict": {"lvl": "e"},
                "limit": 2,
                "offset": 0,
            },
        )
    ]


def test_document_find_by_id_found_and_missing(run):
    found = run({"type": "doc", "action": "find_by_id", "collection": "c", "doc_id": "known"})
    missing = run({"type": "doc", "action": "find_by_id", "collection": "c", "doc_id": "nope"})
    assert (found.success, found.data, found.row_count) == (True, {"_id": "known"}, 1)
    assert (missing.success, missing.data, missing.row_count) == (True, None, 0)


def test_document_insert_keeps_a_given_id(run, db):
    res = run(
        {
            "type": "doc",
            "action": "insert",
            "collection": "c",
            "data": {"a": 1},
            "doc_id": "x",
        }
    )
    assert res.data == {"_id": "x", "a": 1}
    assert db.docs.calls == [("insert", "c", {"a": 1}, "x")]


def test_document_update_passes_merge_and_reports_a_missing_document(run, db):
    ok = run(
        {
            "type": "doc",
            "action": "update",
            "collection": "c",
            "doc_id": "known",
            "data": {"a": 2},
            "merge": False,
        }
    )
    gone = run(
        {
            "type": "doc",
            "action": "update",
            "collection": "c",
            "doc_id": "gone",
            "data": {"a": 2},
        }
    )
    assert ok.success and ok.data == {"_id": "known", "a": 2}
    assert not gone.success and gone.error == "Document not found"
    assert [call[-1] for call in db.docs.calls] == [False, True]


def test_document_delete_counts_only_a_real_delete(run):
    hit = run({"type": "doc", "action": "delete", "collection": "c", "doc_id": "known"})
    miss = run({"type": "doc", "action": "delete", "collection": "c", "doc_id": "other"})
    assert (hit.data, hit.row_count) == ({"deleted": True}, 1)
    assert (miss.data, miss.row_count) == ({"deleted": False}, 0)


def test_document_count_and_list_collections(run, db):
    cnt = run({"type": "doc", "action": "count", "collection": "c", "filter": {"a": 1}})
    cols = run({"type": "doc", "action": "list_collections"})
    assert (cnt.data, cnt.row_count) == ({"count": 7}, 7)
    assert (cols.data, cols.row_count) == (["logs", "notes"], 2)
    assert db.docs.calls == [("count", "c", {"a": 1})]


@pytest.mark.parametrize(
    ("query", "error"),
    [
        ({"action": "find_by_id"}, "find_by_id requires 'doc_id'"),
        ({"action": "insert"}, "Insert requires 'data'"),
        ({"action": "update", "data": {"a": 1}}, "Update requires 'doc_id' and 'data'"),
        (
            {"action": "update", "doc_id": "known"},
            "Update requires 'doc_id' and 'data'",
        ),
        ({"action": "delete"}, "Delete requires 'doc_id'"),
    ],
)
def test_document_required_fields(run, db, query, error):
    res = run({"type": "document", "collection": "c", **query})
    assert not res.success and res.error == error
    assert db.docs.calls == []


# --- key-value -------------------------------------------------------------------


def test_kv_round_trip(run, db):
    s = run({"type": "kv", "action": "set", "key": "app:1", "value": {"n": 1}, "ttl": 60})
    assert s.data == {"key": "app:1", "value": {"n": 1}, "ttl": 60}
    run({"type": "kv", "action": "set", "key": "other", "value": 0})

    got = run({"type": "kv", "action": "get", "key": "app:1"})
    assert (got.data, got.row_count) == ({"n": 1}, 1)
    listed = run({"type": "kv", "action": "list", "prefix": "app:"})
    assert (listed.data, listed.row_count) == (["app:1"], 1)
    assert run({"type": "kv", "action": "exists", "key": "app:1"}).data == {"exists": True}
    assert run({"type": "kv", "action": "count"}).data == {"count": 2}

    deleted = run({"type": "kv", "action": "delete", "key": "app:1"})
    assert (deleted.data, deleted.row_count) == ({"deleted": True}, 1)
    again = run({"type": "kv", "action": "delete", "key": "app:1"})
    assert (again.data, again.row_count) == ({"deleted": False}, 0)
    missing = run({"type": "kv", "action": "get", "key": "app:1"})
    assert (missing.success, missing.data, missing.row_count) == (True, None, 0)


def test_kv_stores_a_falsy_value(run):
    run({"type": "kv", "action": "set", "key": "zero", "value": 0})
    got = run({"type": "kv", "action": "get", "key": "zero"})
    assert (got.data, got.row_count) == (0, 1)


@pytest.mark.parametrize(
    ("action", "error"),
    [
        ("get", "Get requires 'key'"),
        ("set", "Set requires 'key'"),
        ("delete", "Delete requires 'key'"),
        ("exists", "Exists requires 'key'"),
    ],
)
def test_kv_key_is_required(run, db, action, error):
    res = run({"type": "kv", "action": action})
    assert not res.success and res.error == error
    assert db.kv.calls == []


# --- dispatch and errors -----------------------------------------------------------


@pytest.mark.parametrize("qtype", list(QueryType))
def test_query_without_its_payload_is_refused(db, qtype):
    res = QueryPlanner(db).execute(UnifiedQuery(type=qtype))
    assert not res.success
    assert res.query_type == qtype
    assert res.error == "Invalid query: missing type-specific query data"


def test_store_exception_becomes_an_error_result(run, db):
    def boom(**kwargs):
        raise RuntimeError("disk on fire")

    db.sql.select = boom
    res = run({"type": "sql", "action": "select", "table": "t"})
    assert not res.success
    assert res.query_type == QueryType.SQL
    assert res.error == "disk on fire"
