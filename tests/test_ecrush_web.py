"""
eCrush web app: the board always has a swap that makes a match.

The inline script in web-apps/ecrush/index.html is run in Node with a
minimal DOM and canvas stub. Math.random is a seeded PRNG, so every run is
the same. The harness has its own check for a valid swap, written apart
from the page's code, and uses it to:

- deal fresh boards and count those with no valid swap, and
- play games of valid swaps through the page's click() and count the moves
  after which no valid swap is left.

Both counts must be zero, the line under the board must say so when a new
board is dealt during a game and only then, the score must never go down, and the board must
never hold an uncleared match between moves. Skipped when Node.js is not
installed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "ecrush" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, configJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const { boards, games, moves } = JSON.parse(configJson);

function page(seed) {
  let s = seed >>> 0;
  const math = Object.create(Math);
  math.random = () => {  // mulberry32
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const ctx2d = new Proxy({}, { get: () => () => {}, set: () => true });
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', width: 280, height: 280,
    getContext: () => ctx2d, addEventListener() {}, dispatchEvent() {},
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
  });
  const ctx = vm.createContext({
    document: { getElementById: el, addEventListener() {} },
    navigator: {}, console, Math: math, JSON, MouseEvent: function () {},
  });
  vm.runInContext(script, ctx);
  return ctx;
}

const N = 7;
function hasLine(b) {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const v = b[r][c];
    if (c + 2 < N && v === b[r][c + 1] && v === b[r][c + 2]) return true;
    if (r + 2 < N && v === b[r + 1][c] && v === b[r + 2][c]) return true;
  }
  return false;
}
function validSwaps(b) {
  const out = [];
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    for (const [r2, c2] of [[r, c + 1], [r + 1, c]]) {
      if (r2 >= N || c2 >= N) continue;
      const t = b.map(row => row.slice());
      [t[r][c], t[r2][c2]] = [t[r2][c2], t[r][c]];
      if (hasLine(t)) out.push([r, c, r2, c2]);
    }
  }
  return out;
}
const boardOf = ctx => JSON.parse(vm.runInContext('JSON.stringify(board)', ctx));

let deadBoards = 0;
for (let seed = 1; seed <= boards; seed++) {
  if (!validSwaps(boardOf(page(seed))).length) deadBoards++;
}

let stuck = 0, played = 0, scoreDropped = 0, leftMatches = 0;
let redeals = 0, silentRedeals = 0, staleMessages = 0;
for (let g = 1; g <= games; g++) {
  const ctx = page(100000 + g);
  let dealt = false;
  const newBoard = ctx.newBoard;
  ctx.newBoard = () => { dealt = true; newBoard(); };
  let pick = g;  // a fixed walk over the valid swaps, no randomness of its own
  for (let m = 0; m < moves; m++) {
    const swaps = validSwaps(boardOf(ctx));
    if (!swaps.length) { stuck++; break; }
    const [r, c, r2, c2] = swaps[pick % swaps.length];
    pick = pick * 31 + 7;
    const before = vm.runInContext('score', ctx);
    dealt = false;
    ctx.click(r, c);
    ctx.click(r2, c2);
    played++;
    const told = /new board/.test(ctx.document.getElementById('hint').textContent);
    if (dealt) redeals++;
    if (dealt && !told) silentRedeals++;
    if (!dealt && told) staleMessages++;
    if (vm.runInContext('score', ctx) < before) scoreDropped++;
    if (hasLine(boardOf(ctx))) leftMatches++;
    if (!validSwaps(boardOf(ctx)).length) { stuck++; break; }
  }
}

process.stdout.write(JSON.stringify({
  deadBoards, stuck, played, scoreDropped, leftMatches, redeals, silentRedeals, staleMessages,
}));
"""

BOARDS = 2000
GAMES = 100
MOVES = 100


@pytest.fixture(scope="module")
def results():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML),
         json.dumps({"boards": BOARDS, "games": GAMES, "moves": MOVES})],
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def test_new_boards_have_a_valid_swap(results):
    assert results["deadBoards"] == 0


def test_games_never_run_out_of_moves(results):
    assert results["stuck"] == 0
    assert results["played"] == GAMES * MOVES


def test_score_is_kept_and_no_match_is_left(results):
    assert results["scoreDropped"] == 0
    assert results["leftMatches"] == 0


def test_a_new_board_in_a_game_is_announced(results):
    assert results["redeals"] > 0, "no game needed a new board, so nothing was checked"
    assert results["silentRedeals"] == 0
    assert results["staleMessages"] == 0


def test_message_is_announced_to_screen_readers():
    """WCAG 2.1, 4.1.3: the new-board message is a status message."""
    tag = re.search(r'<p[^>]*id="hint"[^>]*>', HTML.read_text(encoding="utf-8")).group()
    assert 'role="status"' in tag and 'aria-live="polite"' in tag, tag
