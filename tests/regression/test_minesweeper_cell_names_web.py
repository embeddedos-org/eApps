"""
Minesweeper web app: every cell has a name that a screen reader can say.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "minesweeper" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];

const els = {};
const make = () => ({
  textContent: '', style: {}, children: [], classList: { add() {}, remove() {} },
  appendChild(c) { this.children.push(c); },
});
const board = make();
Object.defineProperty(board, 'innerHTML', { set() { board.children = []; } });
const ctx = vm.createContext({
  document: {
    getElementById: id => (id === 'board' ? board : (els[id] = els[id] || make())),
    querySelectorAll: () => [], createElement: make,
  },
  navigator: {}, console, alert() {}, setInterval: () => 1, clearInterval() {},
});
vm.runInContext(script, ctx);
const names = () => board.children.map(c => c.ariaLabel || null);
const out = { start: names() };
// One mine at row 1, column 1 of a 3 x 4 board.
vm.runInContext(`ROWS=3;COLS=4;MINES=1;firstClick=false;
  board=[[-1,1,0,0],[1,1,0,0],[0,0,0,0]];
  revealed=board.map(r=>r.map(()=>false));flagged=board.map(r=>r.map(()=>false));render()`, ctx);
board.children[0].oncontextmenu({ preventDefault() {} });
out.flagged = names();
board.children[0].oncontextmenu({ preventDefault() {} });
board.children[1].onclick();
board.children[11].onclick();
out.opened = names();
vm.runInContext('revealAll()', ctx);
out.end = names();
process.stdout.write(JSON.stringify(out));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_every_covered_cell_has_its_own_name():
    start = run()["start"]
    assert len(start) == 81
    assert start[0] == "Row 1, column 1, covered"
    assert start[40] == "Row 5, column 5, covered"
    assert len(set(start)) == 81


def test_the_name_says_what_the_cell_shows():
    out = run()
    assert out["flagged"][0] == "Row 1, column 1, flagged"
    assert out["opened"][0] == "Row 1, column 1, covered"  # a mine is not given away
    assert out["opened"][1] == "Row 1, column 2, 1 nearby"
    assert out["opened"][11] == "Row 3, column 4, empty"
    assert out["end"][0] == "Row 1, column 1, mine"
