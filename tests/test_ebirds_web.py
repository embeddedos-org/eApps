"""
eBirds web app: the game runs at the same speed whatever the display's refresh rate.

The inline script in web-apps/ebirds/index.html is run in Node with a minimal
DOM and canvas stub. requestAnimationFrame is driven by hand with the
timestamps a display of the given refresh rate would pass: the game is started
with the page's own click listener, then half a second of frames is played
with no further input. The game's physics constants are per 1/60 s step, so
after 0.5 s the bird and the first pipe must be where 30 such steps put them,
at every refresh rate.
Skipped when Node.js is not installed.
"""

import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "ebirds" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ratesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const rates = JSON.parse(ratesJson);

function run(hz) {
  const noop = () => {};
  // every canvas method returns the stub itself (gradients included)
  const ctx2d = new Proxy({}, {
    get: (t, k) => (k in t ? t[k] : () => ctx2d),
    set: (t, k, v) => { t[k] = v; return true; },
  });
  const listeners = {};
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, textContent: '', style: {}, width: 320, height: 480,
    getContext: () => ctx2d,
    addEventListener: (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); },
  });
  const document = { getElementById: el, addEventListener: noop };
  let pending = null;
  const ctx = vm.createContext({
    document, navigator: {}, console, Math,
    requestAnimationFrame: cb => { pending = cb; return 1; },
    cancelAnimationFrame: noop,
  });
  vm.runInContext(script, ctx);
  const frame = t => { const cb = pending; pending = null; cb(t); };
  const dt = 1000 / hz;
  const t0 = 1000;
  for (let k = 0; k < 5; k++) frame(t0 - (5 - k) * dt);  // start screen
  frame(t0);
  listeners.click.forEach(fn => fn({}));                  // tap to start
  const frames = Math.round(0.5 * hz);
  for (let k = 1; k <= frames; k++) frame(t0 + k * dt);
  return JSON.parse(vm.runInContext(
    'JSON.stringify({state, y: bird.y, pipeX: pipes.length ? pipes[0].x : null})', ctx));
}

process.stdout.write(JSON.stringify(rates.map(run)));
"""

RATES = [30, 60, 120, 144, 240]


def expected_after(steps):
    """Bird height and pipe position after `steps` updates of the page's physics."""
    y, vy = 480 / 2, -7
    for _ in range(steps):
        vy += 0.35
        y += vy
    return y, 320 - 2.2 * steps


@functools.lru_cache(maxsize=None)
def run_rates():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(RATES)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("index", range(len(RATES)), ids=[f"{r}Hz" for r in RATES])
def test_half_a_second_is_thirty_steps_at_any_refresh_rate(index):
    got = run_rates()[index]
    y, pipe_x = expected_after(30)
    assert got["state"] == "play"
    assert got["y"] == pytest.approx(y, abs=1e-6)
    assert got["pipeX"] == pytest.approx(pipe_x, abs=1e-6)
