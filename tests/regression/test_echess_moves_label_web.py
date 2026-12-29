"""eChess web app: the move counter is labelled as moves, not as a score."""

import re
from pathlib import Path

HTML = Path(__file__).resolve().parent.parent.parent / "web-apps" / "echess" / "index.html"


def test_the_move_counter_says_moves():
    html = HTML.read_text(encoding="utf-8")
    label = re.search(r'<span>([^<]*)<b id="moveCount">', html).group(1)
    assert label.strip() == "Moves:"
    # The element shows the number of moves and nothing else.
    written = re.findall(r"getElementById\('moveCount'\)\.textContent=(\w+)", html)
    assert written and set(written) <= {"0", "moves"}
