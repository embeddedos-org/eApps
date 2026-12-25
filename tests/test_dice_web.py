"""
Dice Roller web app: the Space shortcut does not roll a second time.

The inline script in web-apps/dice/index.html is run in Node with a minimal
DOM and canvas stub. Keys go through the page's own keydown listener and a
click on the Roll button goes through its own click listener. In a browser,
Space on a focused button also clicks that button, and Space on a focused
select opens its list, so a case that presses Space on the Roll button sends
the keydown and then the click, as the browser does. The number of rolls is
read from the page's roll history.
Skipped when Node.js is not installed.
"""

import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "dice" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cases = JSON.parse(casesJson);

function run(steps) {
  const noop = () => {};
  const ctx2d = new Proxy({}, { get: (t, k) => (k in t ? t[k] : noop), set: (t, k, v) => { t[k] = v; return true; } });
  const els = {};
  const make = (id, tag, value) => {
    const listeners = {};
    return (els[id] = {
      id, tagName: tag.toUpperCase(), value, textContent: '', innerHTML: '', style: {},
      width: 280, height: 140, getContext: () => ctx2d,
      addEventListener: (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); },
      fire: (type, ev) => (listeners[type] || []).forEach(fn => fn(ev)),
      closest(sel) {
        return sel.split(',').map(s => s.trim().toUpperCase()).includes(this.tagName) ? this : null;
      },
    });
  };
  make('c', 'canvas'); make('numDice', 'input', '2'); make('diceType', 'select', '6');
  make('modifier', 'input', '0'); make('rollBtn', 'button');
  make('resultTotal', 'div'); make('resultDetail', 'div'); make('histList', 'div');
  const body = make('body', 'body');
  const keydown = [];
  const document = {
    body,
    getElementById: id => els[id] || make(id, 'div'),
    addEventListener: (type, fn) => { if (type === 'keydown') keydown.push(fn); },
  };
  const ctx = vm.createContext({ document, navigator: {}, console, Math, Date });
  try {
    vm.runInContext(script, ctx);
  } catch (e) {
    // The touch handler at the end of the script names an undefined `C`
    // (a separate bug); everything this test uses is set up before it.
    if (!/\bC is not defined/.test(String(e))) throw e;
  }
  for (const [kind, key, target] of steps) {
    const t = els[target];
    if (kind === 'key') {
      let prevented = false;
      const ev = { key, target: t, preventDefault() { prevented = true; } };
      keydown.forEach(fn => fn(ev));
      // the browser's own action for Space on a focused button: click it
      if (key === ' ' && t.tagName === 'BUTTON' && !prevented) t.fire('click', {});
    } else {
      t.fire('click', {});
    }
  }
  return vm.runInContext('history.length', ctx);
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

CASES = [
    # (description, steps, rolls expected)
    ("space on the focused Roll button", [["key", " ", "rollBtn"]], 1),
    ("space on the focused dice type list", [["key", " ", "diceType"]], 0),
    ("space with nothing focused", [["key", " ", "body"]], 1),
    ("r with nothing focused", [["key", "r", "body"]], 1),
    ("r on the focused Roll button", [["key", "r", "rollBtn"]], 1),
    ("click on Roll", [["click", None, "rollBtn"]], 1),
    (
        "click on Roll, then space on it",
        [["click", None, "rollBtn"], ["key", " ", "rollBtn"]],
        2,
    ),
]


@functools.lru_cache(maxsize=None)
def run_cases():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps([s for _, s, _ in CASES])],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("index", range(len(CASES)), ids=[c[0] for c in CASES])
def test_each_key_press_rolls_once(index):
    name, _, expected = CASES[index]
    assert run_cases()[index] == expected, name
