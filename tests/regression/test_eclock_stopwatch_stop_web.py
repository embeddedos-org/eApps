"""
eClock web app: the stopwatch can be stopped, resumed and reset.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "eclock" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const steps = JSON.parse(args[0]);

const els = {};
const el = id => (els[id] = els[id] || {
  id, value: '', textContent: '', innerHTML: '', children: [], listeners: {},
  addEventListener(type, fn) { this.listeners[type] = fn; },
  insertAdjacentHTML(where, html) { this.innerHTML = html + this.innerHTML; },
});
let now = new Date(2026, 0, 5, 7, 0, 0).getTime(), nextId = 1;
const timers = new Map();
class FakeDate extends Date {
  constructor(...a) { if (a.length) super(...a); else super(now); }
  static now() { return now; }
}
const alerts = [];
const ctx = vm.createContext({
  document: { getElementById: el, querySelectorAll: () => [] },
  navigator: {}, console, Date: FakeDate, alert: m => alerts.push(String(m)),
  setInterval(fn) { timers.set(nextId, fn); return nextId++; },
  clearInterval(id) { timers.delete(id); },
});
vm.runInContext(script, ctx);

const out = [];
for (const [what, arg] of steps) {
  if (what === 'click') el(arg).listeners.click();
  if (what === 'time') el('alarmTime').value = arg;
  if (what === 'wait') { now += arg; for (const fn of [...timers.values()]) fn(); }
  out.push({
    alerts: alerts.length, status: el('alarmStatus').textContent,
    display: el('swDisplay').textContent, first: el('swStart').textContent,
    second: el('swReset').textContent, laps: (el('laps').innerHTML.match(/<li/g) || []).length,
  });
}
process.stdout.write(JSON.stringify(out));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


START, SECOND = ["click", "swStart"], ["click", "swReset"]


def test_stop_keeps_the_time_and_the_laps():
    out = run([START, ["wait", 1500], START, SECOND, ["wait", 5000]])
    assert out[0]["second"] == "Stop"
    for step in out[3:]:
        assert (step["display"], step["laps"]) == ("00:01.50", 1)
        assert (step["first"], step["second"]) == ("Start", "Reset")


def test_start_carries_on_from_the_stopped_time():
    out = run([START, ["wait", 1500], SECOND, ["wait", 5000], START, ["wait", 1000]])
    assert out[-1]["display"] == "00:02.50"
    assert (out[-1]["first"], out[-1]["second"]) == ("Lap", "Stop")


def test_reset_clears_a_stopped_stopwatch():
    out = run([START, ["wait", 1500], START, SECOND, SECOND, START, ["wait", 1000]])
    assert (out[4]["display"], out[4]["laps"]) == ("00:00.00", 0)
    assert out[-1]["display"] == "00:01.00"
