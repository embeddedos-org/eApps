"""
Snake web app: two turns pressed within one move do not reverse the snake.

The inline script in web-apps/snake/index.html is run in Node with a minimal
DOM and canvas stub. Arrow keys are sent through the page's keydown listener,
and the game's tick() is called directly in place of the 130 ms interval.
Math.random is seeded and each case runs over many seeds; after the game
starts, the food is moved to a corner away from the cells the cases visit,
so the snake never grows and only the turn handling is under test.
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
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const { seeds, cases } = JSON.parse(casesJson);

function run(seed, steps) {
  let s = seed >>> 0;
  const random = () => {  // mulberry32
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
  const keydown = [];
  const document = {
    getElementById: el,
    addEventListener: (type, fn) => { if (type === 'keydown') keydown.push(fn); },
  };
  const math = Object.create(Math);
  math.random = random;
  const ctx = vm.createContext({
    document, navigator: {}, console, Math: math,
    setInterval: () => 1, clearInterval: noop,
  });
  vm.runInContext(script, ctx);
  vm.runInContext('startGame()', ctx);
  vm.runInContext('food={x:0,y:15}', ctx);
  const heads = [];
  for (const step of steps) {
    if (step === 'tick') {
      vm.runInContext('tick()', ctx);
      heads.push(JSON.parse(vm.runInContext('JSON.stringify(snake[0])', ctx)));
    } else {
      keydown.forEach(fn => fn({ key: step, preventDefault: noop }));
    }
  }
  return { seed, running: vm.runInContext('running', ctx), heads };
}

const out = cases.map(steps => seeds.map(seed => run(seed, steps)));
process.stdout.write(JSON.stringify(out));
"""

SEEDS = list(range(1, 101))

# The snake starts at (8,8), (7,8), (6,8) moving right; y grows downwards.
CASES = [
    # keys pressed before each tick, and the head after each tick
    (["ArrowUp", "ArrowLeft", "tick", "tick"], [(8, 7), (7, 7)]),
    (["ArrowDown", "ArrowLeft", "tick", "tick"], [(8, 9), (7, 9)]),
    (
        ["ArrowDown", "tick", "ArrowLeft", "ArrowUp", "tick", "tick"],
        [(8, 9), (7, 9), (7, 8)],
    ),
    (
        ["ArrowDown", "tick", "ArrowRight", "ArrowUp", "tick", "tick"],
        [(8, 9), (9, 9), (9, 8)],
    ),
    # a single turn per move behaves as before
    (["ArrowUp", "tick", "ArrowLeft", "tick"], [(8, 7), (7, 7)]),
    # a reversal on its own is still ignored
    (["ArrowLeft", "tick"], [(9, 8)]),
]


def run_cases():
    payload = {"seeds": SEEDS, "cases": [steps for steps, _ in CASES]}
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize(
    "index", range(len(CASES)), ids=[" ".join(s) for s, _ in CASES]
)
def test_quick_turns_do_not_reverse_the_snake(index):
    steps, expected = CASES[index]
    expected = [{"x": x, "y": y} for x, y in expected]
    results = run_cases()[index]
    bad = [r for r in results if not r["running"] or r["heads"] != expected]
    if bad:
        r = bad[0]
        pytest.fail(
            f"{len(bad)} of {len(SEEDS)} seeds went wrong for {' '.join(steps)}; "
            f"e.g. seed {r['seed']}: running={r['running']}, heads {r['heads']}, "
            f"expected {expected}"
        )
