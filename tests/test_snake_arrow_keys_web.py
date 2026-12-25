"""
Snake web app: the arrow keys steer the snake without scrolling the page.

The inline script in web-apps/snake/index.html is run in Node with a minimal
DOM and canvas stub. Key events are sent through the page's keydown
listener with a preventDefault() that records the call. An arrow key that
is not cancelled also scrolls the page in a browser whenever the page is
taller than the window, so during a game every arrow key must be cancelled.
Before the game starts (the start screen) the keys are left alone.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "snake" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const noop = () => {};
const ctx2d = { fillRect: noop, beginPath: noop, arc: noop, fill: noop, roundRect: noop };
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', innerHTML: '', style: {}, width: 320, height: 320,
  getContext: () => ctx2d,
});
const keydown = [];
const document = {
  getElementById: el,
  addEventListener: (type, fn) => { if (type === 'keydown') keydown.push(fn); },
};
const ctx = vm.createContext({
  document, navigator: {}, console, Math,
  setInterval: () => 1, clearInterval: noop,
});
vm.runInContext(script, ctx);

const press = key => {
  let cancelled = false;
  keydown.forEach(fn => fn({ key, preventDefault: () => { cancelled = true; } }));
  return cancelled;
};
const KEYS = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'a', ' '];
const out = { before: {}, during: {} };
KEYS.forEach(k => { out.before[k] = press(k); });
vm.runInContext('startGame()', ctx);
KEYS.forEach(k => { out.during[k] = press(k); });
out.turns = JSON.parse(vm.runInContext('JSON.stringify(turns)', ctx));
process.stdout.write(JSON.stringify(out));
"""

ARROWS = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"]


def run_page():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("key", ARROWS)
def test_arrow_keys_do_not_scroll_during_a_game(key):
    out = run_page()
    assert out["during"][key], f"{key} was not cancelled and scrolls the page"


def test_arrow_keys_still_steer():
    out = run_page()
    # Moving right: Up is taken, Down is not a turn after Up, Left is.
    assert out["turns"] == [{"x": 0, "y": -1}, {"x": -1, "y": 0}]


def test_other_keys_and_the_start_screen_are_left_alone():
    out = run_page()
    assert not out["during"]["a"] and not out["during"][" "]
    assert not any(out["before"].values()), out["before"]
