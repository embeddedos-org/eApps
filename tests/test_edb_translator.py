"""Tests for eDB ebot's rule-based translator and its models.

``NLQueryTranslator`` turns phrases such as "show all users" or
"add name=alice into users" into eDB query dicts, and ``TranslationResult``
and ``NLQuery`` are the pydantic models it and the API use. These tests cover
empty input, unknown providers, every rule (metadata listings, select, count,
insert, delete), the fallback error, the key=value parser including quoted
values, and the model defaults and validation.

Two behaviours are left to open PRs and nothing here depends on them: the
order of the "find ... where" and "get key" rules (PR #314) and keeping the
case of values (PR #318). Every value below is lower case.

The ``edb`` package cannot be imported as a whole (``edb.core`` is missing,
see issue #176), so the modules are loaded straight from the source tree.
They need pydantic; without it the tests are skipped.
"""

import os
import sys

import pytest

pydantic = pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.ebot.models import NLQuery, TranslationResult
from edb.ebot.translator import NLQueryTranslator

LIST_TABLES = {
    "type": "sql",
    "action": "raw",
    "raw_sql": "SELECT name FROM sqlite_master WHERE type='table'",
}


@pytest.fixture
def t():
    return NLQueryTranslator()


def q(t, text):
    result = t.translate(text)
    assert result.error is None, result.error
    return result.translated_query


# --- input handling ---------------------------------------------------------------


@pytest.mark.parametrize("text", ["", "   ", "\n\t "])
def test_empty_or_blank_query_is_an_error(t, text):
    result = t.translate(text)
    assert result.error == "Empty query"
    assert result.translated_query is None
    assert result.original_text == ""


def test_unknown_provider_is_an_error():
    result = NLQueryTranslator(provider="openai", api_key="k").translate(
        "show all users"
    )
    assert result.translated_query is None
    assert result.error == "Provider 'openai' not available. Use 'rule_based'."


def test_surrounding_whitespace_is_trimmed_from_original_text(t):
    assert t.translate("  show all users \n").original_text == "show all users"


def test_unrecognised_query_is_an_error_with_hints(t):
    result = t.translate("what is the meaning of life")
    assert result.translated_query is None
    assert result.confidence == 0.0
    assert "Could not understand the query" in result.error
    assert "'list tables'" in result.error


# --- metadata listings --------------------------------------------------------------


@pytest.mark.parametrize(
    "text", ["list tables", "show tables", "Please LIST TABLES now"]
)
def test_list_tables(t, text):
    result = t.translate(text)
    assert result.translated_query == LIST_TABLES
    assert result.confidence == 0.9


def test_list_collections(t):
    assert q(t, "list collections") == {
        "type": "document",
        "action": "list_collections",
        "collection": "",
    }


def test_list_keys(t):
    assert q(t, "List Keys") == {"type": "kv", "action": "list"}


# --- select -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "show all users",
        "show users",
        "list all users",
        "display users",
        "show all from users",
        "list from users",
    ],
)
def test_select_phrases(t, text):
    result = t.translate(text)
    assert result.translated_query == {
        "type": "sql",
        "action": "select",
        "table": "users",
    }
    assert result.confidence == 0.7
    assert result.explanation == "SELECT all from 'users'"


def test_select_keeps_underscores_and_digits_in_table_name(t):
    assert q(t, "show all order_items_2024")["table"] == "order_items_2024"


# --- count --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text", ["count orders", "how many orders", "How many orders are there?"]
)
def test_count_phrases(t, text):
    result = t.translate(text)
    assert result.translated_query == {
        "type": "document",
        "action": "count",
        "collection": "orders",
    }
    assert result.confidence == 0.6


# --- insert -------------------------------------------------------------------------


@pytest.mark.parametrize("verb", ["insert", "add", "create"])
@pytest.mark.parametrize("prep", ["into", "to", "in"])
def test_insert_verbs_and_prepositions(t, verb, prep):
    result = t.translate(f"{verb} name=alice {prep} users")
    assert result.translated_query == {
        "type": "sql",
        "action": "insert",
        "table": "users",
        "data": {"name": "alice"},
    }
    assert result.confidence == 0.5


@pytest.mark.parametrize(
    "data_text",
    [
        "name=alice, age=30",
        "name=alice,age=30",
        "name = alice , age = 30",
        "name=alice age=30",
    ],
)
def test_insert_several_pairs(t, data_text):
    assert q(t, f"add {data_text} into users")["data"] == {"name": "alice", "age": "30"}


@pytest.mark.parametrize(
    "data_text, expected",
    [
        ("name='alice'", {"name": "alice"}),
        ('name="alice"', {"name": "alice"}),
        ("name='alice smith'", {"name": "alice smith"}),
        (
            'name="alice smith", city="new york"',
            {"name": "alice smith", "city": "new york"},
        ),
        ("note='a, b'", {"note": "a, b"}),
        ("name='alice smith', age=30", {"name": "alice smith", "age": "30"}),
        ("name=''", {"name": ""}),
    ],
    ids=["single", "double", "space", "two-spaced", "comma", "mixed", "empty"],
)
def test_insert_quoted_values_are_kept_whole(t, data_text, expected):
    assert q(t, f"add {data_text} into users")["data"] == expected


def test_insert_without_pairs_is_not_an_insert(t):
    result = t.translate("add something into users")
    assert result.translated_query is None
    assert result.error is not None


def test_last_duplicate_key_wins(t):
    assert q(t, "add a=1, a=2 into t")["data"] == {"a": "2"}


# --- delete -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "delete from users where id=5",
        "delete users where id = 5",
        "remove from users where id='5'",
        'remove users where id="5"',
    ],
)
def test_delete_phrases(t, text):
    result = t.translate(text)
    assert result.translated_query == {
        "type": "sql",
        "action": "delete",
        "table": "users",
        "where": {"id": "5"},
    }
    assert result.confidence == 0.6


def test_delete_without_where_is_not_a_delete(t):
    assert t.translate("delete users").error is not None


# --- models -------------------------------------------------------------------------


def test_translation_result_defaults():
    r = TranslationResult(original_text="x")
    assert r.translated_query is None
    assert r.confidence == 0.0
    assert r.explanation == ""
    assert r.error is None


def test_translation_result_requires_text_and_a_dict_query():
    with pytest.raises(pydantic.ValidationError):
        TranslationResult()
    with pytest.raises(pydantic.ValidationError):
        TranslationResult(original_text="x", translated_query=["not", "a", "dict"])


def test_nl_query_round_trip():
    nq = NLQuery(text="count orders", context={"tables": ["orders"]})
    assert NLQuery.model_validate_json(nq.model_dump_json()) == nq
    assert NLQuery(text="x").context is None
    with pytest.raises(pydantic.ValidationError):
        NLQuery()


def test_unclosed_quote_is_not_inserted_cut_short(t):
    result = t.translate("add name='alice smith into users")
    assert result.translated_query is None
    assert result.error is not None
