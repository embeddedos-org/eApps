"""
eNote web app: notes can be written when site storage is blocked or full.

The inline script in web-apps/enote/index.html is run in Node with a minimal
DOM stub. Its localStorage is a stub that works, throws on every access (as
Chrome does when cookies and site data are blocked, or in a sandboxed frame),
or throws on setItem (QuotaExceededError when storage is full). The page's
own Save button handler is clicked. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "enote" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, storageMode] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const els = {};
const listeners = {};
function el(id) {
  if (!els[id]) {
    els[id] = {
      id, value: '', innerHTML: '', textContent: '',
      addEventListener(type, fn) {
        listeners[id] = listeners[id] || {};
        (listeners[id][type] = listeners[id][type] || []).push(fn);
      },
    };
  }
  return els[id];
}
// A browser reports an error thrown by a listener and carries on, so do the same.
const listenerErrors = [];
const click = id => (listeners[id] && listeners[id].click || []).forEach(fn => {
  try { fn(); } catch (e) { listenerErrors.push(String(e)); }
});

const stored = {};
const store = {
  getItem: k => (k in stored ? stored[k] : null),
  setItem: (k, v) => {
    if (storageMode === 'full') {
      const e = new Error('The quota has been exceeded.');
      e.name = 'QuotaExceededError';
      throw e;
    }
    stored[k] = String(v);
  },
};
const sandbox = { document: { getElementById: el }, navigator: {}, console };
// window.localStorage is a getter, and a blocked one throws on access. (Node's
// vm turns an exception from a global getter into a ReferenceError; the page
// sees an exception at the same point either way.)
function getStorage() {
  if (storageMode === 'blocked') {
    const e = new Error("Failed to read the 'localStorage' property from 'Window': "
      + 'Access is denied for this document.');
    e.name = 'SecurityError';
    throw e;
  }
  return store;
}

const out = {};
try {
  const ctx = vm.createContext(sandbox);
  vm.runInContext('(get) => Object.defineProperty(globalThis, "localStorage", { get })', ctx)(getStorage);
  vm.runInContext(script, ctx);
  out.loaded = true;
  out.emptyList = el('notesList').innerHTML;
  el('noteTitle').value = 'Groceries';
  el('noteBody').value = 'milk';
  click('saveNote');
  out.afterSave = el('notesList').innerHTML;
  // Saving again edits the open note; it must not add a second one.
  el('noteBody').value = 'milk, eggs';
  click('saveNote');
  out.count = vm.runInContext('notes.length', ctx);
  out.body = vm.runInContext('notes[0] && notes[0].body', ctx);
} catch (e) {
  out.error = String(e);
}
out.listenerErrors = listenerErrors;
out.stored = stored.eos_notes || null;
process.stdout.write(JSON.stringify(out));
"""


def run(mode):
    """mode: "ok" working storage, "blocked" access throws, "full" setItem throws."""
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), mode],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_enote_saves_to_storage():
    got = run("ok")
    assert "error" not in got, got.get("error")
    assert "Groceries" in got["afterSave"]
    assert got["count"] == 1
    assert json.loads(got["stored"])[0]["body"] == "milk, eggs"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_enote_works_when_storage_is_blocked():
    got = run("blocked")
    assert "error" not in got, got.get("error")
    assert got["listenerErrors"] == []
    assert "No notes yet" in got["emptyList"]
    assert "Groceries" in got["afterSave"]
    assert got["count"] == 1
    assert got["body"] == "milk, eggs"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_enote_works_when_storage_is_full():
    got = run("full")
    assert "error" not in got, got.get("error")
    # setItem threw between adding the note and redrawing the list, so the
    # saved note never appeared.
    assert got["listenerErrors"] == []
    assert "Groceries" in got["afterSave"]
    assert got["count"] == 1
    assert got["body"] == "milk, eggs"
