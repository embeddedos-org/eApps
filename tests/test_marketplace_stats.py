"""
Marketplace page (index.html): the header, stats bar and footer counts come
from the catalogue the page loads, not from numbers typed into the markup.

The inline script in index.html is run in Node with a minimal DOM stub and a
fetch() that serves a catalogue; the text the script writes into each count
element is read back. The markup itself is checked for the count elements
and for counts typed into the page, including the meta description.
Skipped (the Node cases) when Node.js is not installed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
HTML = ROOT / "index.html"
CATALOGUE = ROOT / "data" / "apps.json"
NODE = shutil.which("node")

APP_IDS = ["stat-apps", "badge-apps", "footer-apps"]
TEST_IDS = ["stat-tests", "badge-tests", "footer-tests"]
CATEGORY_IDS = ["stat-categories"]

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, catalogueJson, idsJson] = process.argv.slice(1);  // node -e
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const catalogue = JSON.parse(catalogueJson);

const els = {};
const el = id => (els[id] = els[id] || {
  id, innerHTML: '', textContent: null, addEventListener() {},
  querySelectorAll: () => [],
});
const ctx = vm.createContext({
  document: { getElementById: el },
  fetch: async () => ({ json: async () => catalogue }),
  window: {}, console,
});
vm.runInContext(script, ctx);
setImmediate(() => {
  const out = {};
  for (const id of JSON.parse(idsJson)) out[id] = el(id).textContent;
  process.stdout.write(JSON.stringify(out));
});
"""


def counts(catalogue):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(catalogue),
         json.dumps(APP_IDS + TEST_IDS + CATEGORY_IDS)],
        check=False, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def expect(ids, value):
    return {i: value for i in ids}


def test_markup_has_an_element_for_every_count():
    markup = HTML.read_text(encoding="utf-8")
    for element_id in APP_IDS + TEST_IDS + CATEGORY_IDS:
        assert f'id="{element_id}"' in markup, f"no #{element_id} in index.html"


def test_markup_does_not_type_in_counts():
    markup = HTML.read_text(encoding="utf-8")
    meta = re.search(r'<meta name="description" content="([^"]*)"', markup)
    assert meta, "index.html has no meta description"
    assert not re.search(r"\d", meta.group(1)), \
        f"meta description states counts that go stale: {meta.group(1)!r}"
    static = re.findall(r'<div class="stat-value"[^>]*>([^<]*)</div>'
                        r'<div class="stat-label">'
                        r'(Total Apps|Tests Passing|Categories)</div>', markup)
    assert static and all(not re.search(r"\d", v) for v, _ in static), static


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_counts_match_the_checked_in_catalogue():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    out = counts(catalogue)
    tests = f"{catalogue['meta']['total_tests']:,}"
    assert out == {**expect(APP_IDS, str(len(catalogue["apps"]))),
                   **expect(TEST_IDS, tests),
                   **expect(CATEGORY_IDS, str(len(catalogue["categories"])))}


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_counts_follow_a_different_catalogue():
    app = {"category": "native", "description": "d", "platform": ["web"]}
    catalogue = {
        "meta": {"total_apps": 3, "total_tests": 1234567, "version": "1.0.0"},
        "categories": [{"id": "native", "name": "N"}, {"id": "x", "name": "X"}],
        "apps": [dict(app, id=f"a{i}", name=f"A{i}") for i in range(3)],
    }
    out = counts(catalogue)
    assert out == {**expect(APP_IDS, "3"), **expect(TEST_IDS, "1,234,567"),
                   **expect(CATEGORY_IDS, "2")}


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
def test_missing_test_total_is_not_shown_as_a_number():
    catalogue = {"categories": [], "apps": []}
    out = counts(catalogue)
    assert out == {**expect(APP_IDS, "0"), **expect(TEST_IDS, "—"),
                   **expect(CATEGORY_IDS, "0")}
