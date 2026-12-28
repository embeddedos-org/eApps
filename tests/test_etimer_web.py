"""
eTimer web app: the timer works in a browser that has no Notification API, and
it counts down real time when its interval runs late (a background tab).

The inline script in web-apps/etimer/index.html is run in Node with a
minimal DOM stub and fake timers. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "etimer" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, withNotification, scenario] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const els = {};
const listeners = {};
function el(id) {
  if (!els[id]) {
    els[id] = {
      id, textContent: '', style: {},
      addEventListener(type, fn) {
        listeners[id] = listeners[id] || {};
        (listeners[id][type] = listeners[id][type] || []).push(fn);
      },
    };
  }
  return els[id];
}
const document = { getElementById: el, querySelectorAll: () => [] };

// Fake timers and clock: tick(ms) moves the clock on by ms (one second unless
// given) and then runs every live interval callback once. A background tab is
// modelled by a tick that moves the clock on by more than a second.
let nextId = 1;
let clock = 1700000000000;
const intervals = new Map();
function tick(ms = 1000) { clock += ms; for (const fn of [...intervals.values()]) fn(); }

const sandbox = {
  document, navigator: {}, console, Date: { now: () => clock },
  setInterval(fn) { const id = nextId++; intervals.set(id, fn); return id; },
  clearInterval(id) { intervals.delete(id); },
};
const shown = [];
if (withNotification === '1') {
  function Notification(title, opts) { shown.push(opts.body); }
  Notification.permission = 'granted';
  Notification.requestPermission = () => Promise.resolve('granted');
  sandbox.Notification = Notification;
} else if (withNotification === '2') {
  // Android Chrome: the API exists and reports 'granted', but constructing a
  // Notification from a page context throws.
  function Notification() {
    throw new TypeError("Failed to construct 'Notification': Illegal constructor.");
  }
  Notification.permission = 'granted';
  Notification.requestPermission = () => Promise.resolve('granted');
  sandbox.Notification = Notification;
}
const out = {};
try {
  const ctx = vm.createContext(sandbox);
  vm.runInContext(script, ctx);
  out.loaded = true;
  if (scenario === 'throttled') {
    // Pomodoro: 25 minutes. Ten seconds in the foreground, then the tab is
    // hidden and the browser runs the interval once a minute.
    listeners.timerStart.click.forEach(fn => fn());
    for (let i = 0; i < 10; i++) tick();
    out.afterTen = el('timerDisplay').textContent;
    tick(60000);
    out.afterMinute = el('timerDisplay').textContent;
    for (let i = 0; i < 23; i++) tick(60000);
    out.afterTwentyFour = el('timerDisplay').textContent;
    tick(60000);  // the deadline has passed: 00:00
    out.atEnd = el('timerDisplay').textContent;
    tick(60000);
    out.sessions = el('sessionCount').textContent;
    out.button = el('timerStart').textContent;
    out.running = intervals.size;
  } else {
    // Short break: 5 minutes. Run it to the end and one tick past.
    vm.runInContext("setMode('short')", ctx);
    listeners.timerStart.click.forEach(fn => fn());
    for (let i = 0; i <= 5 * 60; i++) tick();
    out.display = el('timerDisplay').textContent;
    out.sessions = el('sessionCount').textContent;
    out.button = el('timerStart').textContent;
    out.running = intervals.size;
  }
} catch (e) {
  out.error = String(e);
}
out.notified = shown;
process.stdout.write(JSON.stringify(out));
"""


def run(mode, scenario="break"):
    """mode: "0" no Notification API, "1" working API, "2" API that throws.

    scenario: "break" runs a Short Break to its end one second at a time;
    "throttled" runs a Pomodoro whose interval fires once a minute.
    """
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), mode, scenario],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_runs_without_notification_api():
    got = run("0")
    assert "error" not in got, got.get("error")
    # A finished break resets to its full length, ready for the next one.
    assert got["display"] == "05:00"
    assert got["sessions"] == 1
    assert got["button"] == "Start"
    assert got["running"] == 0


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_still_notifies_when_the_api_exists():
    got = run("1")
    assert "error" not in got, got.get("error")
    assert got["display"] == "05:00"
    assert got["notified"] == ["Short Break complete!"]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_resets_when_constructing_a_notification_throws():
    """A notification that cannot be delivered must not strand the timer.

    Android Chrome reports Notification.permission === 'granted' but throws
    'Illegal constructor' for a page-context Notification, requiring
    ServiceWorkerRegistration.showNotification() instead.  The throw happens
    after the interval is cleared and the session is counted, so without
    best-effort delivery setMode() never runs: the display stays at 00:00 and
    the next start counts another session instead of resetting.
    """
    got = run("2")
    assert "error" not in got, got.get("error")
    assert got["display"] == "05:00", got
    assert got["sessions"] == 1
    assert got["button"] == "Start"
    assert got["running"] == 0


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_counts_real_time_when_the_interval_runs_late():
    """A hidden tab runs the interval late; the countdown must follow the clock.

    Browsers throttle timers in background tabs (Chrome runs them at most once
    a minute after a tab has been hidden for five minutes). Counting one second
    per interval call made a 25:00 Pomodoro take hours in a background tab.
    """
    got = run("0", "throttled")
    assert "error" not in got, got.get("error")
    assert got["afterTen"] == "24:50"
    assert got["afterMinute"] == "23:50"
    assert got["afterTwentyFour"] == "00:50"
    assert got["atEnd"] == "00:00"
    assert got["sessions"] == 1
    assert got["button"] == "Start"
    assert got["running"] == 0
