"""
eTimer web app: notification permission is asked for from a user gesture.

Firefox (72 and later) and Safari only show a notification permission prompt
when requestPermission() is called while handling a user action such as a
click; a request made as the page loads is ignored, the permission stays
"default", and the "complete" notification is never shown.

The inline script in web-apps/etimer/index.html is run in Node with a minimal
DOM stub and fake timers. The Notification stub records, for each permission
request, whether it was made inside a click handler, and grants it only then,
as those browsers do. Skipped when Node.js is not installed.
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
const [htmlPath] = process.argv.slice(1);  // node -e: argv[0] is node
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

// A click is a user gesture while its handlers run.
let inGesture = false;
function click(id) {
  inGesture = true;
  try { (listeners[id] && listeners[id].click || []).forEach(fn => fn()); }
  finally { inGesture = false; }
}

// Fake timers: tick() runs every live interval callback once.
let nextId = 1;
const intervals = new Map();
function tick() { for (const fn of [...intervals.values()]) fn(); }

const requests = [];
const shown = [];
function Notification(title, opts) { shown.push(opts.body); }
Notification.permission = 'default';
Notification.requestPermission = () => {
  requests.push(inGesture ? 'click' : 'no gesture');
  if (inGesture) Notification.permission = 'granted';
  return Promise.resolve(Notification.permission);
};

const sandbox = {
  document, navigator: {}, console, Notification,
  setInterval(fn) { const id = nextId++; intervals.set(id, fn); return id; },
  clearInterval(id) { intervals.delete(id); },
};
const out = {};
try {
  const ctx = vm.createContext(sandbox);
  vm.runInContext(script, ctx);
  out.atLoad = requests.slice();
  // Short break: 5 minutes. Start it, run it to the end and one tick past.
  vm.runInContext("setMode('short')", ctx);
  click('timerStart');
  out.afterStart = requests.slice();
  for (let i = 0; i <= 5 * 60; i++) tick();
  out.display = el('timerDisplay').textContent;
  // A second Start does not ask again once the answer is known.
  click('timerStart');
  out.afterSecondStart = requests.slice();
} catch (e) {
  out.error = String(e);
}
out.permission = Notification.permission;
out.notified = shown;
process.stdout.write(JSON.stringify(out));
"""


def run():
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_etimer_asks_for_notifications_from_the_start_click():
    got = run()
    assert "error" not in got, got.get("error")
    assert got["atLoad"] == []
    assert got["afterStart"] == ["click"]
    assert got["permission"] == "granted"
    assert got["display"] == "05:00"
    assert got["notified"] == ["Short Break complete!"]
    assert got["afterSecondStart"] == ["click"]
