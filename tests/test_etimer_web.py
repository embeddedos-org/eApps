"""
eTimer web app: the timer works in a browser that has no Notification API.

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
const [htmlPath, withNotification] = process.argv.slice(1);  // node -e: argv[0] is node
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
}
const out = {};
try {
  const ctx = vm.createContext(sandbox);
  vm.runInContext(script, ctx);
  out.loaded = true;
  // Short break: 5 minutes. Run it to the end and one tick past.
  vm.runInContext("setMode('short')", ctx);
  listeners.timerStart.click.forEach(fn => fn());
  for (let i = 0; i <= 5 * 60; i++) tick();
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


def run(with_notification):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), "1" if with_notification else "0"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_runs_without_notification_api():
    got = run(with_notification=False)
    assert "error" not in got, got.get("error")
    # A finished break resets to its full length, ready for the next one.
    assert got["display"] == "05:00"
    assert got["sessions"] == 1
    assert got["button"] == "Start"
    assert got["running"] == 0


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_still_notifies_when_the_api_exists():
    got = run(with_notification=True)
    assert "error" not in got, got.get("error")
    assert got["display"] == "05:00"
    assert got["notified"] == ["Short Break complete!"]
