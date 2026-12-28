"""
shared/js/auth.js EosAuth: login, logout, token storage and auth headers.

auth.js is imported in Node as an ES module with fetch replaced by a stub that
records the request and answers with a scripted response, and localStorage by
an in-memory store whose contents are reported back. (The no-localStorage
path is the open PR #374 and is left out here.) Skipped when Node.js is not
installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

AUTH = Path(__file__).parent.parent / "shared" / "js" / "auth.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")

# argv: auth.js path, scenario JSON:
#   { config: {..}|null (null = default export), store: {key: value},
#     response: {status, body | raw | reject}, steps: [[op, ...args]] }
# op is one of login(email, password), logout, getToken, setToken(v),
# clearToken, isAuthenticated, getAuthHeaders. Each step reports its value or
# error, the localStorage contents after it and the fetch request it made.
HARNESS = r"""
const [authPath, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const { pathToFileURL } = require('url');
const sc = JSON.parse(scenarioJson);
const store = new Map(Object.entries(sc.store || {}));
Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
}});
const requests = [];
globalThis.fetch = async (url, init) => {
  requests.push({ url, ...init });
  const r = sc.response || { status: 200, body: {} };
  if (r.reject) throw new TypeError(r.reject);
  const text = 'raw' in r ? r.raw : JSON.stringify(r.body);
  return { ok: r.status >= 200 && r.status < 300, status: r.status,
           json: async () => JSON.parse(text), text: async () => text };
};
import(pathToFileURL(authPath).href).then(async mod => {
  const auth = sc.config === null ? mod.default : new mod.EosAuth(sc.config);
  const out = [];
  for (const [op, ...args] of sc.steps) {
    const before = requests.length;
    let res;
    try { res = { value: await auth[op](...args) }; }
    catch (e) { res = { error: `${e.name}: ${e.message}` }; }
    if (res.value === undefined) res.value = '<undefined>';
    out.push({ op, ...res, store: Object.fromEntries(store), request: requests[before] || null });
  }
  process.stdout.write(JSON.stringify({
    out, baseUrl: auth.baseUrl, tokenKey: auth.tokenKey,
    isDefaultInstance: mod.default instanceof mod.EosAuth,
  }));
});
"""

KEY = "eos_auth_token"
DEFAULT_BASE = "https://embeddedos-org.github.io/api"


def run(steps, config=None, store=None, response=None):
    scenario = {"config": config, "store": store or {}, "response": response, "steps": steps}
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(AUTH), json.dumps(scenario)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_defaults():
    res = run([], config=None)
    assert res["isDefaultInstance"] is True
    assert res["baseUrl"] == DEFAULT_BASE
    assert res["tokenKey"] == KEY


def test_empty_config_values_fall_back_to_the_defaults():
    res = run([], config={"baseUrl": "", "tokenKey": ""})
    assert (res["baseUrl"], res["tokenKey"]) == (DEFAULT_BASE, KEY)


def test_login_posts_the_credentials_as_json():
    res = run(
        [["login", "ana@example.org", 'pä$$ wörd "q"']],
        config={},
        response={"status": 200, "body": {"token": "t1"}},
    )
    req = res["out"][0]["request"]
    assert req["url"] == f"{DEFAULT_BASE}/auth/login"
    assert req["method"] == "POST"
    assert req["headers"] == {"Content-Type": "application/json"}
    assert json.loads(req["body"]) == {"email": "ana@example.org", "password": 'pä$$ wörd "q"'}


def test_login_uses_the_configured_base_url():
    res = run(
        [["login", "a", "b"]],
        config={"baseUrl": "http://127.0.0.1:9000/v1"},
        response={"status": 200, "body": {"token": "t"}},
    )
    assert res["out"][0]["request"]["url"] == "http://127.0.0.1:9000/v1/auth/login"


def test_successful_login_stores_the_token_and_returns_the_response():
    body = {"token": "abc.def", "user": {"id": 7, "name": "Ana"}}
    res = run(
        [["login", "a", "b"], ["isAuthenticated"], ["getAuthHeaders"]],
        config={},
        response={"status": 200, "body": body},
    )
    login, authed, headers = res["out"]
    assert login["value"] == body
    assert login["store"] == {KEY: "abc.def"}
    assert authed["value"] is True
    assert headers["value"] == {"Authorization": "Bearer abc.def"}


def test_login_with_a_custom_token_key_stores_under_that_key():
    res = run(
        [["login", "a", "b"]],
        config={"tokenKey": "my_app_token"},
        store={KEY: "other-app"},
        response={"status": 200, "body": {"token": "mine"}},
    )
    assert res["out"][0]["store"] == {KEY: "other-app", "my_app_token": "mine"}


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500])
def test_failed_login_rejects_and_keeps_the_stored_token(status):
    res = run(
        [["login", "a", "wrong"], ["getToken"]],
        config={},
        store={KEY: "previous"},
        response={"status": status, "body": {"error": "denied"}},
    )
    login, token = res["out"]
    assert login["error"] == f"Error: Login failed: {status}"
    assert login["store"] == {KEY: "previous"}
    assert token["value"] == "previous"


def test_login_network_failure_propagates():
    res = run([["login", "a", "b"], ["isAuthenticated"]], config={}, response={"reject": "fetch failed"})
    assert res["out"][0]["error"] == "TypeError: fetch failed"
    assert res["out"][1]["value"] is False


def test_login_success_with_a_body_that_is_not_json_rejects_and_stores_nothing():
    res = run([["login", "a", "b"]], config={}, response={"status": 200, "raw": "<html>"})
    assert res["out"][0]["error"].startswith("SyntaxError")
    assert res["out"][0]["store"] == {}


@pytest.mark.parametrize("body", [{}, {"token": None}, {"token": ""}, {"user": {"id": 1}}])
def test_login_response_without_a_token_does_not_authenticate(body):
    # Regression: login() stored data.token unchecked, so a 200 answer with no
    # token wrote the string "undefined" (or "null") to localStorage, after
    # which isAuthenticated() was true and every request sent
    # "Authorization: Bearer undefined".
    res = run(
        [["login", "a", "b"], ["isAuthenticated"], ["getAuthHeaders"]],
        config={},
        response={"status": 200, "body": body},
    )
    login, authed, headers = res["out"]
    assert login["error"] == "Error: Login failed: no token in response"
    assert login["store"] == {}
    assert authed["value"] is False
    assert headers["value"] == {}


def test_login_response_without_a_token_keeps_an_earlier_session():
    res = run(
        [["login", "a", "b"], ["getToken"]],
        config={},
        store={KEY: "earlier"},
        response={"status": 200, "body": {}},
    )
    assert res["out"][1]["value"] == "earlier"


def test_logout_clears_only_this_token():
    res = run(
        [["logout"], ["isAuthenticated"], ["getAuthHeaders"]],
        config={},
        store={KEY: "t", "unrelated": "keep"},
    )
    logout, authed, headers = res["out"]
    assert logout["value"] == "<undefined>"
    assert logout["store"] == {"unrelated": "keep"}
    assert logout["request"] is None
    assert authed["value"] is False
    assert headers["value"] == {}


def test_logout_without_a_session_is_harmless():
    res = run([["logout"], ["logout"]], config={})
    assert [s.get("error") for s in res["out"]] == [None, None]
    assert res["out"][1]["store"] == {}


def test_set_get_and_clear_token_round_trip():
    res = run([["getToken"], ["setToken", "x.y.z"], ["getToken"], ["clearToken"], ["getToken"]], config={})
    assert [s["value"] for s in res["out"]] == [None, "<undefined>", "x.y.z", "<undefined>", None]


def test_token_already_in_storage_is_picked_up():
    res = run([["isAuthenticated"], ["getAuthHeaders"]], config=None, store={KEY: "from-last-visit"})
    assert res["out"][0]["value"] is True
    assert res["out"][1]["value"] == {"Authorization": "Bearer from-last-visit"}


def test_empty_stored_token_is_not_a_session():
    res = run([["isAuthenticated"], ["getAuthHeaders"]], config={}, store={KEY: ""})
    assert res["out"][0]["value"] is False
    assert res["out"][1]["value"] == {}


def test_two_instances_with_different_keys_do_not_share_tokens():
    res = run(
        [["setToken", "a-token"], ["isAuthenticated"]], config={"tokenKey": "a"}, store={"b": "b-token"}
    )
    assert res["out"][0]["store"] == {"a": "a-token", "b": "b-token"}
    assert res["out"][1]["value"] is True
