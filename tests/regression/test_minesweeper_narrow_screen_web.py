"""
Minesweeper web app: a board wider than the screen can be scrolled.

The Medium and Hard boards are wider than a phone. The page centres the board,
so without a width limit it sticks out on both sides, and a page cannot be
scrolled to what sticks out on the left. No browser runs here, so this checks
the two CSS rules that keep the board inside the page and make it scroll.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "minesweeper" / "index.html"


def rule(selector):
    css = HTML.read_text(encoding="utf-8").split("<style>")[1].split("</style>")[0]
    body = re.search(r"^" + re.escape(selector) + r"\{([^}]*)\}", css, re.M).group(1)
    return dict(part.split(":", 1) for part in body.split(";") if part)


def test_the_game_is_never_wider_than_the_page():
    assert rule(".game-wrap").get("max-width") == "100%"


def test_a_wide_board_scrolls_inside_the_game():
    board = rule("#board")
    assert board.get("max-width") == "100%"
    assert board.get("overflow-x") in ("auto", "scroll")
