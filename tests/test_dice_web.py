"""
Dice Roller web app: the touch handler must reference the canvas element.

The inline script in web-apps/dice/index.html is run in Node with a
minimal DOM stub.  Before the fix, the script used an undefined variable
``C`` instead of ``document.getElementById('c')``, throwing a
ReferenceError and breaking touch interaction on mobile devices.

Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "dice" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const htmlPath = process.argv[1];
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const touchListeners = [];
const noop = () => {};
const ctx2d = {
  clearRect: noop, fillRect: noop, fillText: noop,
  beginPath: noop, arc: noop, fill: noop, roundRect: noop,
  set font(v) {}, set fillStyle(v) {}, set textAlign(v) {},
  set textBaseline(v) {},
};
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', value: '2', style: {},
  width: 280, height: 140,
  getContext: () => ctx2d,
  addEventListener: (evt, fn, opts) => {
    if (evt === 'touchstart') touchListeners.push({ id, fn });
  },
  dispatchEvent: noop,
  set innerHTML(v) {},
  get children() { return []; },
});
const document = {
  getElementById: el,
  addEventListener: noop,
  querySelectorAll: () => [],
};
const navigator = { serviceWorker: { register: () => Promise.resolve() } };

const sandbox = { document, navigator, window: {}, console, Math,
                  Date, Array, String, parseInt, parseFloat, setInterval: noop,
                  setTimeout: noop, clearInterval: noop, alert: noop };
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(script, sandbox);

const result = {
  touch_listeners: touchListeners.length,
  touch_target_ids: touchListeners.map(l => l.id),
  no_reference_error: true,
};
process.stdout.write(JSON.stringify(result));
"""


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
class TestDiceTouchHandler:
    @staticmethod
    def _run():
        r = subprocess.run(
            [NODE, "-e", HARNESS, str(HTML)],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout)

    def test_script_runs_without_reference_error(self):
        """The script must not throw a ReferenceError for undefined 'C'."""
        result = self._run()
        assert result["no_reference_error"] is True

    def test_touch_listener_registered_on_canvas(self):
        """A touchstart listener must be registered on the canvas element."""
        result = self._run()
        assert result["touch_listeners"] >= 1
        assert "c" in result["touch_target_ids"]
