"""
Tetris web app: loading the page starts the game.

The inline script in web-apps/tetris/index.html is run in Node with a
minimal DOM and canvas stub. start() runs when the script loads; it must
finish, set the score, lines and level shown in the header, and start the
timer that makes pieces fall. Skipped when Node.js is not installed.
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
const sandbox = {
  document: { getElementById: el, addEventListener() {} },
  navigator: {},
  console,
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
out.timers = intervals.filter(t => !t.cleared).map(t => t.ms);
out.score = String(el('score').textContent);
out.lines = String(el('lines').textContent);
out.level = String(el('level').textContent);

// Play on: let the timer drop pieces until the board fills and the game
// restarts from game over. The restarted game must also get its timer.
let ticks = 0;
while (alerts.length === 0 && ticks < 5000) {
  const live = intervals.filter(t => !t.cleared);
  if (live.length === 0) break;
  live[live.length - 1].fn();
  ticks++;
}
out.gameOver = alerts.length > 0;
out.timersAfterRestart = intervals.filter(t => !t.cleared).map(t => t.ms);
out.scoreAfterRestart = String(el('score').textContent);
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
    assert out["timersAfterRestart"] == [500], \
        "the game restarted after game over without a drop timer"
    assert out["scoreAfterRestart"] == "0"
