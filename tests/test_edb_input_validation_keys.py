"""Regression tests: eDB's query validator must look at dict keys.

MongoDB-style operators such as ``$where``, ``$ne`` and ``$gt`` are dict
*keys* (``{"age": {"$gt": 0}}``). ``InputValidator.check_nosql_injection``
checks keys, but ``validate_query_input``, the entry point used by the SQL
route and by the ebot sanitizer, only walked the values, so an operator
key passed with no warning.

``edb.security.input_validation`` only uses the standard library; it is
loaded straight from the source tree because the ``edb`` package as a whole
cannot be imported (``edb.core`` is missing, see issue #176).
"""

import os
import sys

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

from edb.security.input_validation import InputValidator


def test_operator_key_in_filter_is_flagged():
    v = InputValidator()
    query = {"type": "document", "action": "find", "filter": {"$where": "sleep(5000)"}}
    assert v.check_nosql_injection(query) is True
    warnings = v.validate_query_input(query)
    assert warnings, "a $where key must produce a warning"
    assert any("NoSQL" in w for w in warnings)


def test_nested_operator_key_is_flagged():
    v = InputValidator()
    warnings = v.validate_query_input({"filter": {"password": {"$ne": None}}})
    assert any("NoSQL" in w for w in warnings)


def test_operator_key_inside_list_is_flagged():
    v = InputValidator()
    warnings = v.validate_query_input({"data": [{"$gt": 1}]})
    assert any("NoSQL" in w for w in warnings)


def test_plain_keys_still_clean():
    v = InputValidator()
    query = {
        "type": "document",
        "action": "find",
        "collection": "users",
        "filter": {"name": "alice", "age": 30},
    }
    assert v.validate_query_input(query) == []
