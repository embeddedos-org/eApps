"""
eTrack web app: the task list works when site storage is blocked or full.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "etrack" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const mode = JSON.parse(args[0]);

const els = {};
const el = id => (els[id] = els[id] || {
  value: '', innerHTML: '', textContent: '', listeners: {},
  addEventListener(type, fn) { this.listeners[type] = fn; },
});
const stored = {};
const storage = {
  getItem: k => (k in stored ? stored[k] : null),
  setItem(k, v) {
    if (mode === 'full') throw new Error('QuotaExceededError');
    stored[k] = v;
  },
};
const ctx = vm.createContext({
  document: { getElementById: el, querySelectorAll: () => [] }, navigator: {}, console,
});
vm.runInContext('(get) => Object.defineProperty(globalThis, "localStorage", { get })', ctx)(() => {
  if (mode === 'blocked') throw new Error('SecurityError');
  return storage;
});
const out = { errors: [], stats: [] };
const attempt = fn => {
  try { fn(); } catch (e) { out.errors.push(String(e)); }
  out.stats.push(el('taskStats').textContent);
};
attempt(() => vm.runInContext(script, ctx));
const add = text => { el('taskInput').value = text; el('addTask').listeners.click(); };
attempt(() => add('one'));
attempt(() => add('two'));
attempt(() => vm.runInContext('toggleTask(0)', ctx));
attempt(() => vm.runInContext('deleteTask(1)', ctx));
out.input = el('taskInput').value;
out.stored = stored.eos_tasks ? JSON.parse(stored.eos_tasks).map(t => t.text) : null;
process.stdout.write(JSON.stringify(out));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.parametrize("mode", ["blocked", "full", "ok"])
def test_tasks_can_be_added_ticked_and_deleted(mode):
    out = run(mode)
    assert out["errors"] == []
    assert out["stats"] == [
        "0/0 completed", "0/1 completed", "0/2 completed", "1/2 completed", "1/1 completed",
    ]
    assert out["input"] == ""


def test_tasks_are_still_stored_when_storage_works():
    assert run("ok")["stored"] == ["two"]
