"""
eBlocks web app: a placement that fills a row and a column clears both, and
a drag released off the canvas ends there.

The inline script in web-apps/eblocks/index.html is run in Node with a
minimal DOM and canvas stub. Each case sets up the 8x8 grid, places one
piece with the page's own place(), and reads back the grid and the score.
Skipped when Node.js is not installed.
"""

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
const cases = JSON.parse(casesJson);

function run({ filled, piece, at }) {
  const noop = () => {};
  const ctx2d = {
    clearRect: noop, fillRect: noop, beginPath: noop, moveTo: noop,
    lineTo: noop, stroke: noop,
  };
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', style: {}, width: 300, height: 400,
    getContext: () => ctx2d, addEventListener: noop, dispatchEvent: noop,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
  });
  const document = { getElementById: el, addEventListener: noop };
  const window = { addEventListener: noop };
  const ctx = vm.createContext({ document, window, navigator: {}, console, Math, JSON, MouseEvent: function () {} });
  vm.runInContext(script, ctx);
  ctx.__filled = filled;
  ctx.__piece = { cells: piece, color: '#6366f1' };
  ctx.__at = at;
  vm.runInContext(
    '__filled.forEach(([r, c]) => { grid[r][c] = "#0891b2"; });' +
    'place(__piece, __at[0], __at[1]);', ctx);
  const grid = JSON.parse(vm.runInContext('JSON.stringify(grid)', ctx));
  const left = [];
  grid.forEach((row, r) => row.forEach((v, c) => { if (v) left.push([r, c]); }));
  return { left, score: vm.runInContext('score', ctx), shown: els.score.textContent };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""


def row(r, skip=()):
    return [[r, c] for c in range(8) if c not in skip]


def col(c, skip=()):
    return [[r, c] for r in range(8) if r not in skip]


# Each case: cells filled before the move, the piece's cells, where it is
# placed, the cells left filled afterwards, and the score.
CASES = {
    # one cell completes row 0 and column 7 at their shared corner
    "corner completes row and column": (
        row(0, skip={7}) + col(7, skip={0}),
        [[0, 0]],
        [0, 7],
        [],
        40,
    ),
    # one cell completes row 3 and column 4, which cross in the middle
    "cross completes row and column": (
        row(3, skip={4}) + col(4, skip={3}),
        [[0, 0]],
        [3, 4],
        [],
        40,
    ),
    # an L piece completes rows 6 and 7 and column 0
    "piece completes two rows and a column": (
        row(6, skip={0, 1}) + row(7, skip={0}) + col(0, skip={6, 7}),
        [[0, 0], [0, 1], [1, 0]],
        [6, 0],
        [],
        90,
    ),
    # a cell outside the cleared lines stays
    "other cells stay": (
        row(0, skip={7}) + col(7, skip={0}) + [[4, 2]],
        [[0, 0]],
        [0, 7],
        [[4, 2]],
        40,
    ),
    # a row on its own is cleared as before
    "row only": (row(5, skip={2}) + [[6, 2]], [[0, 0]], [5, 2], [[6, 2]], 10),
    # a column on its own is cleared as before
    "column only": (col(1, skip={4}) + [[4, 2]], [[0, 0]], [4, 1], [[4, 2]], 10),
}


def run_cases():
    payload = [
        {"filled": filled, "piece": piece, "at": at}
        for filled, piece, at, _, _ in CASES.values()
    ]
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(CASES, json.loads(proc.stdout)))


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.fixture(scope="module")
def results():
    return run_cases()


@pytest.mark.parametrize("name", list(CASES))
def test_completed_lines_are_cleared(results, name):
    _, _, _, left, score = CASES[name]
    got = results[name]
    assert sorted(got["left"]) == sorted(left)
    assert got["score"] == score
    assert got["shown"] == score


# A drag released off the canvas. The canvas and the window keep the
# listeners the page adds. A mouse event on the canvas goes to the canvas's
# listeners and then bubbles to the window's, as in a browser; a release off
# the canvas goes to the window's only. Coordinates are relative to the
# canvas, which sits at the page origin. Math.random is fixed so every tray
# piece is the 1x2 piece; the first one's left cell is drawn at (20, 294) to
# (38, 312).
DRAG_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cases = JSON.parse(casesJson);

function run(steps) {
  const noop = () => {};
  const ctx2d = new Proxy({}, { get: () => noop, set: () => true });
  const on = () => {
    const l = {};
    return { l, add(type, fn) { (l[type] = l[type] || []).push(fn); } };
  };
  const canvasL = on(), windowL = on();
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', width: 300, height: 400,
    getContext: () => ctx2d, addEventListener: canvasL.add, dispatchEvent: noop,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
  });
  const window = { addEventListener: windowL.add };
  // Deterministic tray: 0.9 * SHAPES.length (8) floors to 7, the 1x2 piece.
  const fixedMath = Object.create(Math);
  fixedMath.random = () => 0.9;
  const ctx = vm.createContext({
    document: { getElementById: el, addEventListener: noop },
    window, navigator: {}, console, Math: fixedMath, JSON, MouseEvent: function () {},
  });
  vm.runInContext(script, ctx);
  const fire = (where, type, x, y) => {
    const ev = { clientX: x, clientY: y, preventDefault: noop };
    if (where === 'canvas') (canvasL.l[type] || []).forEach(fn => fn(ev));
    (windowL.l[type] || []).forEach(fn => fn(ev));
  };
  const first = vm.runInContext('JSON.stringify(pieces[0])', ctx);
  steps.forEach(([where, type, x, y]) => fire(where, type, x, y));
  const grid = JSON.parse(vm.runInContext('JSON.stringify(grid)', ctx));
  return {
    dragging: vm.runInContext('dragging', ctx),
    at: JSON.parse(vm.runInContext('JSON.stringify([dragX, dragY])', ctx)),
    filled: grid.flat().filter(Boolean).length,
    firstKept: vm.runInContext('JSON.stringify(pieces[0])', ctx) === first,
  };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

PICK_UP = [["canvas", "mousedown", 25, 300], ["canvas", "mousemove", 150, 380]]
LEAVE = [["window", "mousemove", 150, 450]]
GRID_CLICK = [
    ["canvas", "mousedown", 90, 90],
    ["canvas", "mouseup", 90, 90],
]

# Each case: the events, then whether a drag is left on, the number of grid
# cells filled, and whether the first tray piece is still in the tray.
DRAG_CASES = {
    # the issue's reproduction, first half: the release off the canvas ends
    # the drag and the piece goes back to the tray
    "release below the canvas": (
        PICK_UP + LEAVE + [["window", "mouseup", 150, 450]],
        False, 0, True,
    ),
    "release left of the canvas": (
        PICK_UP + [["window", "mouseup", -40, 100]],
        False, 0, True,
    ),
    # second half: a plain click on the grid afterwards places nothing
    "click on the grid after an off-canvas release": (
        PICK_UP + LEAVE + [["window", "mouseup", 150, 450]] + GRID_CLICK,
        False, 0, True,
    ),
    # a release on the grid still places the piece
    "release on the grid": (
        PICK_UP + [["canvas", "mousemove", 90, 90], ["canvas", "mouseup", 90, 90]],
        False, 2, False,
    ),
    # the button is still down off the canvas: the drag goes on
    "pointer off the canvas, not released": (PICK_UP + LEAVE, True, 0, True),
}


def run_drag_cases():
    payload = [steps for steps, _, _, _ in DRAG_CASES.values()]
    proc = subprocess.run(
        [NODE, "-e", DRAG_HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(DRAG_CASES, json.loads(proc.stdout)))


@pytest.fixture(scope="module")
def drag_results():
    return run_drag_cases()


@pytest.mark.parametrize("name", list(DRAG_CASES))
def test_drag_ends_wherever_the_button_is_released(drag_results, name):
    _, dragging, filled, first_kept = DRAG_CASES[name]
    got = drag_results[name]
    assert got["dragging"] is dragging
    assert got["filled"] == filled
    assert got["firstKept"] is first_kept


def test_dragged_piece_follows_the_pointer_off_the_canvas(drag_results):
    assert drag_results["pointer off the canvas, not released"]["at"] == [150, 450]
