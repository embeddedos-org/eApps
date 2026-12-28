"""
eClock web app: once the alarm has rung, the page no longer says it is set.

The inline script in web-apps/eclock/index.html is run in Node with a minimal
DOM stub, a clock the test sets (Date), and timers the test fires by hand
(setInterval). The alarm is set with the page's own Set Alarm listener and
checked by firing the interval that listener starts. window.alert is recorded.
Skipped when Node.js is not installed.
"""

import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "eclock" / "index.html"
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
  let now = new Date(2026, 0, 5, 6, 58, 0).getTime();
  class FakeDate extends Date {
    constructor(...a) { if (a.length) super(...a); else super(now); }
    static now() { return now; }
  }
  const timers = new Map();
  let nextId = 1;
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, value: '', textContent: '', innerHTML: '', style: {}, children: [], dataset: {},
    classList: { add: noop, remove: noop },
    listeners: {},
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
    insertAdjacentHTML: noop,
  });
  const alerts = [];
  const ctx = vm.createContext({
    document: { getElementById: el, querySelectorAll: () => [] },
    navigator: {}, console, Math, Date: FakeDate, String,
    setInterval: (fn, ms) => { const id = nextId++; timers.set(id, { fn, ms }); return id; },
    clearInterval: id => { timers.delete(id); },
    alert: msg => alerts.push(msg),
  });
  vm.runInContext(script, ctx);
  const out = [];
  for (const [kind, arg] of steps) {
    if (kind === 'set') {
      el('alarmTime').value = arg;
      el('setAlarm').listeners.click.forEach(fn => fn({}));
    } else if (kind === 'at') {
      const [h, m, s] = arg.split(':').map(Number);
      now = new Date(2026, 0, 5, h, m, s).getTime();
      // fire every 1 s timer once, as the browser would in that second
      [...timers.values()].filter(t => t.ms === 1000).forEach(t => t.fn());
    } else if (kind === 'check') {
      out.push({ status: el('alarmStatus').textContent, alerts: alerts.length });
    }
  }
  return out;
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

CASES = [
    # (description, steps, status and alert count at each check)
    (
        "set, not yet rung",
        [["set", "07:00"], ["at", "06:59:30"], ["check", None]],
        [("Alarm set for 07:00", 0)],
    ),
    (
        "set, then rung",
        [["set", "07:00"], ["at", "07:00:01"], ["check", None]],
        [("", 1)],
    ),
    (
        "rung, then the next minute",
        [["set", "07:00"], ["at", "07:00:01"], ["at", "07:01:00"], ["check", None]],
        [("", 1)],
    ),
    (
        "rung, then set again",
        [
            ["set", "07:00"],
            ["at", "07:00:01"],
            ["set", "07:05"],
            ["check", None],
            ["at", "07:05:00"],
            ["check", None],
        ],
        [("Alarm set for 07:05", 1), ("", 2)],
    ),
]


@functools.lru_cache(maxsize=None)
def run_cases():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps([s for _, s, _ in CASES])],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("index", range(len(CASES)), ids=[c[0] for c in CASES])
def test_alarm_status_matches_the_alarm(index):
    _, _, expected = CASES[index]
    got = [(c["status"], c["alerts"]) for c in run_cases()[index]]
    assert got == [tuple(e) for e in expected]
