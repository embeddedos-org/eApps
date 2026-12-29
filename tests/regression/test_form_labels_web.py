"""
Web apps and extension popups: every form field has a name.

A field needs a <label> around it, an aria-label, a title or a placeholder, or a
screen reader can only say what kind of field it is.
"""

from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
PAGES = sorted([*ROOT.glob("web-apps/*/index.html"),
                *ROOT.glob("browser-extensions/*/popup/popup.html")])


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_label = 0
        self.unnamed = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "label":
            self.in_label += 1
        if tag in ("input", "select", "textarea") and attrs.get("type") != "hidden":
            named = any(attrs.get(a) for a in ("aria-label", "title", "placeholder"))
            if not named and not self.in_label:
                self.unnamed.append(attrs.get("id") or tag)

    def handle_endtag(self, tag):
        if tag == "label":
            self.in_label -= 1


def test_there_are_pages_to_check():
    assert len(PAGES) > 40


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_every_field_has_a_name(page):
    fields = Fields()
    fields.feed(page.read_text(encoding="utf-8"))
    assert fields.unnamed == []
