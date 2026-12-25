"""
Tetris web app: the arrow keys move the piece without scrolling the page.

The inline script in web-apps/tetris/index.html is run in Node with a
minimal DOM and canvas stub. Key events are sent through the page's keydown
listener with a preventDefault() that records the call. The page already
cancels Space (hard drop) so that it does not scroll; an arrow key that is
not cancelled scrolls the page too whenever it is taller than the window.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "tetris" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const ctx2d = new Proxy({}, { get: () => () => {}, set: () => true });
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', width: 200, height: 400, getContext: () => ctx2d,
});
const keydown = [];
// 0.2 * 7 floors to 1: every piece is the 2x2 "O" piece.
const fixedMath = Object.create(Math);
fixedMath.random = () => 0.2;
const ctx = vm.createContext({
  document: {
    getElementById: el,
    addEventListener: (type, fn) => { if (type === 'keydown') keydown.push(fn); },
  },
  navigator: {}, console, Math: fixedMath,
  setInterval: () => 1, clearInterval: () => {}, alert: () => {},
});
vm.runInContext(script, ctx);

const press = key => {
  let cancelled = false;
  keydown.forEach(fn => fn({ key, preventDefault: () => { cancelled = true; } }));
  return cancelled;
};
const pos = () => JSON.parse(vm.runInContext('JSON.stringify({x:cur.x,y:cur.y})', ctx));
const out = { cancelled: {}, moves: {} };
for (const key of ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp', 'a']) {
  const before = pos();
  out.cancelled[key] = press(key);
  const after = pos();
  out.moves[key] = [after.x - before.x, after.y - before.y];
}
process.stdout.write(JSON.stringify(out));
"""

ARROWS = ["ArrowLeft", "ArrowRight", "ArrowDown", "ArrowUp"]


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
def test_arrow_keys_do_not_scroll_the_page(key):
    out = run_page()
    assert out["cancelled"][key], f"{key} was not cancelled and scrolls the page"


def test_arrow_keys_still_move_the_piece():
    out = run_page()
    assert out["moves"]["ArrowLeft"] == [-1, 0]
    assert out["moves"]["ArrowRight"] == [1, 0]
    assert out["moves"]["ArrowDown"] == [0, 1]
    assert out["moves"]["ArrowUp"] == [0, 0]  # rotating the O piece


def test_other_keys_are_left_alone():
    out = run_page()
    assert not out["cancelled"]["a"]
    assert out["moves"]["a"] == [0, 0]
