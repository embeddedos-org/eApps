"""
Marketplace page (index.html): the search box finds apps by their tags.

The box says "Search apps, tags, platforms…", so a query that matches one of
an app's tags must show that app. The inline script in index.html is run in
Node with a minimal DOM stub and a fetch() that serves a catalogue; each query
is applied the way the search box's input listener applies it (set
searchQuery, then renderAll()) and the rendered app names are read back.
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
  const out = {};
  for (const q of JSON.parse(queriesJson)) {
    vm.runInContext(`searchQuery=${JSON.stringify(q)};renderAll()`, ctx);
    out[q] = el('app-sections').innerHTML;
  }
  process.stdout.write(JSON.stringify(out));
});
"""

NAME_RE = re.compile(r'<div class="app-name">(.*?)</div>')

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def shown(catalogue, queries):
    """Map each query to the list of app names the page renders for it."""
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(catalogue),
         json.dumps(queries)],
        check=False, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    pages = json.loads(proc.stdout)
    return {q: NAME_RE.findall(page) for q, page in pages.items()}


def test_search_matches_a_tag_found_nowhere_else():
    app = {"category": "native", "platform": ["linux"]}
    catalogue = {"apps": [
        dict(app, id="a", name="Alpha", description="first app",
             tags=["zebra"]),
        dict(app, id="b", name="Beta", description="second app",
             tags=["other"]),
        dict(app, id="c", name="Gamma", description="third app"),
    ]}
    result = shown(catalogue, ["zebra", "ZEB"])
    assert result["zebra"] == ["Alpha"]
    assert result["ZEB"] == ["Alpha"], "tag search must ignore case"


def test_every_shown_app_is_found_by_each_of_its_tags():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    visible = set(shown(catalogue, [""])[""])
    tagged = [a for a in catalogue["apps"]
              if a["name"] in visible and a.get("tags")]
    assert tagged, "no tagged app is shown on the page"
    queries = sorted({t for a in tagged for t in a["tags"]})
    result = shown(catalogue, queries)
    missing = [(a["name"], t) for a in tagged for t in a["tags"]
               if a["name"] not in result[t]]
    assert not missing, f"apps not found by their own tag: {missing[:10]}"
