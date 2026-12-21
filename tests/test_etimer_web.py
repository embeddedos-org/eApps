"""
eTimer web app: the timer works in a browser that has no Notification API, and
only a finished focus period counts as a session.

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
const [htmlPath, withNotification, timerMode = 'short'] = process.argv.slice(1);  // node -e: argv[0] is node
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

// Fake timers: tick() runs every live interval callback once.
let nextId = 1;
const intervals = new Map();
function tick() { for (const fn of [...intervals.values()]) fn(); }

const sandbox = {
  document, navigator: {}, console,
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
  // Run the chosen period to the end and one tick past.
  const mins = { pomodoro: 25, short: 5, long: 15 }[timerMode];
  vm.runInContext(`setMode('${timerMode}')`, ctx);
  listeners.timerStart.click.forEach(fn => fn());
  for (let i = 0; i <= mins * 60; i++) tick();
  out.display = el('timerDisplay').textContent;
  out.sessions = el('sessionCount').textContent;
  out.button = el('timerStart').textContent;
  out.running = intervals.size;
} catch (e) {
  out.error = String(e);
}
out.notified = shown;
process.stdout.write(JSON.stringify(out));
"""


def run(mode, timer_mode="short"):
    """mode: "0" no Notification API, "1" working API, "2" API that throws.

    timer_mode: the period run to completion: "pomodoro", "short" or "long".
    """
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), mode, timer_mode],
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
    assert got["sessions"] == 0  # a break is not a session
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
    assert got["sessions"] == 0  # a break is not a session
    assert got["button"] == "Start"
    assert got["running"] == 0


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize(
    "timer_mode, display, label, sessions",
    [
        ("pomodoro", "25:00", "Focus complete!", 1),
        ("short", "05:00", "Short Break complete!", 0),
        ("long", "15:00", "Long Break complete!", 0),
    ],
)
def test_etimer_counts_only_finished_focus_periods(timer_mode, display, label, sessions):
    got = run("1", timer_mode)
    assert "error" not in got, got.get("error")
    assert got["display"] == display
    assert got["notified"] == [label]
    assert got["sessions"] == sessions
    assert got["button"] == "Start"
    assert got["running"] == 0
