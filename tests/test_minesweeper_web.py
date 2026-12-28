"""
Minesweeper web app: a won game ends once, and the mine counter shows the
mines left unflagged.

The inline script in web-apps/minesweeper/index.html is run in Node with a
minimal DOM stub. Cells are clicked through the buttons render() creates, the
same way a player clicks them, and the alerts the page raises are recorded.
Math.random is replaced by a seeded generator so each mine layout can be
replayed, and every check runs over many seeds.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "minesweeper" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const { seeds, rows, cols, mines, afterWin } = JSON.parse(scenarioJson);

function play(seed) {
  let s = seed >>> 0;
  const random = () => {  // mulberry32
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', style: {}, innerHTML: '', children: [],
    appendChild(c) { this.children.push(c); },
  });
  const boardEl = el('board');
  Object.defineProperty(boardEl, 'innerHTML', {
    get() { return ''; },
    set(v) { if (v === '') boardEl.children = []; },
  });
  const alerts = [];
  const document = {
    getElementById: el,
    querySelectorAll: () => [],
    createElement: () => ({ className: '', textContent: '', classList: { add() {} } }),
  };
  const math = Object.create(Math);
  math.random = random;
  const ctx = vm.createContext({
    document, navigator: {}, console, Math: math,
    alert: m => alerts.push(String(m)),
    setInterval: () => 1, clearInterval: () => {},
  });
  vm.runInContext(script, ctx);
  if (rows !== 9 || cols !== 9 || mines !== 10) {
    vm.runInContext(`newGame(${rows},${cols},${mines},null)`, ctx);
  }
  const cell = (r, c) => boardEl.children[r * cols + c];
  const state = () => JSON.parse(vm.runInContext(
    'JSON.stringify({board, revealed})', ctx));

  // First click in the middle: the page keeps the 3x3 around it free of mines.
  cell(Math.floor(rows / 2), Math.floor(cols / 2)).onclick();

  // Then numbered cells before empty ones, so the game is won by a click
  // that opens an empty area whenever one is still closed.
  for (;;) {
    const { board, revealed } = state();
    const todo = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      if (!revealed[r][c] && board[r][c] !== -1) todo.push([board[r][c] === 0 ? 1 : 0, r, c]);
    }
    if (todo.length === 0) break;
    todo.sort((a, b) => a[0] - b[0]);
    cell(todo[0][1], todo[0][2]).onclick();
  }
  const winAlerts = alerts.length;

  if (afterWin) {
    // Right-click one mine the player never opened, then click another.
    const { board } = state();
    const minesLeft = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      if (board[r][c] === -1) minesLeft.push([r, c]);
    }
    const [a, b] = minesLeft;
    cell(a[0], a[1]).oncontextmenu({ preventDefault() {} });
    cell(b[0], b[1]).onclick();
  }
  const { revealed } = state();
  const flagged = JSON.parse(vm.runInContext('JSON.stringify(flagged)', ctx));
  return {
    seed, alerts, winAlerts,
    openMines: state().board.flat().filter((v, i) => v === -1 && revealed.flat()[i]).length,
    flags: flagged.flat().filter(Boolean).length,
  };
}

process.stdout.write(JSON.stringify(seeds.map(play)));
"""

SEEDS = list(range(1, 101))


def run_games(rows=9, cols=9, mines=10, after_win=False):
    scenario = {
        "seeds": SEEDS,
        "rows": rows,
        "cols": cols,
        "mines": mines,
        "afterWin": after_win,
    }
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(scenario)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("rows,cols,mines", [(9, 9, 10), (16, 16, 40), (9, 9, 1)])
def test_win_is_announced_once(rows, cols, mines):
    bad = [
        g
        for g in run_games(rows, cols, mines)
        if g["alerts"] != [g["alerts"][0]]
        or not g["alerts"][0].startswith("🎉 You Win!")
    ]
    if bad:
        g = bad[0]
        pytest.fail(
            f"{len(bad)} of {len(SEEDS)} games did not show exactly one win alert; "
            f"e.g. seed {g['seed']} showed {len(g['alerts'])} alerts: "
            f"{sorted(set(g['alerts']))}"
        )


def test_board_is_closed_after_a_win():
    bad = [
        g
        for g in run_games(after_win=True)
        if g["alerts"][g["winAlerts"] :] or g["openMines"] or g["flags"]
    ]
    if bad:
        g = bad[0]
        pytest.fail(
            f"{len(bad)} of {len(SEEDS)} won games still took clicks; "
            f"e.g. seed {g['seed']}: alerts after the win {g['alerts'][g['winAlerts'] :]}, "
            f"mines opened {g['openMines']}, flags placed {g['flags']}"
        )


FLAG_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const { rows, cols, mines, steps } = JSON.parse(scenarioJson);

const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', style: {}, innerHTML: '', children: [],
  appendChild(c) { this.children.push(c); },
});
const boardEl = el('board');
Object.defineProperty(boardEl, 'innerHTML', {
  get() { return ''; },
  set(v) { if (v === '') boardEl.children = []; },
});
const ctx = vm.createContext({
  document: {
    getElementById: el,
    querySelectorAll: () => [],
    createElement: () => ({ className: '', textContent: '', classList: { add() {} } }),
  },
  navigator: {}, console, Math,
  alert() {}, setInterval: () => 1, clearInterval: () => {},
});
vm.runInContext(script, ctx);
vm.runInContext(`newGame(${rows},${cols},${mines},null)`, ctx);
const shown = [];
for (const step of steps) {
  if (step === 'new') vm.runInContext(`newGame(${rows},${cols},${mines},null)`, ctx);
  else boardEl.children[step[0] * cols + step[1]].oncontextmenu({ preventDefault() {} });
  shown.push(String(el('mineCount').textContent));
}
process.stdout.write(JSON.stringify(shown));
"""


def run_flags(steps, rows=9, cols=9, mines=10):
    scenario = {"rows": rows, "cols": cols, "mines": mines, "steps": steps}
    proc = subprocess.run(
        [NODE, "-e", FLAG_HARNESS, str(HTML), json.dumps(scenario)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_mine_counter_follows_flags():
    # Flag three cells, unflag one, then start a new game.
    shown = run_flags([[0, 0], [0, 1], [8, 8], [0, 1], "new"])
    assert shown == ["9", "8", "7", "8", "10"], shown


def test_mine_counter_on_a_larger_board():
    shown = run_flags([[15, 15]], rows=16, cols=16, mines=40)
    assert shown == ["39"], shown
