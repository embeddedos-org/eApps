"""
eNote and eChess web apps: notes and squares can be used from the keyboard.

A browser gives the focus, Enter and Space only to controls such as <button>.
The inline script of each page is run in Node with a minimal DOM stub that
tracks the focused element. Skipped when Node.js is not installed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

ENOTE = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const [count, focus, action] = JSON.parse(args[0]);

let active = null, buttons = [], html = '';
const list = {
  set innerHTML(value) {
    html = value;
    buttons = [...value.matchAll(/<button\b/g)].map(() => ({ focus() { active = this; } }));
  },
};
const els = {};
const ctx = vm.createContext({
  document: {
    getElementById: id => (id === 'notesList' ? list
      : (els[id] = els[id] || { value: '', addEventListener() {} })),
    querySelectorAll: () => buttons,
    get activeElement() { return buttons.includes(active) ? active : null; },
  },
  navigator: {}, console, confirm: () => true,
  localStorage: {
    getItem: () => JSON.stringify(Array.from({ length: count }, (_, i) => ({ title: 'N' + i, body: '' }))),
    setItem() {},
  },
});
vm.runInContext(script, ctx);
if (focus !== null) buttons[focus].focus();
if (action) vm.runInContext(action, ctx);
process.stdout.write(JSON.stringify({ html, focus: buttons.indexOf(active) }));
"""

ECHESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];

let active = null;
const els = {};
const make = tag => ({
  tag, textContent: '', classList: { add() {} }, focus() { active = this; },
});
const board = make('div');
board.children = [];
board.appendChild = c => board.children.push(c);
Object.defineProperty(board, 'innerHTML', { set() { board.children = []; } });
const ctx = vm.createContext({
  document: {
    getElementById: id => (id === 'board' ? board : (els[id] = els[id] || make('span'))),
    createElement: make,
    get activeElement() { return board.children.includes(active) ? active : null; },
  },
  navigator: {}, console,
});
vm.runInContext(script, ctx);
const names = () => board.children.map(c => c.ariaLabel || null);
const out = { tags: [...new Set(board.children.map(c => c.tag))], start: names() };
board.children[52].focus();
board.children[52].onclick();                 // e2
out.selected = names();
out.focusSelected = board.children.indexOf(active);
board.children[36].focus();
board.children[36].onclick();                 // e4
out.moved = names();
out.focusMoved = board.children.indexOf(active);
process.stdout.write(JSON.stringify(out));
"""


def run(harness, page, *args):
    html = ROOT / "web-apps" / page / "index.html"
    proc = subprocess.run(
        [NODE, "-e", harness, str(html), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_enote_title_is_a_button_that_opens_the_note():
    html = run(ENOTE, "enote", [2, None, None])["html"]
    cards = html.split('<div class="note-card ')[1:]
    assert len(cards) == 2
    for n, card in enumerate(cards):
        # The title has no handler of its own, so its click reaches the card's.
        assert re.search(rf'onclick="loadNote\({n}\)"', card)
        title = re.search(r'<button class="note-card-title"([^>]*)>N(\d)</button>', card)
        assert title and title.group(2) == str(n)
        assert "stopPropagation" not in title.group(1)


# In a card, button 0 is the title and button 1 deletes the note.
@pytest.mark.parametrize("focus, action, expected", [
    (2, "loadNote(1)", 2),
    (1, "deleteNote(0)", 1),
    (5, "deleteNote(2)", 3),
    (None, "loadNote(1)", -1),
])
def test_enote_keeps_the_focus_in_the_list(focus, action, expected):
    assert run(ENOTE, "enote", [3, focus, action])["focus"] == expected


def test_echess_squares_are_buttons_with_names():
    out = run(ECHESS, "echess")
    assert out["tags"] == ["button"]
    assert len(set(out["start"])) == 64
    assert out["start"][0] == "a8, black rook"
    assert out["start"][36] == "e4, empty"
    assert out["start"][60] == "e1, white king"


def test_echess_names_follow_the_game_and_the_focus_stays():
    out = run(ECHESS, "echess")
    assert out["selected"][52] == "e2, white pawn, selected"
    assert out["selected"][36] == "e4, empty, can move here"
    assert out["moved"][36] == "e4, white pawn"
    assert out["moved"][52] == "e2, empty"
    assert (out["focusSelected"], out["focusMoved"]) == (52, 36)
