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
  // Click the card that the page rendered, with its data-url read as a browser reads it.
  const entities = { amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'" };
  const url = el('app-sections').innerHTML.match(/class="app-card" data-url="([^"]*)"/)[1]
    .replace(/&(amp|lt|gt|quot|#39);/g, (_, name) => entities[name]);
  click({ dataset: { url } });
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
    """The page with one app, and what a click on its card opened."""
    return render_catalogue([{"id": "p", "name": "Probe", "description": "d",
                              "category": "native", "platform": ["linux"], **fields}])


def render_catalogue(apps):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps({"apps": apps})],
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
    page, _ = render(name=MARKUP, description=MARKUP, version=MARKUP, icon="i.svg",
                     test_label=MARKUP, platform=[MARKUP])
    # the same tags as for a plain app: nothing in the text became markup
    assert [tag for tag, _ in page.tags] == [tag for tag, _ in plain.tags]
    assert page.text["app-name"] == MARKUP
    assert page.text["app-desc"] == MARKUP
    assert page.text["app-version"] == "v" + MARKUP
    assert page.text["platform-chip"] == MARKUP
    assert page.text["test-badge passing"] == MARKUP
    icon = next(a for tag, a in page.tags if tag == "img")
    assert (icon["src"], icon["alt"]) == ("i.svg", MARKUP)


@pytest.mark.parametrize("icon, expected", [
    ("assets/icons/eoffice.svg", "assets/icons/eoffice.svg"),
    ("data:image/svg+xml,<svg/>", ""),
    ("//evil.example/x.png", ""),
    ("https://evil.example/x.png", ""),
    ("/\\evil.example/x.png", ""),
    (MARKUP, ""),
    (None, ""),
])
def test_an_icon_is_a_path_on_this_site(icon, expected):
    page, _ = render(icon=icon)
    assert next(a for tag, a in page.tags if tag == "img")["src"] == expected
    fallback = next(a for _, a in page.tags if a.get("class") == "app-icon-fallback")
    assert (fallback["style"] == "display:none") is bool(expected)


def test_every_icon_in_the_catalogue_is_kept():
    apps = json.loads((ROOT / "data" / "apps.json").read_text(encoding="utf-8"))["apps"]
    page, _ = render_catalogue(apps)
    shown = {(a["alt"], a["src"]) for tag, a in page.tags if tag == "img"}
    assert any(src for _, src in shown)
    # The page leaves out the apps of two categories (#114).
    hidden = ("extensions", "mobile")
    assert shown == {(app["name"], app.get("icon") or "") for app in apps
                     if app["category"] not in hidden}


@pytest.mark.parametrize("repo, expected", [
    ("https://example.org/it's?a=1&b=2", "https://example.org/it's?a=1&b=2"),
    ("javascript:alert(1)", DEFAULT_URL),
    ("HealthKey-Ulta", DEFAULT_URL),
    (None, DEFAULT_URL),
])
def test_a_card_and_a_click_on_it_use_the_same_checked_link(repo, expected):
    page, opened = render(repo=repo)
    assert card_url(page) == expected
    assert not any("onclick" in attrs for _, attrs in page.tags)
    # noopener: the opened site gets no handle to the marketplace page
    assert opened == [[expected, "_blank", "noopener"]]
