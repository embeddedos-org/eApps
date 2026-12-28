"""Tests for eDB ebot's LLM translator (``edb.ebot.llm_translator``).

``LLMTranslator.translate`` sends the user's text to an OpenAI-compatible
chat API and parses the JSON it gets back. The only thing replaced here is
that boundary: a fake ``openai`` module is put in ``sys.modules`` for each
test, so no network is used and the ``openai`` package does not need to be
installed. Everything inside ``translate`` runs for real.

Covered: the request that is sent (model, messages, context, base URL, key),
plain and fenced JSON replies, empty and invalid replies, the package being
absent, and API errors.

The ``edb`` package cannot be imported as a whole (``edb.core`` is missing,
see issue #176), so the module is loaded straight from the source tree. It
needs pydantic; without it the tests are skipped.
"""

import json
import os
import sys
import types
from typing import ClassVar

import pytest

pytest.importorskip("pydantic")

EDB_SRC = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir, "desktop-apps", "edb", "src")
)
if EDB_SRC not in sys.path:
    sys.path.insert(0, EDB_SRC)

from edb.ebot.llm_translator import SYSTEM_PROMPT, LLMTranslator

QUERY = {"type": "sql", "action": "select", "table": "users"}


class FakeOpenAI:
    """Stands in for ``openai.OpenAI``; records what it was given."""

    instances: ClassVar[list["FakeOpenAI"]] = []
    reply: ClassVar[object] = json.dumps(QUERY)

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.calls = []
        FakeOpenAI.instances.append(self)
        self.chat = types.SimpleNamespace(
            completions=types.SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(FakeOpenAI.reply, Exception):
            raise FakeOpenAI.reply
        message = types.SimpleNamespace(content=FakeOpenAI.reply)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])


@pytest.fixture
def fake_openai(monkeypatch):
    FakeOpenAI.instances = []
    FakeOpenAI.reply = json.dumps(QUERY)
    module = types.ModuleType("openai")
    module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", module)
    return FakeOpenAI


# --- the request ------------------------------------------------------------------


def test_request_carries_model_prompt_and_text(fake_openai):
    LLMTranslator(api_key="sk-test", model="my-model").translate("show all users")
    (client,) = fake_openai.instances
    assert client.kwargs == {"api_key": "sk-test"}
    (call,) = client.calls
    assert call["model"] == "my-model"
    assert call["messages"] == [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "show all users"},
    ]
    assert call["temperature"] == 0.1
    assert call["max_tokens"] == 500


def test_default_model(fake_openai):
    LLMTranslator(api_key="k").translate("x")
    assert fake_openai.instances[0].calls[0]["model"] == "gpt-3.5-turbo"


def test_base_url_is_passed_only_when_set(fake_openai):
    LLMTranslator(api_key="k", base_url="http://localhost:8080/v1").translate("x")
    LLMTranslator(api_key="k", base_url="").translate("x")
    assert fake_openai.instances[0].kwargs == {
        "api_key": "k",
        "base_url": "http://localhost:8080/v1",
    }
    assert fake_openai.instances[1].kwargs == {"api_key": "k"}


def test_context_is_appended_as_json(fake_openai):
    context = {"tables": ["users", "orders"], "note": "naïve ✓"}
    LLMTranslator(api_key="k").translate("count orders", context=context)
    user = fake_openai.instances[0].calls[0]["messages"][1]["content"]
    assert user == f"count orders\n\nContext: {json.dumps(context)}"


def test_empty_context_is_not_appended(fake_openai):
    LLMTranslator(api_key="k").translate("count orders", context={})
    assert fake_openai.instances[0].calls[0]["messages"][1]["content"] == "count orders"


# --- the reply ------------------------------------------------------------------------


def test_plain_json_reply_becomes_the_query(fake_openai):
    result = LLMTranslator(api_key="k", model="m1").translate("show all users")
    assert result.error is None
    assert result.translated_query == QUERY
    assert result.original_text == "show all users"
    assert result.confidence == 0.8
    assert result.explanation == "LLM-generated query (m1)"


@pytest.mark.parametrize(
    "reply",
    [
        f"```json\n{json.dumps(QUERY)}\n```",
        f"```\n{json.dumps(QUERY)}\n```",
        f"  \n```json\n{json.dumps(QUERY, indent=2)}\n```  \n",
        f"\n\n{json.dumps(QUERY)}\n\n",
    ],
    ids=["json-fence", "bare-fence", "indented-padded", "whitespace"],
)
def test_fenced_or_padded_reply_is_parsed(fake_openai, reply):
    fake_openai.reply = reply
    assert LLMTranslator(api_key="k").translate("x").translated_query == QUERY


def test_unicode_values_survive(fake_openai):
    query = {"type": "kv", "action": "get", "key": "café-日本"}
    fake_openai.reply = json.dumps(query, ensure_ascii=False)
    assert LLMTranslator(api_key="k").translate("x").translated_query == query


@pytest.mark.parametrize(
    "reply",
    ["", None, "not json", "{'single': 'quotes'}", '{"type": "sql",'],
    ids=["empty", "none", "prose", "python-dict", "truncated"],
)
def test_invalid_reply_is_an_error_not_an_exception(fake_openai, reply):
    fake_openai.reply = reply
    result = LLMTranslator(api_key="k").translate("show users")
    assert result.translated_query is None
    assert result.error.startswith("LLM returned invalid JSON:")
    assert result.original_text == "show users"


def test_api_failure_is_an_error_not_an_exception(fake_openai):
    fake_openai.reply = RuntimeError("rate limited")
    result = LLMTranslator(api_key="k").translate("show users")
    assert result.translated_query is None
    assert result.error == "LLM error: rate limited"


def test_missing_openai_package_is_reported(monkeypatch):
    # None in sys.modules makes ``import openai`` raise ImportError.
    monkeypatch.setitem(sys.modules, "openai", None)
    result = LLMTranslator(api_key="k").translate("show users")
    assert result.translated_query is None
    assert result.error == (
        "OpenAI package not installed. Install with: pip install edb[ebot]"
    )
