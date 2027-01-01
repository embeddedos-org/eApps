"""
Marketplace page (index.html): no test figure without a test run behind it.

The page used to print typed-in figures ("1,058 tests passing") next to each
category and a green badge on every card, "tested" when the catalogue had
nothing to show. The inline script in index.html is run in Node with a minimal
DOM stub and a fetch() that serves a catalogue, and the rendered cards and
sections are checked. Skipped when Node.js is not installed.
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

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, catalogueJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const els = {};
const el = id => (els[id] = els[id] || {
  id, innerHTML: '', addEventListener() {}, querySelectorAll: () => [],
});
vm.runInContext(script, vm.createContext({
  document: { getElementById: el },
  fetch: async () => ({ json: async () => JSON.parse(catalogueJson) }),
  window: {}, console,
}));
setImmediate(() => process.stdout.write(el('app-sections').innerHTML));
"""

# "1,058 tests passing", "13 QEMU tests". The word "tested" alone is not matched: an app
# may be described as field-tested. The badge that said so is looked for by its class.
TEST_CLAIM = re.compile(r"\d[\d,]*\s+(?:QEMU\s+)?tests\b|tests? passing", re.IGNORECASE)
BADGE = "test-badge"

# The page's totals, outside the catalogue sections: they are typed in until #258 (issue #168).
KNOWN_TOTALS = (
    '<meta name="description"',
    '<span class="badge green">',
    '<div class="stat">',
    "<p>EoS Marketplace ",
)

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def render(catalogue):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(catalogue)],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_the_catalogue_sections_make_no_test_claim():
    page = render(json.loads(CATALOGUE.read_text(encoding="utf-8")))
    assert page.count('class="app-card"') > 0, "no app cards were rendered"
    assert page.count('class="category-section"') > 0, "no sections were rendered"
    assert TEST_CLAIM.findall(page) == []
    assert BADGE not in page


def test_the_rest_of_the_page_makes_no_new_test_claim():
    lines = HTML.read_text(encoding="utf-8").splitlines()
    claims = [line.strip() for line in lines if TEST_CLAIM.search(line) or BADGE in line]
    assert [c for c in claims if not c.startswith(KNOWN_TOTALS)] == []
    # one total per line, so that a second figure does not hide behind a known one
    assert [c for c in claims if len(TEST_CLAIM.findall(c)) > 1] == []


@pytest.mark.parametrize(
    "fields",
    [{}, {"test_label": "1058 tests", "test_status": "passing"}],
    ids=["no test data", "typed-in label"],
)
def test_a_card_shows_its_app_but_no_test_badge(fields):
    app = {"id": "p", "name": "Probe", "description": "d", "category": "native",
           "platform": ["linux"], **fields}
    page = render({"apps": [app]})
    assert "Probe" in page
    assert '<span class="platform-chip">Linux</span>' in page
    assert TEST_CLAIM.findall(page) == []
    assert BADGE not in page
    assert "tested" not in page.lower()


def test_a_description_may_say_tested():
    app = {"id": "p", "name": "Probe", "description": "Field-tested.", "category": "native",
           "platform": ["linux"]}
    page = render({"apps": [app]})
    assert "Field-tested." in page
    assert TEST_CLAIM.findall(page) == []
