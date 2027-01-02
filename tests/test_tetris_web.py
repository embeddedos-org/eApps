"""
Tetris web app: loading the page starts the game.

The inline script in web-apps/tetris/index.html is run in Node with a
minimal DOM and canvas stub. start() runs when the script loads; it must
finish, set the score, lines and level shown in the header, and start the
timer that makes pieces fall. Skipped when Node.js is not installed.

The harness is deterministic: Math.random is stubbed so randPiece() always
returns PIECES[1], the 2x2 "O" piece, and the pieces are steered to fixed
columns. Five O pieces at columns 0, 2, 4, 6 and 8 fill the bottom two rows
exactly, which scores a real line clear. That matters: without a nonzero
score the "restart resets the score" assertion cannot fail.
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
function el(id) {
  if (!els[id]) {
    els[id] = { id, textContent: 'unset', width: 200, height: 400,
                getContext: () => ctx2d, addEventListener() {} };
  }
  return els[id];
}
const intervals = [];
const alerts = [];
// Deterministic piece sequence: 0.2 * PIECES.length (7) floors to 1, the
// 2x2 "O" piece. No unseeded randomness anywhere in this harness.
const fixedMath = Object.create(Math);
fixedMath.random = () => 0.2;
const sandbox = {
  document: { getElementById: el, addEventListener() {} },
  navigator: {},
  console,
  Math: fixedMath,
  setInterval(fn, ms) { intervals.push({ fn, ms }); return intervals.length; },
  clearInterval(id) { if (intervals[id - 1]) intervals[id - 1].cleared = true; },
  alert(msg) { alerts.push(msg); },
};
const out = { error: null };
try {
  vm.runInContext(script, vm.createContext(sandbox));
} catch (e) {
  out.error = String(e);
}
const liveIds = () => intervals
  .map((t, i) => (t.cleared ? 0 : i + 1)).filter(Boolean);
const liveMs = () => intervals.filter(t => !t.cleared).map(t => t.ms);

out.timers = liveMs();
out.score = String(el('score').textContent);
out.lines = String(el('lines').textContent);
out.level = String(el('level').textContent);

if (!out.error) {
  // A fresh piece must be steered once, when it spawns: re-steering a piece
  // that is already resting against the stack walks it sideways instead.
  let fresh = true;
  let landed = 0;
  const origPlace = sandbox.place;
  sandbox.place = function () { origPlace(); landed++; fresh = true; };

  const step = () => {
    const live = intervals.filter(t => !t.cleared);
    if (live.length === 0) return false;
    live[live.length - 1].fn();
    return true;
  };

  // Phase 1: fill the bottom two rows exactly and score a line clear.
  const columns = [0, 2, 4, 6, 8];
  let ticks = 0;
  while (landed < columns.length && ticks < 400) {
    if (fresh) {
      const target = columns[Math.min(landed, columns.length - 1)];
      while (sandbox.move(-1, 0)) {}
      for (let i = 0; i < target; i++) sandbox.move(1, 0);
      fresh = false;
    }
    if (!step()) break;
    ticks++;
  }
  out.scoreBeforeGameOver = String(el('score').textContent);
  out.linesBeforeGameOver = String(el('lines').textContent);

  // Phase 2: stop steering and let the stack top out.
  out.timerIdBeforeGameOver = liveIds().slice(-1)[0] || 0;
  while (alerts.length === 0 && ticks < 5000) {
    if (!step()) break;
    ticks++;
  }
  out.gameOver = alerts.length > 0;
  out.oldTimerCleared =
    out.timerIdBeforeGameOver > 0 &&
    intervals[out.timerIdBeforeGameOver - 1].cleared === true;
  out.liveTimerIdsAfterRestart = liveIds();
  out.timersAfterRestart = liveMs();
  out.scoreAfterRestart = String(el('score').textContent);
  out.linesAfterRestart = String(el('lines').textContent);
}
process.stdout.write(JSON.stringify(out));
"""


def _run_page():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML)],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_page_load_starts_the_game():
    out = _run_page()
    assert out["error"] is None, f"script stopped on load: {out['error']}"
    assert out["timers"] == [500], "no drop timer was started"
    assert (out["score"], out["lines"], out["level"]) == ("0", "0", "1")


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_game_over_restarts_with_a_timer():
    out = _run_page()
    assert out["error"] is None, f"script stopped on load: {out['error']}"
    assert out["gameOver"], "the board never filled"
    # The timer that was running when the game ended must be stopped, and a
    # different one started: asserting only "a 500 ms timer is live" passes
    # when the game-over path leaves the old timer running and never restarts.
    assert out["oldTimerCleared"], \
        "the timer running at game over was never cleared"
    assert out["liveTimerIdsAfterRestart"] != [], \
        "the game restarted after game over without a drop timer"
    assert min(out["liveTimerIdsAfterRestart"]) > out["timerIdBeforeGameOver"], \
        "no new drop timer was scheduled after game over"
    assert out["timersAfterRestart"] == [500], \
        "the restarted game did not get the full-speed drop timer"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_restart_clears_a_nonzero_score():
    out = _run_page()
    assert out["error"] is None, f"script stopped on load: {out['error']}"
    # Precondition: the game really scored before it ended. Five O pieces at
    # columns 0, 2, 4, 6, 8 clear two rows: score += cleared * 100 * level.
    assert out["scoreBeforeGameOver"] == "200", \
        f"expected a 2-row clear worth 200, got {out['scoreBeforeGameOver']}"
    assert out["linesBeforeGameOver"] == "2", \
        f"expected 2 cleared lines, got {out['linesBeforeGameOver']}"
    assert out["gameOver"], "the board never filled"
    assert out["scoreAfterRestart"] == "0", \
        "the restarted game kept the previous score"
    assert out["linesAfterRestart"] == "0", \
        "the restarted game kept the previous line count"


# Sends key events through the page's own keydown listener. A held key sends
# its first keydown with repeat false and every later one with repeat true.
# Every piece is the 2x2 "O", so on the 20-row board they land with their top
# row at 18, 16, 14 and so on.
KEY_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, eventsJson] = process.argv.slice(1);
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const ctx2d = new Proxy({}, { get: () => () => {}, set: () => true });
const element = { getContext: () => ctx2d };
let keydown;
const sandbox = {
  document: {
    getElementById: () => element,
    addEventListener(type, fn) { if (type === 'keydown') keydown = fn; },
  },
  navigator: {},
  Math: Object.assign(Object.create(Math), { random: () => 0.2 }),
  setInterval: () => 1,
  clearInterval() {},
  alert() {},
};
const context = vm.createContext(sandbox);
vm.runInContext(script, context);

const out = { landed: [], sideways: 0, cancelled: [] };
const origPlace = sandbox.place;
sandbox.place = function () {
  out.landed.push(vm.runInContext('cur.y', context));
  origPlace();
};
const origMove = sandbox.move;
sandbox.move = function (dx, dy) { if (dx) out.sideways++; return origMove(dx, dy); };
for (const event of JSON.parse(eventsJson)) {
  let cancelled = false;
  keydown({ ...event, preventDefault() { cancelled = true; } });
  out.cancelled.push(cancelled);
}
process.stdout.write(JSON.stringify(out));
"""


def _send_keys(events):
    proc = subprocess.run(
        [NODE, "-e", KEY_HARNESS, str(HTML), json.dumps(events)],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _held(key, repeats):
    return [{"key": key, "repeat": i > 0} for i in range(repeats + 1)]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_holding_space_drops_one_piece():
    out = _send_keys(_held(" ", 5))
    assert len(out["landed"]) == 1, f"one long press dropped {len(out['landed'])} pieces"
    assert out["landed"] == [18], "the piece did not drop to the bottom"
    assert all(out["cancelled"]), "holding Space scrolls the page"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_each_press_of_space_drops_a_piece():
    assert _send_keys(_held(" ", 0) * 3)["landed"] == [18, 16, 14]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_holding_an_arrow_key_keeps_moving_the_piece():
    assert _send_keys(_held("ArrowLeft", 2))["sideways"] == 3
