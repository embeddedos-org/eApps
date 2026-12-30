"""
shared/js/api.js EosApiClient: URLs, methods, bodies, headers and errors.

api.js and the auth.js it imports are copied into a temporary directory next
to a package.json that marks them as ES modules and imported in Node. The
global fetch is replaced by a stub that records each request and answers with
a scripted response, and localStorage by an in-memory store, so the tests
check what the client sends and how it reads the answer without a network.
(204 and empty bodies are covered by the open PR #274 and left out here.)
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SHARED_JS = Path(__file__).parent.parent / "shared" / "js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")

# argv: module dir, scenario JSON. The scenario is
#   { token: string|null, client: {config}|null (null = default export),
#     responses: [ {status, statusText, body (JSON) | raw (text) | reject (msg)} ],
#     calls: [ [method, endpoint, body?, extraHeaders?] ] }
# and the output lists, per call, the recorded request and the outcome.
HARNESS = r"""
const [dir, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const { pathToFileURL } = require('url');
const path = require('path');
const sc = JSON.parse(scenarioJson);

const store = new Map();
if (sc.token !== null) store.set('eos_auth_token', sc.token);
Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
}});

const requests = [];
let next = 0;
globalThis.fetch = async (url, init) => {
  requests.push({ url, method: init.method, headers: init.headers, body: init.body ?? null,
                  initKeys: Object.keys(init).sort() });
  const r = sc.responses[Math.min(next++, sc.responses.length - 1)];
  if (r.reject) throw new TypeError(r.reject);
  const text = 'raw' in r ? r.raw : JSON.stringify(r.body);
  return {
    ok: r.status >= 200 && r.status < 300,
    status: r.status,
    statusText: r.statusText || '',
    json: async () => JSON.parse(text),
    text: async () => text,
  };
};

import(pathToFileURL(path.join(dir, 'api.js')).href).then(async mod => {
  const client = sc.client === null ? mod.default : new mod.EosApiClient(sc.client);
  const out = [];
  for (const [method, endpoint, body, headers] of sc.calls) {
    const before = requests.length;
    let outcome;
    try {
      const value = method === 'request'
        ? await client.request(endpoint, body || {})
        : await client[method](endpoint, body);
      outcome = { value };
    } catch (e) {
      outcome = { error: { name: e.name, message: e.message, status: e.status,
                           hasBody: 'body' in e, body: e.body } };
    }
    out.push({ request: requests[before] || null, ...outcome });
  }
  process.stdout.write(JSON.stringify({ out, isDefaultInstance: mod.default instanceof mod.EosApiClient }));
});
"""


def run(tmp_path, calls, responses=None, token=None, client=None):
    for name in ("api.js", "auth.js"):
        shutil.copy(SHARED_JS / name, tmp_path / name)
    (tmp_path / "package.json").write_text('{"type": "module"}', encoding="utf-8")
    scenario = {
        "token": token,
        "client": client,
        "responses": responses or [{"status": 200, "body": {"ok": True}}],
        "calls": calls,
    }
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(tmp_path), json.dumps(scenario)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


DEFAULT_BASE = "https://embeddedos-org.github.io/api"


def test_default_export_uses_the_default_base_url(tmp_path):
    res = run(tmp_path, [["get", "/apps"]])
    assert res["isDefaultInstance"] is True
    assert res["out"][0]["request"]["url"] == f"{DEFAULT_BASE}/apps"


def test_custom_base_url_is_prefixed_to_the_endpoint(tmp_path):
    res = run(tmp_path, [["get", "/v2/items?q=a%20b"]], client={"baseUrl": "http://localhost:8080"})
    assert res["out"][0]["request"]["url"] == "http://localhost:8080/v2/items?q=a%20b"


def test_empty_base_url_falls_back_to_the_default(tmp_path):
    res = run(tmp_path, [["get", "/x"]], client={"baseUrl": ""})
    assert res["out"][0]["request"]["url"] == f"{DEFAULT_BASE}/x"


@pytest.mark.parametrize(
    "method, verb",
    [
        ("get", "GET"),
        ("post", "POST"),
        ("put", "PUT"),
        ("delete", "DELETE"),
    ],
)
def test_each_helper_sends_its_http_method(tmp_path, method, verb):
    body = {"a": 1} if method in ("post", "put") else None
    res = run(tmp_path, [[method, "/r", body]], client={})
    assert res["out"][0]["request"]["method"] == verb


def test_get_and_delete_send_no_body(tmp_path):
    res = run(tmp_path, [["get", "/r"], ["delete", "/r/1"]], client={})
    assert [o["request"]["body"] for o in res["out"]] == [None, None]
    assert [o["request"]["initKeys"] for o in res["out"]] == [["headers", "method"]] * 2


def test_post_and_put_send_the_body_as_json(tmp_path):
    payload = {"name": "eNote ✓", "tags": ["a", "b"], "n": 0, "nested": {"x": None}}
    res = run(tmp_path, [["post", "/notes", payload], ["put", "/notes/1", payload]], client={})
    for o in res["out"]:
        assert json.loads(o["request"]["body"]) == payload
        assert o["request"]["headers"]["Content-Type"] == "application/json"


def test_json_response_body_is_returned(tmp_path):
    body = {"items": [1, 2, 3], "total": 3, "label": "日本語"}
    res = run(tmp_path, [["get", "/items"]], responses=[{"status": 200, "body": body}], client={})
    assert res["out"][0]["value"] == body


@pytest.mark.parametrize("body", [[], 0, "text", None, False])
def test_any_json_value_is_returned_as_is(tmp_path, body):
    res = run(tmp_path, [["get", "/v"]], responses=[{"status": 200, "body": body}], client={})
    assert res["out"][0]["value"] == body


def test_no_authorization_header_without_a_token(tmp_path):
    res = run(tmp_path, [["get", "/me"]], client={})
    assert res["out"][0]["request"]["headers"] == {"Content-Type": "application/json"}


def test_stored_token_is_sent_as_a_bearer_header(tmp_path):
    res = run(tmp_path, [["get", "/me"]], token="abc.def.ghi", client={})
    assert res["out"][0]["request"]["headers"] == {
        "Content-Type": "application/json",
        "Authorization": "Bearer abc.def.ghi",
    }


def test_caller_headers_are_added_and_override_the_defaults(tmp_path):
    calls = [
        [
            "request",
            "/upload",
            {
                "method": "POST",
                "headers": {"Content-Type": "text/plain", "X-Trace": "1", "Authorization": "Basic Zm9v"},
                "body": "raw text",
            },
        ]
    ]
    res = run(tmp_path, calls, token="tok", client={})
    req = res["out"][0]["request"]
    assert req["headers"] == {"Content-Type": "text/plain", "X-Trace": "1", "Authorization": "Basic Zm9v"}
    assert req["method"] == "POST"
    assert req["body"] == "raw text"


def test_request_without_options_defaults_to_fetchs_get(tmp_path):
    res = run(tmp_path, [["request", "/plain"]], client={})
    req = res["out"][0]["request"]
    assert req.get("method") is None  # fetch's own default is GET
    assert req["initKeys"] == ["headers"]


@pytest.mark.parametrize(
    "status, text",
    [
        (400, "Bad Request"),
        (401, "Unauthorized"),
        (404, "Not Found"),
        (500, "Internal Server Error"),
        (503, "Service Unavailable"),
    ],
)
def test_error_status_rejects_with_status_and_json_body(tmp_path, status, text):
    body = {"error": "nope", "code": status}
    res = run(
        tmp_path,
        [["get", "/fail"]],
        responses=[{"status": status, "statusText": text, "body": body}],
        client={},
    )
    err = res["out"][0]["error"]
    assert err["name"] == "Error"
    assert err["message"] == f"API {status}: {text}"
    assert err["status"] == status
    assert err["body"] == body


def test_error_with_a_body_that_is_not_json_has_no_body_property(tmp_path):
    res = run(
        tmp_path,
        [["post", "/fail", {"a": 1}]],
        responses=[{"status": 502, "statusText": "Bad Gateway", "raw": "<html>gateway</html>"}],
        client={},
    )
    err = res["out"][0]["error"]
    assert err["message"] == "API 502: Bad Gateway"
    assert err["status"] == 502
    assert err["hasBody"] is False


def test_redirect_and_informational_statuses_outside_2xx_reject(tmp_path):
    res = run(
        tmp_path,
        [["get", "/r"]],
        responses=[{"status": 304, "statusText": "Not Modified", "raw": ""}],
        client={},
    )
    assert res["out"][0]["error"]["status"] == 304


def test_network_failure_propagates_the_fetch_error(tmp_path):
    res = run(tmp_path, [["get", "/down"]], responses=[{"reject": "fetch failed"}], client={})
    err = res["out"][0]["error"]
    assert err["name"] == "TypeError"
    assert err["message"] == "fetch failed"
    assert err.get("status") is None


def test_success_with_a_body_that_is_not_json_rejects(tmp_path):
    res = run(tmp_path, [["get", "/html"]], responses=[{"status": 200, "raw": "<!doctype html>"}], client={})
    assert res["out"][0]["error"]["name"] == "SyntaxError"


def test_each_request_is_independent(tmp_path):
    responses = [
        {"status": 500, "statusText": "Internal Server Error", "body": {"e": 1}},
        {"status": 200, "body": {"second": True}},
    ]
    res = run(tmp_path, [["get", "/a"], ["get", "/b"]], responses=responses, client={})
    assert res["out"][0]["error"]["status"] == 500
    assert res["out"][1]["value"] == {"second": True}
    assert [o["request"]["url"] for o in res["out"]] == [f"{DEFAULT_BASE}/a", f"{DEFAULT_BASE}/b"]
