"""
Marketplace page (index.html): every app in the catalogue gets a card.

The inline script in index.html is run in Node with a minimal DOM stub and a
fetch() that serves a catalogue, as tests/test_snake_web.py runs a web app.
The checks count the app cards the page renders under each filter, and compare
the filter pills with the catalogue's own category list, using the checked-in
data/apps.json and small catalogues. Skipped when Node.js is not installed.
"""

import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
HTML = ROOT / "index.html"
CATALOGUE = ROOT / "data" / "apps.json"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, catalogueJson, filtersJson] = process.argv.slice(1);  // node -e
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const catalogue = JSON.parse(catalogueJson);

const els = {};
const el = id => (els[id] = els[id] || {
  id, innerHTML: '', addEventListener() {}, querySelectorAll: () => [],
});
const ctx = vm.createContext({
  document: { getElementById: el },
  fetch: async () => ({ json: async () => catalogue }),
  window: {}, console,
});
vm.runInContext(script, ctx);
setImmediate(() => {
  const out = {};
  for (const cat of JSON.parse(filtersJson)) {
    vm.runInContext(`activeCategory=${JSON.stringify(cat)};renderAll()`, ctx);
    const page = el('app-sections').innerHTML;
    out[cat] = {
      cards: page.split('class="app-card"').length - 1,
      emptyBadges: page.split('category-test-badge">✓ </span>').length - 1,
    };
  }
  out.pills = el('filters').innerHTML;
  vm.runInContext("activeCategory='all';renderAll()", ctx);
  out.page = el('app-sections').innerHTML;
  process.stdout.write(JSON.stringify(out));
});
"""


def render(catalogue, filters):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(catalogue), json.dumps(filters)],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def test_all_apps_shows_every_app_in_the_catalogue():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    result = render(catalogue, ["all"])
    assert result["all"]["cards"] == len(catalogue["apps"])
    assert result["all"]["emptyBadges"] == 0


@pytest.mark.parametrize("category", ["extensions", "mobile"])
def test_category_filter_shows_its_apps_and_has_a_pill(category):
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    count = Counter(app["category"] for app in catalogue["apps"])[category]
    assert count > 0, f"no {category} apps in data/apps.json"
    result = render(catalogue, [category])
    assert result[category]["cards"] == count
    assert f'data-cat="{category}"' in result["pills"]
    assert f"({count})" in result["pills"]


def test_categories_are_named_and_ordered_by_the_catalogue():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    result = render(catalogue, ["all"])
    in_order = sorted(catalogue["categories"], key=lambda c: c["order"])
    ids = [c["id"] for c in in_order]
    assert re.findall(r'data-cat="([^"]*)"', result["pills"]) == ["all", *ids]
    for c in catalogue["categories"]:
        assert f'{c["name"]} <span' in result["pills"]
    used = {app["category"] for app in catalogue["apps"]}
    assert re.findall(r'category-name">([^<]*)<', result["page"]) == [
        c["name"] for c in in_order if c["id"] in used
    ]


def test_the_order_of_the_json_array_does_not_matter():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    before = render(catalogue, ["all"])["page"]
    catalogue["categories"].reverse()
    assert render(catalogue, ["all"])["page"] == before


def test_a_category_without_an_order_goes_last():
    """The page also has to work with a catalogue that CI has not checked."""
    app = {"name": "Probe", "description": "d", "platform": ["web"]}
    orders = {"a": 3, "b": None, "c": 1, "d": 2}
    catalogue = {
        "categories": [
            {"id": i, "name": i.upper(), "icon": "puzzle", **({"order": n} if n is not None else {})}
            for i, n in orders.items()
        ],
        "apps": [dict(app, id=i, category=i) for i in orders],
    }
    page = render(catalogue, ["all"])["page"]
    assert re.findall(r'category-name">([^<]*)<', page) == ["C", "D", "A", "B"]


def test_the_page_starts_with_health_and_the_native_apps():
    page = render(json.loads(CATALOGUE.read_text(encoding="utf-8")), ["all"])["page"]
    assert re.findall(r'category-name">([^<]*)<', page)[:2] == ["Health", "Embedded / Native"]


def test_every_category_has_an_icon_and_no_icon_name_is_printed():
    app = {"name": "Probe", "description": "d", "platform": ["web"]}
    icons = {"a": "puzzle", "b": "no-such-icon", "c": "\u2601\ufe0f", "d": None}
    catalogue = {
        "categories": [
            {"id": i, "name": i.upper(), "icon": icon, "order": n}
            for n, (i, icon) in enumerate(icons.items())
        ],
        "apps": [dict(app, id=i, category=i) for i in icons],
    }
    result = render(catalogue, ["all"])
    shown = ["\U0001f9e9", "\U0001f4e6", "\u2601\ufe0f", "\U0001f4e6"]
    assert re.findall(r'category-icon">([^<]*)<', result["page"]) == shown
    assert re.findall(r'app-icon-fallback"[^>]*>([^<]*)<', result["page"]) == shown
    # the checked-in catalogue uses no icon name the page cannot draw
    real = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    assert "\U0001f4e6" not in render(real, ["all"])["pills"]


def test_a_category_missing_from_the_list_is_still_shown():
    app = {"name": "Probe", "description": "d", "platform": ["web"]}
    catalogue = {
        "apps": [
            dict(app, id="a", category="native"),
            dict(app, id="b", category="not-a-known-category"),
        ]
    }
    result = render(catalogue, ["all"])
    assert result["all"]["cards"] == 2
    assert 'data-cat="not-a-known-category"' in result["pills"]
