"""
shared/js/auth.js: the login token is kept where there is no localStorage.

An extension's background service worker (every manifest in
browser-extensions/ declares one) and Node have no localStorage. setToken()
did nothing there, so login() resolved but isAuthenticated() was false and
getAuthHeaders() sent no Authorization header. The module is imported in Node
(no --localstorage-file, so no localStorage) with fetch stubbed, and once more
with an in-memory localStorage to check that the browser path is unchanged.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

AUTH = Path(__file__).parent.parent / "shared" / "js" / "auth.js"
NODE = shutil.which("node")

HARNESS = r"""
const [authPath, withStorage] = process.argv.slice(1);  // node -e: argv[0] is node
const { pathToFileURL } = require('url');
let store = null;
if (withStorage === '1') {
  const m = new Map();
  store = m;
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
    getItem: k => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => m.set(k, String(v)),
    removeItem: k => m.delete(k),
  } });
} else {
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: undefined });
}
globalThis.fetch = async () => ({ ok: true, json: async () => ({ token: 'tok123' }) });
import(pathToFileURL(authPath).href).then(async ({ EosAuth }) => {
  const a = new EosAuth();
  const out = { before: a.isAuthenticated() };
  out.login = await a.login('user@example.org', 'pw');
  out.afterLogin = a.isAuthenticated();
  out.headers = a.getAuthHeaders();
  out.stored = store ? store.get('eos_auth_token') ?? null : null;
  out.other = new EosAuth({ tokenKey: 'other' }).isAuthenticated();
  await a.logout();
  out.afterLogout = a.isAuthenticated();
  out.headersAfterLogout = a.getAuthHeaders();
  process.stdout.write(JSON.stringify(out));
});
"""


def run(with_storage):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(AUTH), "1" if with_storage else "0"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_login_without_local_storage_keeps_token():
    out = run(with_storage=False)
    assert out["before"] is False
    assert out["login"] == {"token": "tok123"}
    assert out["afterLogin"] is True
    assert out["headers"] == {"Authorization": "Bearer tok123"}
    assert out["other"] is False
    assert out["afterLogout"] is False
    assert out["headersAfterLogout"] == {}


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_login_with_local_storage_unchanged():
    out = run(with_storage=True)
    assert out["afterLogin"] is True
    assert out["headers"] == {"Authorization": "Bearer tok123"}
    assert out["stored"] == "tok123"
    assert out["afterLogout"] is False
    assert out["headersAfterLogout"] == {}
