"""
eVirus Tower Defense web app: the game speed does not depend on the display.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "evirustower" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const { hz, seconds, gap } = JSON.parse(args[0]);

const els = {};
const el = id => (els[id] = els[id] || {
  textContent: '', addEventListener() {},
  getContext: () => new Proxy({}, { get: () => () => {}, set: () => true }),
});
let frame = null;
const ctx = vm.createContext({
  document: { getElementById: el, querySelectorAll: () => [] }, navigator: {}, console,
  alert() {}, requestAnimationFrame(fn) { frame = fn; return 1; },
});
vm.runInContext(script, ctx);
vm.runInContext('startWave()', ctx);
let now = 1000;
const step = ms => { now += ms; const f = frame; frame = null; f(now); };
step(0);
for (let i = 0; i < hz * seconds; i++) step(1000 / hz);
if (gap) step(gap);
process.stdout.write(vm.runInContext(
  'JSON.stringify({spawnCount,spawnTimer,first:enemies[0]&&[enemies[0].x,enemies[0].y]})', ctx));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def play(hz, gap=0):
    return run({"hz": hz, "seconds": 4, "gap": gap})


@pytest.mark.parametrize("hz", [30, 60, 120, 144, 240])
def test_four_seconds_of_play_are_the_same_on_every_display(hz):
    out = play(hz)
    # 240 steps of 1/60 s: a virus every 61 steps, so three so far, 57 steps after the last.
    assert (out["spawnCount"], out["spawnTimer"]) == (3, 57)
    # The first virus is at the same place as on a 60 Hz display.
    assert out["first"] == pytest.approx(play(60)["first"])


def test_a_hidden_tab_does_not_skip_ahead():
    # A minute away counts as 100 ms: 6 steps, which are enough for the fourth virus.
    out = play(60, gap=60_000)
    assert (out["spawnCount"], out["spawnTimer"]) == (4, 2)
