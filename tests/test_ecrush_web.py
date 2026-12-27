"""
eCrush web app: a click outside the 7x7 grid is ignored.

The inline script in web-apps/ecrush/index.html is run in Node with a
minimal DOM and canvas stub. The canvas keeps the listeners the page adds,
so each case sends clicks, or touches, at canvas coordinates through the page's
own handlers and reads back the selection, the board and any error thrown.
Math.random is a seeded PRNG, so every run deals the same board. Skipped
when Node.js is not installed.

The canvas is 280 px square but the grid is 7 cells of 38 px, 266 px, so
the strip from 266 to 280 px on the right and at the bottom lies outside it.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "ecrush" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cases = JSON.parse(casesJson);

function run({ seed, input, clicks }) {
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
  const listeners = {};
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', width: 280, height: 280,
    getContext: () => ctx2d,
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    dispatchEvent(ev) { (listeners[ev.type] || []).forEach(fn => fn(ev)); },
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
  });
  const ctx = vm.createContext({
    document: { getElementById: el, addEventListener() {} },
    navigator: {}, console, Math: math, JSON,
    MouseEvent: function (type, init) { Object.assign(this, init, { type }); },
  });
  vm.runInContext(script, ctx);
  const before = vm.runInContext('JSON.stringify(board)', ctx);
  const steps = clicks.map(([x, y]) => {
    let error = null;
    try {
      const at = { clientX: x, clientY: y };
      const ev = input === 'touchstart' ? { touches: [at], preventDefault() {} } : at;
      (listeners[input] || []).forEach(fn => fn(ev));
    } catch (e) {
      error = String(e);
    }
    return { sel: JSON.parse(vm.runInContext('JSON.stringify(sel||null)', ctx)), error };
  });
  const after = vm.runInContext('JSON.stringify(board)', ctx);
  return { steps, boardUnchanged: before === after };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

# Each case: the clicks, as canvas (x, y), and the selection expected after
# each click (None for no selection).
CASES = {
    # the corner of the strip maps to row 7, column 7, which does not exist
    "corner strip": ([[275, 275]], [None]),
    # the right strip maps to column 7
    "right strip": ([[275, 20]], [None]),
    # the bottom strip maps to row 7
    "bottom strip": ([[20, 275]], [None]),
    # the issue's reproduction: the strip, then the gem next to the phantom cell
    "strip then neighbour": ([[275, 275], [250, 275]], [None, None]),
    # a click on the strip leaves a real selection alone
    "strip after a gem": ([[20, 20], [275, 20]], [{"r": 0, "c": 0}, {"r": 0, "c": 0}]),
    # the last real cell is still selectable
    "last cell": ([[260, 260]], [{"r": 6, "c": 6}]),
}


# A tap reaches click() by another way: the page turns touchstart into a click.
INPUTS = ["click", "touchstart"]


def run_cases():
    keys = [(name, event) for name in CASES for event in INPUTS]
    payload = [{"seed": 1, "input": event, "clicks": CASES[name][0]} for name, event in keys]
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(keys, json.loads(proc.stdout)))


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.fixture(scope="module")
def results():
    return run_cases()


@pytest.mark.parametrize("event", INPUTS)
@pytest.mark.parametrize("name", list(CASES))
def test_clicks_outside_the_grid_are_ignored(results, name, event):
    _, expected = CASES[name]
    got = results[name, event]
    assert [step["error"] for step in got["steps"]] == [None] * len(expected)
    assert [step["sel"] for step in got["steps"]] == expected
    assert got["boardUnchanged"]
