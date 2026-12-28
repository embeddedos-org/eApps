"""
eChess web app: a move may not leave the mover's own king in check, and the
game reports check, checkmate and stalemate.

The inline script in web-apps/echess/index.html is run in Node with a minimal
DOM stub. Moves are made by clicking squares through clickSq(), the same way a
player clicks them; a few cases first place pieces on an empty board.
Squares are given in algebraic notation and turned into board indexes
(a8 = 0, h1 = 63). Castling and en passant are not implemented by the page
and are not tested here. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "echess" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, scenarioJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const { setup, moves } = JSON.parse(scenarioJson);

const els = {};
const el = id => (els[id] = els[id] || {
  id, textContent: '', innerHTML: '', appendChild() {},
});
const context = vm.createContext({
  document: {
    getElementById: el,
    createElement: () => ({ className: '', textContent: '', classList: { add() {} } }),
  },
  navigator: {}, console, Math,
});
vm.runInContext(script, context);
const get = expr => JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', context));
const sq = name => (8 - Number(name[1])) * 8 + (name.charCodeAt(0) - 97);
const name = i => String.fromCharCode(97 + (i % 8)) + (8 - Math.floor(i / 8));

if (setup) {
  // {pieces: {e1: 'wK', ...}, turn: 'w'}: an otherwise empty board.
  const b = Array(64).fill('');
  for (const [s, p] of Object.entries(setup.pieces)) b[sq(s)] = p;
  vm.runInContext('board=' + JSON.stringify(b) + ';turn=' + JSON.stringify(setup.turn), context);
}
const log = [];
for (const [from, to] of moves) {
  const before = get('moves');
  vm.runInContext(`clickSq(${sq(from)});clickSq(${sq(to)})`, context);
  log.push({ move: from + '-' + to, accepted: get('moves') === before + 1,
             status: String(el('statusBar').textContent) });
}
const legal = {}, pieces = {};
for (let i = 0; i < 64; i++) {
  const p = get('board')[i];
  if (p) {
    pieces[name(i)] = p;
    legal[name(i)] = vm.runInContext(`getLegal(${i})`, context).map(name).sort();
  }
}
process.stdout.write(JSON.stringify({
  log, legal, pieces, turn: get('turn'),
  status: String(el('statusBar').textContent),
  kings: get('board').filter(p => p && p[1] === 'K'),
}));
"""


def run(moves=(), setup=None):
    out = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps({"moves": list(moves), "setup": setup})],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(out.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

FOOLS_MATE = [["f2", "f3"], ["e7", "e5"], ["g2", "g4"], ["d8", "h4"]]


def test_opening_position_has_twenty_moves():
    r = run()
    white = {s: m for s, m in r["legal"].items() if s[1] in "12"}
    assert sum(len(m) for m in white.values()) == 20, r["legal"]
    assert r["status"] == "White to move", r


def test_fools_mate_is_reported_as_checkmate():
    r = run(FOOLS_MATE)
    assert all(m["accepted"] for m in r["log"]), r["log"]
    assert r["status"] == "Checkmate — Black wins", r["status"]
    white = {s: r["legal"][s] for s, p in r["pieces"].items() if p[0] == "w"}
    assert not any(white.values()), white


def test_no_move_after_checkmate_and_the_king_stays_on_the_board():
    # The moves from the issue: White plays a3 after the mate, then Black
    # takes the king with Qxe1.
    r = run(FOOLS_MATE + [["a2", "a3"], ["h4", "e1"]])
    assert [m["accepted"] for m in r["log"][4:]] == [False, False], r["log"]
    assert sorted(r["kings"]) == ["bK", "wK"], r
    assert r["status"] == "Checkmate — Black wins", r


def test_check_must_be_answered():
    # 1.e4 f5 2.Qh5+: only g7-g6 (block) answers the check; a7-a6 is refused.
    r = run([["e2", "e4"], ["f7", "f5"], ["d1", "h5"], ["a7", "a6"], ["g7", "g6"]])
    assert r["log"][2]["status"] == "Black to move — check", r["log"]
    assert [m["accepted"] for m in r["log"]] == [True, True, True, False, True], r["log"]


def test_king_cannot_step_into_check():
    setup = {"pieces": {"e1": "wK", "d8": "bR", "a8": "bK"}, "turn": "w"}
    r = run(setup=setup)
    assert r["legal"]["e1"] == ["e2", "f1", "f2"], r["legal"]


def test_pinned_piece_cannot_move():
    setup = {"pieces": {"e1": "wK", "e2": "wB", "e8": "bR", "a8": "bK"}, "turn": "w"}
    r = run(setup=setup)
    assert r["legal"]["e2"] == [], r["legal"]


def test_stalemate_is_reported():
    # Qc2-c7 leaves the black king on a8 with no legal move and not in check.
    setup = {"pieces": {"a8": "bK", "b6": "wK", "c2": "wQ"}, "turn": "w"}
    r = run([["c2", "c7"]], setup=setup)
    assert r["log"][0]["accepted"], r["log"]
    assert r["status"] == "Stalemate — draw", r["status"]
