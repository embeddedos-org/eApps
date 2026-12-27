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
out.timerIdsAtStart = liveIds();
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
  out.levelAfterClear = String(el('level').textContent);
  out.timersAfterClear = liveMs();
  out.timerIdsAfterClear = liveIds();

  // The drop timer at other levels. Each runs the script in a page of its own:
  // set the line count, fill the bottom row and drop a piece, so that the
  // page's own place() clears the row.
  out.timersByLevel = [9, 19, 89, 99, 109].map(linesBefore => {
    const timers = [];
    const node = { width: 200, height: 400, getContext: () => ctx2d, addEventListener() {} };
    const page = vm.createContext({
      document: { getElementById: () => node, addEventListener() {} },
      navigator: {}, console, Math: fixedMath, alert() {},
      setInterval(fn, ms) { timers.push({ ms }); return timers.length; },
      clearInterval(id) { if (timers[id - 1]) timers[id - 1].cleared = true; },
    });
    vm.runInContext(script, page);
    vm.runInContext(
      `lines=${linesBefore};level=Math.floor(lines/10)+1;board[ROWS-1].fill('#fff');hardDrop();`, page);
    return {
      lines: vm.runInContext('lines', page), level: vm.runInContext('level', page),
      ms: timers.filter(t => !t.cleared).map(t => t.ms),
    };
  });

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


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_clearing_lines_without_a_level_up_keeps_the_drop_speed():
    out = _run_page()
    assert out["error"] is None, f"script stopped on load: {out['error']}"
    # Precondition: lines were cleared and the level did not change.
    assert out["linesBeforeGameOver"] == "2", \
        f"expected 2 cleared lines, got {out['linesBeforeGameOver']}"
    assert out["levelAfterClear"] == "1", \
        f"expected level 1 after 2 lines, got {out['levelAfterClear']}"
    # The drop speed depends on the level only: still level 1, so still the
    # 500 ms the game started with.
    assert out["timersAfterClear"] == [500], \
        f"level 1 drop timer changed to {out['timersAfterClear']} after a line clear"
    # The same timer, not a new one: a restart would delay the next drop.
    assert len(out["timerIdsAtStart"]) == 1
    assert out["timerIdsAfterClear"] == out["timerIdsAtStart"], \
        "the drop timer was restarted although the speed did not change"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_drop_speed_at_higher_levels():
    out = _run_page()
    assert out["error"] is None, f"script stopped on load: {out['error']}"
    # 40 ms faster per level, down to 100 ms from level 11 on
    assert out["timersByLevel"] == [
        {"lines": 10, "level": 2, "ms": [460]},
        {"lines": 20, "level": 3, "ms": [420]},
        {"lines": 90, "level": 10, "ms": [140]},
        {"lines": 100, "level": 11, "ms": [100]},
        {"lines": 110, "level": 12, "ms": [100]},
    ]
