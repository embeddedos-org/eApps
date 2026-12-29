"""eDB must audit graph writes and password changes.

The document, key-value and SQL write routes add an audit entry; these did not.
"""

import types

import pytest
from edb_loader import edb_modules


@pytest.fixture
def env():
    with edb_modules() as load:
        entries = []
        graph = types.SimpleNamespace(
            add_node=lambda label, properties, node_id: {"id": "n1", "label": label},
            delete_node=lambda node_id: node_id == "n1",
            add_edge=lambda *args: {"id": "e1"},
        )
        users = types.SimpleNamespace(
            change_password=lambda user_id, current, new: current == "old-pass"
        )
        yield types.SimpleNamespace(
            graph=load("edb.api.routes.graph"),
            auth=load("edb.api.routes.auth"),
            state=types.SimpleNamespace(
                database=types.SimpleNamespace(graph=graph),
                user_manager=users,
                audit=types.SimpleNamespace(log=lambda **entry: entries.append(entry)),
            ),
            user={"sub": "u1", "username": "alice"},
            entries=entries,
        )


def test_adding_a_node(env):
    env.graph.add_node(env.graph.AddNodeRequest(label="Person"), env.state, env.user)
    (entry,) = env.entries
    assert (entry["event_type"], entry["action"]) == ("query", "graph_node_insert")
    assert entry["user_id"] == "u1"
    assert entry["details"] == {"node_id": "n1", "label": "Person"}


def test_adding_an_edge(env):
    request = env.graph.AddEdgeRequest(source_id="n1", target_id="n2", relationship="KNOWS")
    env.graph.add_edge(request, env.state, env.user)
    (entry,) = env.entries
    assert (entry["event_type"], entry["action"]) == ("query", "graph_edge_insert")
    assert entry["details"] == {"source_id": "n1", "target_id": "n2", "relationship": "KNOWS"}


def test_deleting_a_node(env):
    env.graph.delete_node("n1", env.state, env.user)
    (entry,) = env.entries
    assert (entry["event_type"], entry["action"]) == ("query", "graph_node_delete")
    assert entry["details"] == {"node_id": "n1"}


def test_deleting_a_missing_node_is_not_logged(env):
    with pytest.raises(env.graph.HTTPException):
        env.graph.delete_node("nope", env.state, env.user)
    assert env.entries == []


class PasswordBody(dict):
    """Readable as a dict and by attribute, so the body's type does not matter."""

    __getattr__ = dict.__getitem__


def test_changing_a_password(env):
    body = PasswordBody(current_password="old-pass", new_password="new-pass-1")
    env.auth.change_password(body, env.user, env.state)
    (entry,) = env.entries
    assert (entry["event_type"], entry["action"]) == ("auth", "password_changed")
    assert (entry["user_id"], entry["username"]) == ("u1", "alice")
    assert "new-pass-1" not in repr(entry)


def test_a_refused_password_change_is_not_logged(env):
    body = PasswordBody(current_password="wrong", new_password="new-pass-1")
    with pytest.raises(env.auth.HTTPException):
        env.auth.change_password(body, env.user, env.state)
    assert env.entries == []
