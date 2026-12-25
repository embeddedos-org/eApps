"""
Snake web app: eating the last free cell ends the game instead of hanging.

The inline script in web-apps/snake/index.html is run in Node with a minimal
DOM and canvas stub. The snake is laid out along a zigzag path that covers
the 16x16 board, the food is put on the cell(s) left free next to the head,
and the game's tick() is called directly in place of the 130 ms interval.

placeFood() picks random cells until it finds one the snake does not cover.
When the snake covers the whole board there is no such cell, so it would
spin forever. Math.random is stubbed to throw after a large number of calls,
so a hang shows up as a failure instead of a stuck test.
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
const [htmlPath, freeCells] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

let calls = 0, s = 12345;
const random = () => {  // mulberry32, with a call limit
  if (++calls > 1000000) throw new Error('placeFood() did not return');
  s = (s + 0x6D2B79F5) >>> 0;
  let t = s;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const noop = () => {};
const ctx2d = { fillRect: noop, beginPath: noop, arc: noop, fill: noop, roundRect: noop };
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', innerHTML: '', style: {}, width: 320, height: 320,
  getContext: () => ctx2d,
});
const intervals = [];
const math = Object.create(Math);
math.random = random;
const ctx = vm.createContext({
  document: { getElementById: el, addEventListener: noop },
  navigator: {}, console, Math: math,
  setInterval: () => { intervals.push(true); return intervals.length; },
  clearInterval: id => { if (intervals[id - 1]) intervals[id - 1] = false; },
});
vm.runInContext(script, ctx);
vm.runInContext('startGame()', ctx);

// Zigzag over the board: row 0 left to right, row 1 right to left, ...
const path = [];
for (let y = 0; y < 16; y++)
  for (let i = 0; i < 16; i++) path.push({ x: y % 2 ? 15 - i : i, y });
const free = Number(freeCells);
const body = path.slice(0, 256 - free).reverse();  // head first
const food = path[256 - free];
const dir = { x: food.x - body[0].x, y: food.y - body[0].y };
ctx.setup = { body, food, dir };
vm.runInContext(
  'snake=setup.body;food=setup.food;dir=setup.dir;turns=[];', ctx);

const out = { error: null };
try {
  vm.runInContext('tick()', ctx);
} catch (e) {
  out.error = String(e && e.message || e);
}
out.running = vm.runInContext('running', ctx);
out.length = vm.runInContext('snake.length', ctx);
out.score = vm.runInContext('score', ctx);
out.food = JSON.parse(vm.runInContext('JSON.stringify(food)', ctx));
out.foodOnSnake = vm.runInContext(
  'snake.some(c=>c.x===food.x&&c.y===food.y)', ctx);
out.liveTimers = intervals.filter(Boolean).length;
out.overlayShown = el('overlay').style.display === 'flex';
out.overlay = el('overlay').innerHTML;
out.lastFree = path[255];
process.stdout.write(JSON.stringify(out));
"""


def run_page(free_cells):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), str(free_cells)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def test_eating_the_last_free_cell_ends_the_game():
    out = run_page(1)
    assert out["error"] is None, f"tick() did not finish: {out['error']}"
    assert out["length"] == 256 and out["score"] == 1, out
    assert out["running"] is False, "the game kept running on a full board"
    assert out["liveTimers"] == 0, "the move timer was left running"
    assert out["overlayShown"], "no end-of-game overlay was shown"
    assert "Win" in out["overlay"], out["overlay"]


def test_food_still_goes_on_the_one_free_cell_left():
    out = run_page(2)
    assert out["error"] is None, f"tick() did not finish: {out['error']}"
    assert out["length"] == 255 and out["score"] == 1, out
    assert out["running"] is True
    assert out["liveTimers"] == 1
    assert out["food"] == out["lastFree"]
    assert not out["foodOnSnake"]
