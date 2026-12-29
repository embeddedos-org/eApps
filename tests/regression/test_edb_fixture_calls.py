"""eDB's own tests must call ensure_admin_exists() with arguments it takes.

They passed a username and a password, which it does not accept, so every API
test stopped with a TypeError in its fixture. Those tests cannot run until
edb.core is back (issue #176), so this checks the calls themselves.
"""

import ast
import inspect

from edb_loader import EDB_ROOT, edb_modules


def calls(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "ensure_admin_exists":
                yield node


def test_calls_match_the_signature():
    with edb_modules() as load:
        method = load("edb.auth.users").UserManager.ensure_admin_exists
        signature = inspect.signature(method)
    checked = 0
    for path in sorted((EDB_ROOT / "tests").rglob("*.py")):
        for call in calls(path):
            where = f"{path.name}:{call.lineno}"
            try:
                signature.bind(None, *call.args, **{k.arg: k.value for k in call.keywords})
            except TypeError as error:
                raise AssertionError(f"{where}: {error}") from None
            checked += 1
    assert checked >= 3
