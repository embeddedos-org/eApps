"""
ePaint web app: resizing the window keeps the picture.

The inline script in web-apps/epaint/index.html is run in Node with a minimal
DOM stub. The canvas stub follows the one canvas rule this test relies on:
setting its width or height clears the bitmap. The bitmap is modelled as the
list of drawing operations on it; getImageData() copies that list and
putImageData() puts a copy back. Strokes are drawn with the page's own mouse
handlers, and window resizes fire the page's own resize listener.
Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "epaint" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const cases = JSON.parse(casesJson);

function run(steps) {
  const noop = () => {};
  let bitmap = [];
  let width = 300, height = 150;  // a canvas element's default size
  const ctx2d = {
    fillStyle: '#000000', strokeStyle: '#000000', lineWidth: 1, lineCap: 'butt',
    beginPath: noop, moveTo: noop, lineTo: noop, arc: noop,
    fillRect(x, y, w, h) { bitmap.push(`fill ${this.fillStyle} ${x},${y},${w},${h}`); },
    stroke() { bitmap.push(`stroke ${this.strokeStyle}`); },
    strokeRect(x, y, w, h) { bitmap.push(`rect ${this.strokeStyle} ${x},${y},${w},${h}`); },
    getImageData: (x, y, w, h) => ({ ops: bitmap.slice(), width: w, height: h }),
    putImageData: (img) => { bitmap = img.ops.slice(); },
  };
  const listeners = {};
  const on = (target) => (type, fn) => { (listeners[`${target}:${type}`] ||= []).push(fn); };
  const fire = (target, type, ev) => (listeners[`${target}:${type}`] || []).forEach(fn => fn(ev));
  const canvas = {
    offsetWidth: 600, offsetHeight: 400,
    get width() { return width; },
    set width(v) { width = v; bitmap = []; },
    get height() { return height; },
    set height(v) { height = v; bitmap = []; },
    getContext: () => ctx2d,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    addEventListener: on('canvas'),
    toDataURL: () => '',
  };
  const inputs = { colorPicker: { value: '#ff0000' }, sizeSlider: { value: '4' } };
  const el = id => (id === 'paintCanvas' ? canvas
    : inputs[id] || { addEventListener: on(id), value: '' });
  const document = {
    getElementById: el,
    querySelectorAll: () => [],
    createElement: () => ({ click: noop }),
  };
  const window = { addEventListener: on('window') };
  const ctx = vm.createContext({ document, window, navigator: {}, console, Math });
  vm.runInContext(script, ctx);
  for (const step of steps) {
    const [kind, a, b, c] = step;
    if (kind === 'tool') vm.runInContext(`tool=${JSON.stringify(a)}`, ctx);
    else if (kind === 'drag') {
      const ev = (x, y) => ({ clientX: x, clientY: y, preventDefault: noop });
      fire('canvas', 'mousedown', ev(a[0], a[1]));
      fire('canvas', 'mousemove', ev(b[0], b[1]));
      fire('canvas', 'mouseup', ev(b[0], b[1]));
    } else if (kind === 'resize') {
      canvas.offsetWidth = a; canvas.offsetHeight = b;
      fire('window', 'resize', {});
    } else if (kind === 'clear') fire('clearCanvas', 'click', {});
  }
  return { bitmap, width, height };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

# Each case: the steps, then the marks expected on the white page afterwards
# (what was drawn after the last full white fill, in drawing order).
CASES = {
    "pen stroke survives a resize": (
        [["drag", [10, 10], [50, 60]], ["resize", 800, 500]],
        ["stroke #ff0000"],
    ),
    "rectangle survives a resize": (
        [["tool", "rect"], ["drag", [20, 20], [120, 90]], ["resize", 800, 500]],
        ["rect #ff0000 20,20,100,70"],
    ),
    "picture survives two resizes": (
        [["drag", [10, 10], [50, 60]], ["resize", 700, 450], ["resize", 800, 500]],
        ["stroke #ff0000"],
    ),
    "drawing after a resize adds to the picture": (
        [
            ["drag", [10, 10], [50, 60]],
            ["resize", 800, 500],
            ["tool", "eraser"],
            ["drag", [10, 10], [20, 20]],
        ],
        ["stroke #ff0000", "stroke white"],
    ),
    # unchanged behaviour
    "new page is blank": ([], []),
    "stroke without a resize": ([["drag", [10, 10], [50, 60]]], ["stroke #ff0000"]),
    "cleared picture stays cleared": (
        [["drag", [10, 10], [50, 60]], ["clear"], ["resize", 800, 500]],
        [],
    ),
}


def run_cases():
    payload = [steps for steps, _ in CASES.values()]
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(CASES, json.loads(proc.stdout)))


pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


@pytest.fixture(scope="module")
def results():
    return run_cases()


@pytest.mark.parametrize("name", list(CASES))
def test_resize_keeps_the_picture(results, name):
    _, expected = CASES[name]
    bitmap = results[name]["bitmap"]
    assert bitmap and bitmap[0].startswith("fill white 0,0,"), bitmap
    last_page = max(
        i for i, op in enumerate(bitmap) if op.startswith("fill white 0,0,")
    )
    assert bitmap[last_page + 1 :] == expected
