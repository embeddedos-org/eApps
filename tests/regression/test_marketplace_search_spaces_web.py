"""
Marketplace page: spaces around the search text do not matter.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const queries = JSON.parse(args[0]);
const apps = [
  { id: 'a', name: 'eTimer', description: 'Focus clock' },
  { id: 'b', name: 'eNote', description: 'Quick notes' },
].map(a => ({ ...a, category: 'native', platform: ['eos'], tags: [] }));

const els = {};
const el = id => (els[id] = els[id] || {
  innerHTML: '', textContent: '', value: '', listeners: {},
  addEventListener(type, fn) { this.listeners[type] = fn; },
  querySelectorAll: () => [],
});
const catalogue = { apps, categories: [{ id: 'native', name: 'Native', icon: '' }] };
const ctx = vm.createContext({
  document: { getElementById: el, querySelectorAll: () => [], querySelector: () => null },
  window: {}, console,
  fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve(catalogue) }),
});
vm.runInContext(script, ctx);
setTimeout(() => {
  process.stdout.write(JSON.stringify(queries.map(q => {
    el('search').value = q;
    el('search').listeners.input({ target: el('search') });
    return ['eTimer', 'eNote'].filter(n => el('app-sections').innerHTML.includes(n));
  })));
}, 20);
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.parametrize("query, expected", [
    ("etimer", ["eTimer"]),
    ("etimer ", ["eTimer"]),
    (" etimer", ["eTimer"]),
    ("focus clock ", ["eTimer"]),   # the space inside the text still counts
    ("focusclock", []),
    ("   ", ["eTimer", "eNote"]),
])
def test_search(query, expected):
    assert run([query]) == [expected]
