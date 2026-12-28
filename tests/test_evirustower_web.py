"""
eVirus Tower Defense web app: each virus destroyed pays its score and gold
once.

The inline script in web-apps/evirustower/index.html is run in Node with a
minimal DOM and canvas stub. Towers are placed and the wave is started by
clicking, the same way a player does, and the frames are stepped by calling
the page's update(). The game has no randomness, so each layout is replayed
exactly.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "evirustower" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const scenario = JSON.parse(scenarioJson);

const els = {};
const handlers = {};
const ctx2d = new Proxy({}, { get: (t, k) => (k in t ? t[k] : () => ({ addColorStop() {} })), set: (t, k, v) => { t[k] = v; return true; } });
const el = id => (els[id] = els[id] || {
  id, textContent: '', width: 320, height: 320,
  getContext: () => ctx2d,
  getBoundingClientRect: () => ({ left: 0, top: 0 }),
  addEventListener(type, fn) { (handlers[id + ':' + type] = handlers[id + ':' + type] || []).push(fn); },
  dispatchEvent() {},
});
const buttons = ['basic', 'sniper', 'splash', 'start'].map(type => ({
  dataset: { type }, classList: { add() {}, remove() {} },
  addEventListener(t, fn) { this.click = fn; },
}));
const alerts = [];
const document = {
  getElementById: el,
  querySelectorAll: sel => (sel === '.tower-btn' ? buttons : []),
};
const context = vm.createContext({
  document, navigator: {}, console, Math,
  alert: m => alerts.push(String(m)),
  requestAnimationFrame: () => 0,
  MouseEvent: class {},
});
vm.runInContext(script, context);

const clickCanvas = (row, col) => handlers['c:click'].forEach(fn => fn({ clientX: col * 32 + 16, clientY: row * 32 + 16 }));
const pick = type => buttons.find(b => b.dataset.type === type).click();
const get = expr => JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', context));

let result;
if (scenario.kind === 'wave') {
  for (const [type, row, col] of scenario.towers) { pick(type); clickCanvas(row, col); }
  const goldAfterBuild = get('gold');
  pick('start');
  let frames = 0;
  while (get('wave') === 1 && frames < 20000) {
    vm.runInContext('update()', context);
    frames++;
  }
  result = {
    frames, wave: get('wave'), score: get('score'), gold: get('gold'), lives: get('lives'),
    goldAfterBuild, spawned: get('spawnCount'), alerts,
    scoreText: String(el('score').textContent), goldText: String(el('gold').textContent),
  };
} else if (scenario.kind === 'start') {
  // Press Start Wave, then click an empty cell beside the path.
  pick('start');
  const afterButton = { waveRunning: get('waveRunning'), selected: get('selectedType') };
  for (let i = 0; i < 200; i++) vm.runInContext('update()', context);
  const spawnedAfterFrames = get('spawnCount');
  clickCanvas(3, 3);
  result = {
    afterButton, spawnedAfterFrames,
    towers: get('towers.length'), gold: get('gold'),
  };
} else {
  // A hand-made frame: viruses and a bullet about to land.
  vm.runInContext(scenario.setup, context);
  vm.runInContext('update()', context);
  result = { score: get('score'), gold: get('gold'), lives: get('lives'), alerts };
}
process.stdout.write(JSON.stringify(result));
"""


def run(scenario):
    out = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(scenario)],
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    return json.loads(out.stdout)


# Tower layouts beside the path. Several towers in range of the same virus
# fire at it together, so more than one bullet is in flight when it dies.
LAYOUTS = {
    "one sniper": [["sniper", 3, 3]],
    "two basic": [["basic", 5, 1], ["basic", 3, 1]],
    "five basic": [
        ["basic", 5, 1],
        ["basic", 3, 1],
        ["basic", 5, 3],
        ["basic", 1, 3],
        ["basic", 3, 5],
    ],
    "basic and sniper": [["basic", 5, 1], ["sniper", 3, 3]],
    "sniper and splash": [["sniper", 3, 3], ["splash", 5, 3]],
    "basic and splash": [["basic", 5, 1], ["splash", 3, 3]],
    "two sniper": [["sniper", 3, 3], ["sniper", 5, 5]],
}


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("layout", sorted(LAYOUTS))
def test_each_virus_pays_once(layout):
    r = run({"kind": "wave", "towers": LAYOUTS[layout]})
    assert r["wave"] == 2, r  # the first wave finished
    spawned = r["spawned"]
    leaked = 20 - r["lives"]
    destroyed = spawned - leaked
    assert destroyed > 0, r
    # 10 points and 5 gold for each virus destroyed, plus the 30 gold wave bonus.
    assert r["score"] == 10 * destroyed, r
    assert r["gold"] == r["goldAfterBuild"] + 5 * destroyed + 30, r
    assert r["scoreText"] == str(r["score"]) and r["goldText"] == str(r["gold"]), r


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_start_wave_button_starts_the_wave():
    r = run({"kind": "start"})
    assert r["afterButton"]["waveRunning"] is True, r
    assert r["spawnedAfterFrames"] > 0, r  # viruses arrive without a grid click


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_grid_click_after_start_wave_places_a_tower():
    # Start Wave does not take over the tower selection, so the next click on
    # the grid builds the tower that was selected (basic, 30 gold).
    r = run({"kind": "start"})
    assert r["afterButton"]["selected"] == "basic", r
    assert r["towers"] == 1, r
    assert r["gold"] == 120, r


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_virus_that_got_through_pays_nothing():
    # The virus is on the last path cell, so this frame it leaves the board and
    # costs a life; the bullet next to it lands in the same frame.
    setup = """
      const last = PATH[PATH.length - 1];
      const v = {pathIdx: PATH.length - 1, x: last[1] * SZ + SZ / 2, y: last[0] * SZ + SZ / 2,
                 hp: 5, maxHp: 5, speed: 1};
      enemies = [v];
      bullets = [{x: v.x - 1, y: v.y, tx: v, damage: 10, speed: 4, color: '#000'}];
    """
    r = run({"kind": "direct", "setup": setup})
    assert r["lives"] == 19, r
    assert r["score"] == 0, r
    assert r["gold"] == 150, r


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_single_bullet_kill_still_pays():
    setup = """
      const v = {pathIdx: 0, x: PATH[0][1] * SZ + SZ / 2, y: PATH[0][0] * SZ + SZ / 2,
                 hp: 5, maxHp: 5, speed: 0};
      enemies = [v];
      bullets = [{x: v.x - 1, y: v.y, tx: v, damage: 10, speed: 4, color: '#000'}];
    """
    r = run({"kind": "direct", "setup": setup})
    assert r["score"] == 10, r
    assert r["gold"] == 155, r
    assert r["lives"] == 20, r


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_splash_pays_for_each_virus_it_destroys():
    # Two weak viruses side by side; the splash hit on the first destroys both.
    setup = """
      const mk = dx => ({pathIdx: 0, x: PATH[0][1] * SZ + SZ / 2 + dx, y: PATH[0][0] * SZ + SZ / 2,
                         hp: 5, maxHp: 5, speed: 0});
      enemies = [mk(0), mk(10)];
      bullets = [{x: enemies[0].x - 1, y: enemies[0].y, tx: enemies[0], damage: 20, speed: 4,
                  color: '#000', splash: 1.5}];
    """
    r = run({"kind": "direct", "setup": setup})
    assert r["score"] == 20, r
    assert r["gold"] == 160, r
