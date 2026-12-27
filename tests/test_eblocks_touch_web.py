"""
eBlocks web app: a piece can be dragged onto the board by touch.

The inline script in web-apps/eblocks/index.html is run in Node with a
minimal DOM and canvas stub, as tests/test_eblocks_web.py does, but the
canvas keeps the listeners the page adds so events can be sent through them.
Each case drags the first tray piece to a board cell, once with mouse events
and once with touch events, from the same seed, and checks that the piece was
placed and that both runs end in the same game state. A third run has its touch
cancelled over the same cell and then repeats the drag, and two more have a
second finger come and go during the drag. Skipped when Node.js is
not installed.
"""

import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "eblocks" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function game(seed) {
  let s = seed >>> 0;
  const math = Object.create(Math);
  math.random = () => {  // mulberry32
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const noop = () => {};
  const ctx2d = new Proxy({}, { get: () => noop, set: () => true });
  const listeners = {};
  const canvas = {
    width: 300, height: 400, getContext: () => ctx2d,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    addEventListener: (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); },
    dispatchEvent: noop,
  };
  const els = { c: canvas };
  const el = id => (els[id] = els[id] || { textContent: '', style: {} });
  const ctx = vm.createContext({
    document: { getElementById: el, addEventListener: noop },
    navigator: {}, console, Math: math, JSON, MouseEvent: function () {},
  });
  vm.runInContext(script, ctx);
  let prevented = 0;
  const fire = (type, ev) =>
    (listeners[type] || []).forEach(fn => fn(Object.assign({ preventDefault: () => prevented++ }, ev)));
  const state = () => JSON.parse(vm.runInContext(
    'JSON.stringify({grid, score, pieces: pieces.map(p => p && p.cells), dragging})', ctx));
  return { ctx, fire, state, prevented: () => prevented };
}

function trayPoint(g) {
  return vm.runInContext(`(() => {
    for (let y = 0; y < 400; y++)
      for (let x = 0; x < 300; x++)
        if (getTrayPiece(x, y) === 0) return { x, y };
    return null;
  })()`, g.ctx);
}

const out = JSON.parse(casesJson).map(({ seed, to }) => {
  const mouse = game(seed);
  const from = trayPoint(mouse);
  const before = mouse.state();
  mouse.fire('mousedown', { clientX: from.x, clientY: from.y });
  mouse.fire('mousemove', { clientX: to.x, clientY: to.y });
  mouse.fire('mouseup', { clientX: to.x, clientY: to.y });

  const touch = game(seed);
  const pt = (p, identifier = 0) => ({ identifier, clientX: p.x, clientY: p.y });
  touch.fire('touchstart', { touches: [pt(from)], changedTouches: [pt(from)] });
  touch.fire('touchmove', { touches: [pt(to)], changedTouches: [pt(to)] });
  touch.fire('touchend', { touches: [], changedTouches: [pt(to)] });

  const cancel = game(seed);
  cancel.fire('touchstart', { touches: [pt(from)], changedTouches: [pt(from)] });
  cancel.fire('touchmove', { touches: [pt(to)], changedTouches: [pt(to)] });
  cancel.fire('touchcancel', { touches: [], changedTouches: [pt(to)] });
  const cancelled = cancel.state();
  cancel.fire('touchstart', { touches: [pt(from)], changedTouches: [pt(from)] });
  cancel.fire('touchmove', { touches: [pt(to)], changedTouches: [pt(to)] });
  cancel.fire('touchend', { touches: [], changedTouches: [pt(to)] });

  // Finger 0 drags the piece; finger 1 touches the board, moves and lifts (or
  // is cancelled) first. Then finger 0 drops the piece.
  const other = { x: 163, y: 197 };  // row 5, column 4
  const twoFingers = lift => {
    const g = game(seed);
    g.fire('touchstart', { touches: [pt(from)], changedTouches: [pt(from)] });
    g.fire('touchmove', { touches: [pt(to)], changedTouches: [pt(to)] });
    g.fire('touchstart', { touches: [pt(to), pt(from, 1)], changedTouches: [pt(from, 1)] });
    g.fire('touchmove', { touches: [pt(to), pt(other, 1)], changedTouches: [pt(other, 1)] });
    g.fire(lift, { touches: [pt(to)], changedTouches: [pt(other, 1)] });
    const during = g.state();
    const at = JSON.parse(vm.runInContext('JSON.stringify([dragX, dragY])', g.ctx));
    g.fire('touchend', { touches: [], changedTouches: [pt(to)] });
    return { during, at, after: g.state() };
  };

  return {
    twoFingers: ['touchend', 'touchcancel'].map(twoFingers),
    cancelled, afterCancel: cancel.state(),
    before, mouse: mouse.state(), touch: touch.state(), prevented: touch.prevented(),
  };
});
process.stdout.write(JSON.stringify(out));
"""

# Board cells are 34 px from (10, 10): (27, 27) is the middle of the top-left
# cell, (95, 112) of row 3, column 2. Every shape fits on an empty board from
# either cell.
CASES = [
    {"seed": seed, "to": to}
    for seed in (1, 2, 3, 4, 5)
    for to in ({"x": 27, "y": 27}, {"x": 95, "y": 112})
]


@functools.lru_cache(maxsize=None)  # one Node run serves every case
def run_cases():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(CASES)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def filled(grid):
    return sum(1 for row in grid for cell in row if cell)


each_case = pytest.mark.parametrize(
    "index", range(len(CASES)), ids=[f"seed{c['seed']}-{c['to']['x']},{c['to']['y']}" for c in CASES]
)


@each_case
def test_touch_drag_places_a_piece_like_the_mouse(index):
    r = run_cases()[index]
    placed = len(r["before"]["pieces"][0])
    # the mouse drag is the reference: it places the first tray piece
    assert filled(r["mouse"]["grid"]) == placed
    assert r["mouse"]["pieces"][0] is None
    # the same drag by touch ends in the same state
    assert r["touch"] == r["mouse"]
    assert r["prevented"] == 3, "each touch event keeps the page from scrolling"


@each_case
def test_cancelled_touch_returns_the_piece_to_the_tray(index):
    r = run_cases()[index]
    # nothing is placed, although the touch was over a cell where the piece fits
    assert r["cancelled"] == r["before"]
    # and the piece can be dragged again
    assert r["afterCancel"] == r["mouse"]


@each_case
def test_second_finger_does_not_take_over_the_drag(index):
    r = run_cases()[index]
    to = CASES[index]["to"]
    for run in r["twoFingers"]:
        # the second finger has gone: nothing is placed, the drag is still on,
        # and the piece is still under the first finger
        assert run["during"] == {**r["before"], "dragging": True}
        assert run["at"] == [to["x"], to["y"]]
        # the first finger still drops the piece
        assert run["after"] == r["mouse"]
