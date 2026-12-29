"""
ePaint web app: the canvas gets smaller with the window and keeps the picture.

In the page the canvas is a flex item, and a browser never lays such an item out
shorter than the canvas bitmap. The stub does the same.

The inline script of the page is run in Node with a minimal DOM stub.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
HTML = ROOT / "web-apps" / "epaint" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, ...args] = process.argv.slice(1);  // node -e: argv[0] is node
const script = fs.readFileSync(htmlPath, 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const heights = JSON.parse(args[0]);

let room = heights[0], bitmap = [300, 150], picture = null, onresize;
const canvas = {
  // Setting either size clears the bitmap.
  get width() { return bitmap[0]; }, set width(v) { bitmap[0] = v; picture = null; },
  get height() { return bitmap[1]; }, set height(v) { bitmap[1] = v; picture = null; },
  get offsetWidth() { return 700; },
  get offsetHeight() { return Math.max(room, bitmap[1]); },
  getContext: () => ctx2d, addEventListener() {},
};
const ctx2d = {
  fillRect() { picture = 'blank'; },
  getImageData: () => ({ picture }), putImageData(d) { picture = d.picture; },
};
const ctx = vm.createContext({
  document: {
    getElementById: id => (id === 'paintCanvas' ? canvas : { addEventListener() {} }),
    querySelectorAll: () => [],
  },
  window: { addEventListener(type, fn) { if (type === 'resize') onresize = fn; } },
  navigator: {}, console,
});
vm.runInContext(script, ctx);
picture = 'drawing';
const out = [];
for (const h of heights) { room = h; onresize(); out.push([bitmap[0], bitmap[1], picture]); }
process.stdout.write(JSON.stringify(out));
"""


def run(*args):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), *(json.dumps(a) for a in args)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_the_canvas_follows_the_window_both_ways():
    out = run([641, 341, 741, 100])
    assert [h for _, h, _ in out] == [641, 341, 741, 100]
    assert {w for w, _, _ in out} == {700}


def test_the_picture_is_kept():
    assert {p for _, _, p in run([641, 341, 741])} == {"drawing"}
