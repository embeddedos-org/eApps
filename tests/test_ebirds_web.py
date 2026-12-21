"""
eBirds web app: the game ends when the bird touches the ground.

The inline script in web-apps/ebirds/index.html is run in Node with a minimal
DOM and canvas stub. The game is started with a flap, the same way a player
starts it, and the frames are stepped by calling the page's update(). The
ground is the 30 px strip draw() paints at the bottom of the canvas.
Math.random is fixed so the pipes are the same on every run.
Skipped when Node.js is not installed.
"""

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
const [htmlPath] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const ctx2d = new Proxy({}, { get: (t, k) => (k in t ? t[k] : () => ({ addColorStop() {} })), set: (t, k, v) => { t[k] = v; return true; } });
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', width: 320, height: 480,
  getContext: () => ctx2d, addEventListener() {},
});
const fixedMath = Object.create(Math);
fixedMath.random = () => 0.5;
const context = vm.createContext({
  document: { getElementById: el, addEventListener() {} },
  navigator: {}, console, Math: fixedMath,
  requestAnimationFrame: () => 0, cancelAnimationFrame() {},
});
vm.runInContext(script, context);
const get = expr => JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', context));

vm.runInContext('flap()', context);  // start; the bird is never flapped again
let frames = 0, lowestAlive = 0;
while (get('state') === 'play' && frames < 1000) {
  vm.runInContext('update()', context);
  frames++;
  if (get('state') === 'play') lowestAlive = Math.max(lowestAlive, get('bird.y + bird.r'));
}
process.stdout.write(JSON.stringify({
  frames, state: get('state'), lowestAlive,
  bottomAtDeath: get('bird.y + bird.r'), vyAtDeath: get('bird.vy'),
  H: get('H'),
}));
"""

GROUND_TOP = 480 - 30


def run():
    out = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(out.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")


def test_bird_that_is_not_flapped_dies():
    r = run()
    assert r["state"] == "dead", r
    assert r["H"] == 480, r


def test_game_ends_when_the_bird_reaches_the_ground():
    r = run()
    # The frame that ends the game is the first one with the bird's bottom
    # past the ground top; it moved at most one step (vy) past it.
    assert r["bottomAtDeath"] > GROUND_TOP, r
    assert r["bottomAtDeath"] - r["vyAtDeath"] <= GROUND_TOP, r


def test_bird_never_flies_inside_the_ground():
    r = run()
    assert r["lowestAlive"] <= GROUND_TOP, r
