"""
Minesweeper and eTrack web apps: the keyboard focus survives a redraw.

Both pages build their buttons again after every action. The inline script of
each page is run in Node with a minimal DOM stub that tracks the focused
element: an element that is no longer in the page cannot have the focus.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

MINESWEEPER = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];

let active = null;
const make = () => ({
  textContent: '', className: '', style: {}, classList: { add() {}, remove() {} },
  focus() { active = this; },
});
const els = {};
const board = make();
board.children = [];
board.appendChild = c => board.children.push(c);
Object.defineProperty(board, 'innerHTML', { set() { board.children = []; } });
const ctx = vm.createContext({
  document: {
    getElementById: id => (id === 'board' ? board : (els[id] = els[id] || make())),
    querySelectorAll: () => [], createElement: make,
    get activeElement() { return board.children.includes(active) ? active : null; },
  },
  navigator: {}, console, alert() {}, setInterval: () => 1, clearInterval() {},
});
vm.runInContext(script, ctx);

const out = [];
const at = () => board.children.indexOf(active);
board.children[40].focus();
board.children[40].oncontextmenu({ preventDefault() {} });
out.push(at());
board.children[40].oncontextmenu({ preventDefault() {} });
board.children[40].onclick();
out.push(at());
active = null;                       // the focus is somewhere else on the page
vm.runInContext('render()', ctx);
out.push(at());
process.stdout.write(JSON.stringify(out));
"""

ETRACK = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const { tasks, filter, focus } = JSON.parse(args[0]);

let active = null, controls = [];
const els = {};
const list = {
  set innerHTML(html) {
    controls = [...html.matchAll(/<(input|button)\b[^>]*?on(?:change|click)="([^"]*)"/g)]
      .map(m => ({ tag: m[1], handler: m[2], focus() { active = this; } }));
  },
};
const el = id => (id === 'taskList' ? list : (els[id] = els[id] || {
  value: '', textContent: '', addEventListener() {},
}));
const ctx = vm.createContext({
  document: {
    getElementById: el,
    querySelectorAll: sel => (sel.includes('#taskList') ? controls : []),
    get activeElement() { return controls.includes(active) ? active : null; },
  },
  navigator: {}, console,
  localStorage: { getItem: () => JSON.stringify(tasks), setItem() {} },
});
vm.runInContext(script, ctx);
vm.runInContext(`filter=${JSON.stringify(filter)};renderTasks()`, ctx);
if (focus !== null) controls[focus].focus();
const handler = focus === null ? 'toggleTask(0)' : controls[focus].handler;
vm.runInContext(handler, ctx);
const now = controls.indexOf(active);
process.stdout.write(JSON.stringify(now < 0 ? null : [controls[now].tag, Math.floor(now / 2)]));
"""


def run(harness, page, *args):
    html = ROOT / "web-apps" / page / "index.html"
    proc = subprocess.run(
        [NODE, "-e", harness, str(html), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def etrack(count, focus, filter="all"):
    tasks = [{"text": f"Task {n}", "priority": "low", "done": False} for n in range(count)]
    return run(ETRACK, "etrack", {"tasks": tasks, "filter": filter, "focus": focus})


def test_minesweeper_keeps_the_focus_on_the_cell():
    flagged, opened, elsewhere = run(MINESWEEPER, "minesweeper")
    assert flagged == 40
    assert opened == 40
    assert elsewhere == -1  # a redraw does not take the focus from the rest of the page


# In a row, control 0 is the tick box and control 1 the delete button.
@pytest.mark.parametrize("focus, filter, expected", [
    (2, "all", ["input", 1]),       # tick the second of three: stay on it
    (3, "all", ["button", 1]),      # delete the second: the next one takes its place
    (5, "all", ["button", 1]),      # delete the last: go to the one before
    (4, "active", ["input", 1]),    # tick the last in "Active", where it disappears
    (None, "all", None),            # the focus was not in the list
])
def test_etrack_keeps_the_focus_in_the_list(focus, filter, expected):
    assert etrack(3, focus, filter) == expected


def test_etrack_with_the_only_task_deleted():
    assert etrack(1, 1) is None
