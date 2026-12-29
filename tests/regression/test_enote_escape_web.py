"""
eNote web app: a note's title and body are shown as text, never run as HTML.

The inline script in web-apps/enote/index.html is run in Node with a minimal
DOM and localStorage stub. Notes reach the list two ways, both exercised here:
from localStorage when the page loads, and through the page's own Save click
listener. Each case reads the note list's innerHTML, checks that no markup
from the note survives as markup, and that the card shows the note's text
once the HTML entities are decoded. Skipped when Node.js is not installed.
"""

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent.parent / "web-apps" / "enote" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function run(c) {
  const store = c.stored ? { eos_notes: JSON.stringify(c.stored) } : {};
  const localStorage = {
    getItem: k => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
  };
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, value: '', innerHTML: '', listeners: {},
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
  });
  const document = { getElementById: el };
  const ctx = vm.createContext({ document, localStorage, navigator: {}, console, Date });
  vm.runInContext(script, ctx);
  if (c.typed) {
    el('noteTitle').value = c.typed.title;
    el('noteBody').value = c.typed.body;
    el('saveNote').listeners.click.forEach(fn => fn());
  }
  return el('notesList').innerHTML;
}

process.stdout.write(JSON.stringify(JSON.parse(casesJson).map(run)));
"""

PAYLOAD = "<img src=x onerror=alert(document.domain)>"

# Each case: how the note reaches the page, then the title and preview the
# card must show as text.
CASES = {
    "stored title with an event handler": (
        {"stored": [{"title": PAYLOAD, "body": "hello"}]},
        PAYLOAD,
        "hello",
    ),
    "stored body with an event handler": (
        {"stored": [{"title": "Plan", "body": PAYLOAD}]},
        "Plan",
        PAYLOAD,
    ),
    "saved title and body with markup": (
        {"typed": {"title": PAYLOAD, "body": "<script>x()</script>"}},
        PAYLOAD,
        "<script>x()</script>",
    ),
    "angle brackets in ordinary text": (
        {"typed": {"title": "use <b> for bold", "body": "a < b && c > d"}},
        "use <b> for bold",
        "a < b && c > d",
    ),
    "quotes cannot leave an attribute": (
        {"typed": {"title": "\"' onmouseover=alert(1) x='", "body": "it's"}},
        "\"' onmouseover=alert(1) x='",
        "it's",
    ),
    # The preview is cut at 60 characters; a cut tag must not swallow the rest.
    "a preview cut inside a tag": (
        {"stored": [{"title": "Cut", "body": "x" * 55 + "<div class='a'>"}]},
        "Cut",
        "x" * 55 + "<div ",
    ),
    "an already escaped entity stays literal": (
        {"typed": {"title": "&lt;b&gt;", "body": "&amp;"}},
        "&lt;b&gt;",
        "&amp;",
    ),
    # unchanged behaviour
    "plain note": (
        {"typed": {"title": "Groceries", "body": "milk, eggs"}},
        "Groceries",
        "milk, eggs",
    ),
    "an untitled note": (
        {"stored": [{"title": "", "body": "body"}]},
        "Untitled",
        "body",
    ),
}

CARD = re.compile(
    r'<div class="note-card-title">([^<]*)</div>'
    r'<div class="note-card-preview">([^<]*)</div>'
    r'<button class="note-del"'
)

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.fixture(scope="module")
def results():
    payload = [setup for setup, _, _ in CASES.values()]
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(CASES, json.loads(proc.stdout)))


@pytest.mark.parametrize("name", list(CASES))
def test_note_text_is_shown_as_text(results, name):
    _, title, preview = CASES[name]
    cards = CARD.findall(results[name])
    # Exactly one card, and its only markup is the page's own: any tag from
    # the note would break the [^<]* match above.
    assert len(cards) == 1, results[name]
    assert [html.unescape(part) for part in cards[0]] == [title, preview]
