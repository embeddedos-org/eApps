"""
shared/js/utils.js: debounce() and throttle() call the wrapped function with
the `this` they were called with.

Both returned an arrow function and called fn(...args), so `this` was lost: a
debounced or throttled object method, or a `function` event handler that reads
`this`, threw or read undefined. The module is imported in Node and the
debounce timer is run with a short real wait. Skipped when Node.js is not
installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

UTILS = Path(__file__).parent.parent / "shared" / "js" / "utils.js"
NODE = shutil.which("node")

HARNESS = r"""
const [utilsPath] = process.argv.slice(1);  // node -e: argv[0] is node
const { pathToFileURL } = require('url');
import(pathToFileURL(utilsPath).href).then(async ({ debounce, throttle }) => {
  const out = {};
  const run = (name, f) => { try { f(); } catch (e) { out[name + 'Error'] = e.message; } };

  const counter = { n: 0, args: [], inc(...a) { this.n++; this.args.push(a); } };
  counter.throttled = throttle(counter.inc, 1000);
  run('throttle', () => { counter.throttled(1, 2); counter.throttled(3); });
  out.throttleN = counter.n;
  out.throttleArgs = counter.args;

  const box = { n: 0, args: [], inc(...a) { this.n++; this.args.push(a); } };
  box.debounced = debounce(box.inc, 10);
  box.debounced('a');
  box.debounced('b');
  let asyncError = null;
  process.once('uncaughtException', e => { asyncError = e.message; });
  await new Promise(r => setTimeout(r, 100));
  out.debounceError = asyncError;
  out.debounceN = box.n;
  out.debounceArgs = box.args;

  process.stdout.write(JSON.stringify(out));
});
"""


@pytest.fixture(scope="module")
def result():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(UTILS)], capture_output=True, text=True, timeout=60
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_throttle_keeps_this(result):
    assert "throttleError" not in result
    assert result["throttleN"] == 1  # second call inside the window is dropped
    assert result["throttleArgs"] == [[1, 2]]


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_debounce_keeps_this(result):
    assert result["debounceError"] is None
    assert result["debounceN"] == 1  # only the last call runs
    assert result["debounceArgs"] == [["b"]]
