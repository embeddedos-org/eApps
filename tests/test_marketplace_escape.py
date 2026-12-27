"""
Marketplace page (index.html): catalogue text is shown as text.

The inline script in index.html is run in Node with a minimal DOM stub and a
fetch() that serves a catalogue with one app whose fields hold quotes and
markup. The rendered card is parsed with Python's html.parser, as a browser
would read it, and a click on it goes through the page's own listener.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
HTML = ROOT / "index.html"
NODE = shutil.which("node")
DEFAULT_URL = "https://github.com/embeddedos-org/eApps"

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, catalogueJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const els = {};
const el = id => (els[id] = els[id] || {
  id, innerHTML: '', clicks: [], querySelectorAll: () => [],
  addEventListener(type, fn) { if (type === 'click') this.clicks.push(fn); },
});
const opened = [];
vm.runInContext(script, vm.createContext({
  document: { getElementById: el },
  fetch: async () => ({ json: async () => JSON.parse(catalogueJson) }),
  window: { open: (...args) => opened.push(args) }, console,
}));
setImmediate(() => {
  const click = card => el('app-sections').clicks.forEach(
    fn => fn({ target: { closest: () => card } }));
  click({ dataset: { url: 'https://example.org/app' } });
  click(null);  // a click between the cards
  process.stdout.write(JSON.stringify({ page: el('app-sections').innerHTML, opened }));
});
"""

MARKUP = "\"><img src=x onerror=alert(1)> it's <b>bold</b> & 'more'"


class Page(HTMLParser):
    """The tags of a page with their attributes, and its text per class."""

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.tags, self.text, self.open = [], {}, []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag != "img":
            self.open.append(attrs.get("class"))

    def handle_endtag(self, tag):
        self.open.pop()

    def handle_data(self, data):
        if self.open:
            self.text[self.open[-1]] = self.text.get(self.open[-1], "") + data


def render(**fields):
    app = {"id": "p", "name": "Probe", "description": "d", "category": "native",
           "platform": ["linux"], **fields}
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps({"apps": [app]})],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    return Page(out["page"]), out["opened"]


def card_url(page):
    return next(a for _, a in page.tags if a.get("class") == "app-card").get("data-url")


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def test_markup_in_the_catalogue_is_shown_as_text():
    plain, _ = render(icon="i.svg", version="1", test_label="1 test")
    page, _ = render(name=MARKUP, description=MARKUP, version=MARKUP, icon=MARKUP,
                     test_label=MARKUP, platform=[MARKUP])
    # the same tags as for a plain app: nothing in the text became markup
    assert [tag for tag, _ in page.tags] == [tag for tag, _ in plain.tags]
    assert page.text["app-name"] == MARKUP
    assert page.text["app-desc"] == MARKUP
    assert page.text["app-version"] == "v" + MARKUP
    assert page.text["platform-chip"] == MARKUP
    icon = next(a for tag, a in page.tags if tag == "img")
    assert (icon["src"], icon["alt"]) == (MARKUP, MARKUP)


@pytest.mark.parametrize("repo, expected", [
    ("https://example.org/it's?a=1&b=2", "https://example.org/it's?a=1&b=2"),
    ("javascript:alert(1)", DEFAULT_URL),
    ("HealthKey-Ulta", DEFAULT_URL),
    (None, DEFAULT_URL),
])
def test_card_link(repo, expected):
    page, _ = render(repo=repo)
    assert card_url(page) == expected
    assert not any("onclick" in attrs for _, attrs in page.tags)


def test_click_on_a_card_opens_its_link():
    _, opened = render()
    assert opened == [["https://example.org/app", "_blank"]]
