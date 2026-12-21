"""
Marketplace page (index.html): an app with no description.

The catalogue schema does not require ``description``, so the page must cope
without one: the card must not print "undefined", and a search must not
throw. The inline script in index.html is run in Node with a minimal DOM stub
and a fetch() that serves a catalogue; each query is applied the way the
search box's input listener applies it (set searchQuery, then renderAll()).
Skipped when Node.js is not installed.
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
const [htmlPath, catalogueJson, queriesJson] = process.argv.slice(1);  // node -e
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
  const out = { first: el('app-sections').innerHTML, queries: {} };
  for (const q of JSON.parse(queriesJson)) {
    let page = null, error = null;
    try {
      vm.runInContext(`searchQuery=${JSON.stringify(q)};renderAll()`, ctx);
      page = el('app-sections').innerHTML;
    } catch (e) {
      error = String(e);
    }
    out.queries[q] = { page, error };
  }
  process.stdout.write(JSON.stringify(out));
});
"""

NAME_RE = re.compile(r'<div class="app-name">(.*?)</div>')

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def render(catalogue, queries):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(catalogue),
         json.dumps(queries)],
        check=False, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def catalogue_without_first_description():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    app = next(a for a in catalogue["apps"] if a["category"] == "native")
    del app["description"]
    return catalogue, app


def test_card_without_description_does_not_show_undefined():
    catalogue, app = catalogue_without_first_description()
    out = render(catalogue, [])
    assert app["name"] in NAME_RE.findall(out["first"]), \
        "the app without a description was not shown"
    assert "undefined" not in out["first"]


def test_search_works_when_an_app_has_no_description():
    catalogue, app = catalogue_without_first_description()
    # A query that does not match the name, so the description is consulted
    # for this app before its platforms are.
    query = app["platform"][0]
    assert query not in app["name"].lower()
    out = render(catalogue, [query])
    result = out["queries"][query]
    assert result["error"] is None, f"search threw: {result['error']}"
    assert app["name"] in NAME_RE.findall(result["page"])
