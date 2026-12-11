"""
eBlocks web app: a placement that fills a row and a column clears both.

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
