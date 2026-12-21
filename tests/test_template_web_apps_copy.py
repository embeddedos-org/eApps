"""
Template web apps: Copy to Clipboard reports a failure instead of throwing.

Eighteen web apps share the same feature script. The Clipboard API exists
only in a secure context, and writeText() rejects when permission is
refused. Each app's inline script is run in Node with a minimal DOM stub and
three clipboards: none, one that refuses, and one that accepts. The text in
the result area, any exception and any unhandled rejection are recorded.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB_APPS = Path(__file__).parent.parent / "web-apps"
NODE = shutil.which("node")

TEMPLATE_APPS = [
    "ebot", "ebuffer", "ecal", "echat", "efiles", "egallery", "emusic",
    "epdf", "eplay", "eride", "esocial", "esurfer", "etools", "etravel",
    "evideo", "eviewer", "eweb", "ezip",
]

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, mode] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const unhandled = [];
process.on('unhandledRejection', reason => unhandled.push(String(reason)));

const els = {};
function el(id) {
  if (!els[id]) els[id] = { id, value: '', textContent: '', innerHTML: '', addEventListener() {} };
  return els[id];
}
const written = [];
const navigator = {};
if (mode === 'refuses') {
  navigator.clipboard = { writeText: () => Promise.reject(new Error('NotAllowedError')) };
} else if (mode === 'accepts') {
  navigator.clipboard = { writeText: t => { written.push(t); return Promise.resolve(); } };
}
const ctx = vm.createContext({ document: { getElementById: el }, navigator, console });
vm.runInContext(script, ctx);

const feature = vm.runInContext('features', ctx).find(f => f.label === 'Copy to Clipboard');
el('mainInput').value = 'hello';
let thrown = null;
try { feature.action(); } catch (e) { thrown = `${e.name}: ${e.message}`; }
setTimeout(() => {
  process.stdout.write(JSON.stringify({ shown: el('resultArea').textContent, thrown, unhandled, written }));
}, 0);
"""


def run_copy(app, mode):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(WEB_APPS / app / "index.html"), mode],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("app", TEMPLATE_APPS)
def test_copy_without_clipboard_api_reports_failure(app):
    got = run_copy(app, "missing")
    assert got["thrown"] is None
    assert got["shown"] == "Copy failed"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("app", TEMPLATE_APPS)
def test_copy_refused_reports_failure(app):
    got = run_copy(app, "refuses")
    assert got["thrown"] is None
    assert got["unhandled"] == []
    assert got["shown"] == "Copy failed"


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("app", TEMPLATE_APPS)
def test_copy_accepted_reports_copied(app):
    got = run_copy(app, "accepts")
    assert got == {"shown": "Copied!", "thrown": None, "unhandled": [], "written": ["hello"]}
