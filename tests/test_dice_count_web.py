"""
Dice Roller web app: the dice count is kept between 1 and 10.

The inline script in web-apps/dice/index.html is run in Node with a minimal
DOM and canvas stub, the count is typed into the numDice field and roll() is
called, the same thing the Roll button does. Math.random is fixed so each
die shows a 4. Skipped when Node.js is not installed.

Loading the script on master stops at the last lines with "C is not defined"
from the touch handler. PR #110 fixes that. roll() is a function declaration,
so it is defined before that line runs and the harness carries on after this
one error. Any other error fails the tests, and so does this one when the page
no longer has the line that causes it.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "dice" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, count] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const ctx2d = new Proxy({}, { get: (t, k) => (k in t ? t[k] : () => {}), set: (t, k, v) => { t[k] = v; return true; } });
const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', innerHTML: '', width: 280, height: 140,
  value: { numDice: '2', diceType: '6', modifier: '0' }[id] || '',
  getContext: () => ctx2d, addEventListener() {}, dispatchEvent() {},
});
const fixedMath = Object.create(Math);
fixedMath.random = () => 0.5;  // floor(0.5 * 6) + 1 = 4 on every die
const context = vm.createContext({
  document: { getElementById: el, addEventListener() {}, querySelectorAll: () => [] },
  navigator: {}, console, Math: fixedMath, Date,
});
let loadError = null;
try { vm.runInContext(script, context); } catch (e) {
  if (e.message !== 'C is not defined') throw e;
  loadError = e.message;
}
el('numDice').value = count;
vm.runInContext('roll()', context);
process.stdout.write(JSON.stringify({
  rolls: JSON.parse(vm.runInContext('JSON.stringify(rolls)', context)),
  total: String(el('resultTotal').textContent),
  detail: String(el('resultDetail').textContent),
  height: el('c').height,
  field: String(el('numDice').value),
  loadError,
}));
"""


def roll(count):
    out = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), count],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return json.loads(out.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")


def test_page_loads_with_no_error_but_the_known_one():
    # `C` is used at the start of a line and never declared, until #110 is merged.
    known = re.search(r"^C\.addEventListener", HTML.read_text(encoding="utf-8"), re.M)
    assert roll("2")["loadError"] == ("C is not defined" if known else None)


@pytest.mark.parametrize("count", ["-3", "-1", "0"])
def test_count_below_one_rolls_one_die(count):
    r = roll(count)
    assert r["rolls"] == [4], r
    assert r["detail"] == "1d6: [4] = 4", r
    assert r["total"] == "4", r
    assert r["height"] > 0, r
    assert r["field"] == "1", r


@pytest.mark.parametrize("count,dice", [("1", 1), ("3", 3), ("10", 10), ("25", 10), ("", 1)])
def test_count_in_range_and_above(count, dice):
    r = roll(count)
    assert r["rolls"] == [4] * dice, r
    assert r["detail"] == f"{dice}d6: [{', '.join(['4'] * dice)}] = {4 * dice}", r
    assert r["field"] == str(dice), r
