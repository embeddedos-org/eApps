"""
eNote web app: unsaved text is not thrown away without asking.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "enote" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const { answer, steps } = JSON.parse(args[0]);

const els = {};
const el = id => (els[id] = els[id] || {
  value: '', innerHTML: '', listeners: {},
  addEventListener(type, fn) { this.listeners[type] = fn; },
});
let asked = 0;
const store = { eos_notes: JSON.stringify([{ title: 'First', body: 'one' }, { title: 'Second', body: 'two' }]) };
const ctx = vm.createContext({
  document: { getElementById: el, querySelectorAll: () => [] }, navigator: {}, console,
  confirm() { asked++; return answer; },
  localStorage: { getItem: k => store[k] || null, setItem(k, v) { store[k] = v; } },
});
vm.runInContext(script, ctx);
for (const [what, arg] of steps) {
  if (what === 'open') vm.runInContext(`loadNote(${arg})`, ctx);
  if (what === 'delete') vm.runInContext(`deleteNote(${arg})`, ctx);
  if (what === 'press') el(arg).listeners.click();
  if (what === 'title') el('noteTitle').value = arg;
  if (what === 'body') el('noteBody').value = arg;
}
process.stdout.write(JSON.stringify([asked, el('noteTitle').value, el('noteBody').value]));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def play(answer, *steps):
    return run({"answer": answer, "steps": steps})


OPEN, NEW, SAVE = ["open", 1], ["press", "newNote"], ["press", "saveNote"]


@pytest.mark.parametrize("leave", [OPEN, NEW])
@pytest.mark.parametrize("start", [[], [["open", 0]]])
def test_unsaved_text_stays_when_the_user_says_no(start, leave):
    assert play(False, *start, ["title", "T"], ["body", "typed"], leave) == [1, "T", "typed"]


def test_unsaved_text_goes_when_the_user_says_yes():
    assert play(True, ["body", "typed"], OPEN) == [1, "Second", "two"]
    assert play(True, ["body", "typed"], NEW) == [1, "", ""]


@pytest.mark.parametrize("steps, shown", [
    ([OPEN], ["Second", "two"]),                                   # nothing typed
    ([["open", 0], OPEN], ["Second", "two"]),                      # nothing changed
    ([["body", "typed"], SAVE, OPEN], ["First", "one"]),           # saved, without a title
    ([["open", 0], ["title", " First "], SAVE, NEW], ["", ""]),    # saved, title trimmed
    ([["open", 0], ["delete", 0], NEW], ["", ""]),                 # the open note was deleted
])
def test_no_question_when_nothing_would_be_lost(steps, shown):
    assert play(False, *steps) == [0, *shown]
