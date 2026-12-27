"""
eBlocks web app: a placement that fills a row and a column clears both, and
the game ends, and starts again, when no tray piece fits.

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
  const ctx = vm.createContext({ document, navigator: {}, console, Math, JSON, MouseEvent: function () {} });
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


# Game over. The grid is set to a checkerboard: no row or column is full and
# no two free cells touch, so only a 1x1 piece fits. The first tray piece is
# dragged from the tray to the free cell (0, 1) through the page's own mouse
# listeners, and the alerts shown and the state afterwards are read back.
# Math.random is fixed (0.9 * SHAPES.length floors to 7, the 1x2 piece), so
# the tray dealt by a restart is known.
GAME_OVER_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cases = JSON.parse(casesJson);

function run({ tray, score }) {
  const noop = () => {};
  const ctx2d = new Proxy({}, { get: () => noop, set: () => true });
  const listeners = {};
  const add = (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); };
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', width: 300, height: 400,
    getContext: () => ctx2d, addEventListener: add, dispatchEvent: noop,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
  });
  const alerts = [];
  const fixedMath = Object.create(Math);
  fixedMath.random = () => 0.9;
  const ctx = vm.createContext({
    document: { getElementById: el, addEventListener: noop },
    window: { addEventListener: add }, navigator: {}, console, Math: fixedMath, JSON,
    MouseEvent: function () {}, alert: msg => alerts.push(String(msg)),
  });
  vm.runInContext(script, ctx);
  ctx.__tray = tray;
  ctx.__score = score;
  vm.runInContext(
    'grid.forEach((row, r) => row.forEach((_, c) => { row[c] = (r + c) % 2 ? 0 : "#0891b2"; }));' +
    'pieces = __tray.map(cells => ({ cells, color: "#6366f1" }));' +
    'score = __score;', ctx);
  const fire = (type, x, y) => (listeners[type] || []).forEach(fn => fn({ clientX: x, clientY: y }));
  fire('mousedown', 25, 300);  // the first tray piece's top-left cell
  fire('mousemove', 61, 27);   // grid cell (0, 1)
  fire('mouseup', 61, 27);
  const grid = JSON.parse(vm.runInContext('JSON.stringify(grid)', ctx));
  return {
    alerts,
    filled: grid.flat().filter(Boolean).length,
    score: vm.runInContext('score', ctx),
    shown: String(els.score.textContent),
    tray: JSON.parse(vm.runInContext('JSON.stringify(pieces.map(p => p && p.cells))', ctx)),
  };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

ONE = [[0, 0]]
WIDE = [[0, 0], [0, 1]]
TALL = [[0, 0], [1, 0]]
SQUARE = [[0, 0], [0, 1], [1, 0], [1, 1]]

# Each case: the tray, the score before the move, then the alerts expected,
# the grid cells filled afterwards, the score and the tray.
GAME_OVER_CASES = {
    # the issue's case: after the 1x1 goes in, neither piece left fits; the
    # final score is shown and a new game starts
    "no piece left fits": (
        [ONE, WIDE, SQUARE], 120,
        ["Game Over! Score: 120"], 0, 0, [WIDE, WIDE, WIDE],
    ),
    "tall and wide left": (
        [ONE, TALL, WIDE], 30,
        ["Game Over! Score: 30"], 0, 0, [WIDE, WIDE, WIDE],
    ),
    # another 1x1 still fits: the game goes on
    "a piece still fits": (
        [ONE, ONE, WIDE], 120,
        [], 33, 120, [None, ONE, WIDE],
    ),
    # the dragged piece does not fit where it is dropped: nothing was placed,
    # so the drop does not end the game
    "the drop places nothing": (
        [WIDE, TALL, SQUARE], 50,
        [], 32, 50, [WIDE, TALL, SQUARE],
    ),
}


def run_game_over_cases():
    payload = [
        {"tray": tray, "score": score}
        for tray, score, _, _, _, _ in GAME_OVER_CASES.values()
    ]
    proc = subprocess.run(
        [NODE, "-e", GAME_OVER_HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(GAME_OVER_CASES, json.loads(proc.stdout)))


@pytest.fixture(scope="module")
def game_over_results():
    return run_game_over_cases()


@pytest.mark.parametrize("name", list(GAME_OVER_CASES))
def test_game_ends_when_no_piece_fits(game_over_results, name):
    _, _, alerts, filled, score, tray = GAME_OVER_CASES[name]
    got = game_over_results[name]
    assert got["alerts"] == alerts
    assert got["filled"] == filled
    assert got["score"] == score
    if alerts:  # the restart puts the new game's score in the header
        assert got["shown"] == "0"
    assert got["tray"] == tray
