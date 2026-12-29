"""
eClock web app: Set Alarm with an empty time field leaves the alarm alone.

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


MINUTE = 60_000


def test_an_empty_time_keeps_the_alarm_that_is_set():
    out = run([
        ["time", "07:02"], ["click", "setAlarm"],
        ["time", ""], ["click", "setAlarm"],
        ["wait", MINUTE], ["wait", MINUTE],
    ])
    assert out[3]["status"] == "Alarm set for 07:02"
    assert [s["alerts"] for s in out[4:]] == [0, 1]


def test_an_empty_time_sets_no_alarm():
    out = run([["time", ""], ["click", "setAlarm"], ["wait", MINUTE]])
    assert out[-1]["status"] == ""
    assert out[-1]["alerts"] == 0


def test_a_new_time_replaces_the_alarm():
    out = run([
        ["time", "07:01"], ["click", "setAlarm"],
        ["time", "07:02"], ["click", "setAlarm"],
        ["wait", MINUTE], ["wait", MINUTE],
    ])
    assert out[3]["status"] == "Alarm set for 07:02"
    assert [s["alerts"] for s in out[4:]] == [0, 1]
