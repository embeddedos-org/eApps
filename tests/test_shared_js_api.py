"""
shared/js/api.js EosApiClient: a success with no body (204 No Content, or an
empty 200) resolves to null instead of throwing.

The module and the auth.js it imports are copied into a temporary directory
next to a package.json that marks them as ES modules, and the global fetch is
replaced by a stub returning a fixed Response. Skipped when Node.js (with the
Fetch API's Response, Node 18+) is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SHARED_JS = Path(__file__).parent.parent / "shared" / "js"
NODE = shutil.which("node")

HARNESS = r"""
const [modPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
import(require('url').pathToFileURL(modPath).href).then(async ({ EosApiClient }) => {
  const out = [];
  for (const [method, status, body] of JSON.parse(casesJson)) {
    globalThis.fetch = async () => new Response(body, { status });
    const client = new EosApiClient({ baseUrl: 'http://api.invalid' });
    try {
      const value = method === 'post' || method === 'put'
        ? await client[method]('/apps/1', { a: 1 })
        : await client[method]('/apps/1');
      out.push({ ok: true, value });
    } catch (e) {
      out.push({ ok: false, error: `${e.name}: ${e.message}`, status: e.status ?? null, body: e.body ?? null });
    }
  }
  process.stdout.write(JSON.stringify(out));
});
"""

CASES = [
    # method, status, response body, expected outcome
    ("delete", 204, None, {"ok": True, "value": None}),
    ("put", 204, None, {"ok": True, "value": None}),
    ("post", 200, "", {"ok": True, "value": None}),
    ("get", 200, '{"id": 1}', {"ok": True, "value": {"id": 1}}),
    ("post", 201, '[1, 2]', {"ok": True, "value": [1, 2]}),
    ("get", 404, '{"error": "nope"}',
     {"ok": False, "error": "Error: API 404: ", "status": 404, "body": {"error": "nope"}}),
]


def run_cases(tmp_path, cases):
    for name in ("api.js", "auth.js"):
        shutil.copy(SHARED_JS / name, tmp_path / name)
    (tmp_path / "package.json").write_text('{"type": "module"}\n')
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(tmp_path / "api.js"),
         json.dumps([c[:3] for c in cases])],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_api_client_responses(tmp_path):
    got = run_cases(tmp_path, CASES)
    failures = [
        f"{method.upper()} -> {status} {body!r}: got {result!r}, expected {expected!r}"
        for (method, status, body, expected), result in zip(CASES, got)
        if result != expected
    ]
    assert not failures, "\n".join(failures)
