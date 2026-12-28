"""
eNote web app: deleting a note keeps Save pointed at the note that is open.

The inline script in web-apps/enote/index.html is run in Node with a minimal
DOM and localStorage stub, as tests/test_snake_web.py does. Notes are opened
and deleted through the page's own loadNote() and deleteNote(), the editor
fields are set as a user would type, and Save is pressed through the page's
own click listener. Each case checks what Save stored and which card the list
marks as open. Skipped when Node.js is not installed.
"""

import functools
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
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function run(c) {
  const store = { eos_notes: JSON.stringify(c.notes) };
  const localStorage = {
    getItem: k => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
  };
  const els = {};
  const el = id => (els[id] = els[id] || {
    id, value: '', innerHTML: '', listeners: {},
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
  });
  const ctx = vm.createContext({
    document: { getElementById: el }, localStorage, navigator: {}, console, Date,
  });
  vm.runInContext(script, ctx);
  for (const [op, arg] of c.steps) {
    if (op === 'open') vm.runInContext(`loadNote(${arg})`, ctx);
    else if (op === 'delete') vm.runInContext(`deleteNote(${arg})`, ctx);
    else if (op === 'body') el('noteBody').value = arg;
    else if (op === 'index') vm.runInContext(`activeIdx = ${arg}`, ctx);
    else if (op === 'save') el('saveNote').listeners.click.forEach(fn => fn({}));
  }
  // A Save aimed past the end of the list leaves a hole, stored as null.
  const stored = JSON.parse(store.eos_notes);
  const saved = stored.map(n => (n ? [n.title, n.body] : null));
  const created = stored.map(n => n && n.created);
  const cards = el('notesList').innerHTML.split('class="note-card ').slice(1);
  const active = cards.findIndex(card => card.startsWith('active'));
  return { saved, created, active };
}

process.stdout.write(JSON.stringify(JSON.parse(casesJson).map(run)));
"""

NOTES = [{"title": t, "body": t.lower(), "created": n} for n, t in enumerate("ABC", 1)]

# (name, steps, notes stored after the steps, index of the card marked open)
CASES = [
    (
        "delete a note above the open one",
        [["open", 1], ["delete", 0], ["body", "b edited"], ["save", None]],
        [["B", "b edited"], ["C", "c"]],
        0,
    ),
    (
        "delete the first of three while the last is open",
        [["open", 2], ["delete", 0], ["body", "c edited"], ["save", None]],
        [["B", "b"], ["C", "c edited"]],
        1,
    ),
    (
        "delete two notes above the open one",
        [["open", 2], ["delete", 0], ["delete", 0], ["body", "c edited"], ["save", None]],
        [["C", "c edited"]],
        0,
    ),
    # unchanged behaviour
    (
        "delete a note below the open one",
        [["open", 0], ["delete", 2], ["body", "a edited"], ["save", None]],
        [["A", "a edited"], ["B", "b"]],
        0,
    ),
    (
        "delete the open note, then save a new one",
        [["open", 1], ["delete", 1], ["body", "fresh"], ["save", None]],
        [["Untitled", "fresh"], ["A", "a"], ["C", "c"]],
        0,
    ),
    # No known route leaves the index past the end of the list. If one does,
    # Save adds a note instead of storing a hole.
    (
        "save with an index past the end of the list",
        [["index", 5], ["body", "kept"], ["save", None]],
        [["Untitled", "kept"], ["A", "a"], ["B", "b"], ["C", "c"]],
        0,
    ),
]


@functools.lru_cache(maxsize=None)
def run_cases():
    """All cases in one Node process, run once for the whole file."""
    payload = [{"notes": NOTES, "steps": steps} for _, steps, _, _ in CASES]
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.mark.parametrize("index", range(len(CASES)), ids=[c[0] for c in CASES])
def test_save_after_delete_updates_the_open_note(index):
    _, steps, expected_saved, expected_active = CASES[index]
    result = run_cases()[index]
    assert result["saved"] == expected_saved
    assert result["active"] == expected_active


def test_saving_an_existing_note_keeps_its_creation_time():
    names = [c[0] for c in CASES]
    result = run_cases()[names.index("delete a note below the open one")]
    assert result["saved"][0] == ["A", "a edited"]
    assert result["created"] == [1, 2]
