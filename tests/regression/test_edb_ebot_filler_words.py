"""ebot must understand "list all tables" and "show me all users".

The words between the verb and the name were taken for the name, so these
queried tables called "tables" and "me".
"""

import pytest
from edb_loader import edb_modules


@pytest.fixture
def query():
    with edb_modules() as load:
        translator = load("edb.ebot.translator").NLQueryTranslator()
        yield lambda text: translator.translate(text).translated_query


@pytest.mark.parametrize(
    "text",
    ["list tables", "show tables", "list all tables", "show me all the tables"],
)
def test_tables(query, text):
    assert query(text)["action"] == "raw"
    assert "sqlite_master" in query(text)["raw_sql"]


@pytest.mark.parametrize("text", ["list collections", "show all collections"])
def test_collections(query, text):
    assert query(text)["action"] == "list_collections"


@pytest.mark.parametrize("text", ["list keys", "list all keys"])
def test_keys(query, text):
    assert query(text) == {"type": "kv", "action": "list"}


@pytest.mark.parametrize(
    ("text", "table"),
    [
        ("show me all users", "users"),
        ("show the orders", "orders"),
        ("get me the orders", "orders"),
        ("show all users", "users"),
        ("list from products", "products"),
        ("show menus", "menus"),
        ("show themes", "themes"),
        ("show tablespaces", "tablespaces"),
    ],
)
def test_table_names(query, text, table):
    assert query(text) == {"type": "sql", "action": "select", "table": table}
