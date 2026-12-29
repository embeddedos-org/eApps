"""POST /sql/tables/{table}/insert must return the new row's id.

It returned the number of affected rows as ``last_row_id``, which is always 1.
"""

import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def load():
    with edb_modules() as load:
        yield load


def insert(sql, result):
    state = types.SimpleNamespace(
        database=types.SimpleNamespace(
            sql=types.SimpleNamespace(insert=lambda table, data: result)
        ),
        audit=types.SimpleNamespace(log=lambda **entry: None),
    )
    request = sql.InsertRequest(data={"name": "Widget"})
    return sql.insert_into_table("products", request, state, {"sub": "u1"})


def test_last_row_id_is_the_new_rows_id(load):
    result = types.SimpleNamespace(affected_rows=1, last_row_id=42)
    answer = insert(load("edb.api.routes.sql"), result)
    assert answer == {"last_row_id": 42, "affected_rows": 1}


def test_a_store_that_returns_the_id_itself_still_works(load):
    assert insert(load("edb.api.routes.sql"), 42) == {"last_row_id": 42, "affected_rows": 1}
