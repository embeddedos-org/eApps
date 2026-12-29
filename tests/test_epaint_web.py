"""
ePaint web app: resizing the window keeps the picture, a click with the pen or
eraser leaves a dot, and a drag released off the canvas ends there.

The inline script in web-apps/epaint/index.html is run in Node with a minimal
DOM stub. The canvas stub models the bitmap as the marks on it, each with the
box it occupies, and follows the four canvas rules these tests rely on:

* setting width or height clears the bitmap *and* resets the current path, so a
  stroke in progress is broken unless the page restarts it;
* a full-canvas fillRect repaints the page and wipes the marks;
* getImageData() copies the marks inside the requested rectangle;
* putImageData() replaces its destination rectangle and clips to the canvas, so
  a picture put back at the wrong origin, or content left outside the
  destination, is visible to a test;
* stroke() of a path whose segments are all zero-length draws nothing (Chrome
  paints no dot for it, even with round caps), and fill() of an arc paints a
  disc of that size.

Strokes are drawn with the page's own mouse handlers and resizes fire the
page's own resize listener, so a missing listener fails these tests too. A
mouse button released on the canvas reaches the canvas and then the window; one
released off the canvas reaches only the window.
Skipped when Node.js is not installed.

Limitation: a mark is modelled by its bounding box, so a partly covered mark
shrinks to the remaining box rather than to an exact pixel region. The page
only ever puts a picture back at the origin, where that is exact.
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

const box = (x, y, w, h) => {
  if (w < 0) { x += w; w = -w; }
  if (h < 0) { y += h; h = -h; }
  return { x, y, w: Math.max(w, 1), h: Math.max(h, 1) };
};
const intersect = (m, r) => {
  const ax = Math.max(m.x, r.x), ay = Math.max(m.y, r.y);
  const bx = Math.min(m.x + m.w, r.x + r.w), by = Math.min(m.y + m.h, r.y + r.h);
  return bx > ax && by > ay ? { tag: m.tag, x: ax, y: ay, w: bx - ax, h: by - ay } : null;
};
// What is left of mark `m` once rectangle `r` is painted over it.
const subtract = (m, r) => {
  if (!intersect(m, r)) return [m];
  const out = [];
  const push = (x, y, w, h) => { if (w > 0 && h > 0) out.push({ tag: m.tag, x, y, w, h }); };
  push(m.x, m.y, m.w, Math.min(m.y + m.h, r.y) - m.y);                      // above
  const low = Math.max(m.y, r.y + r.h);
  push(m.x, low, m.w, m.y + m.h - low);                                     // below
  const ty = Math.max(m.y, r.y), by = Math.min(m.y + m.h, r.y + r.h);
  if (by > ty) {
    push(m.x, ty, Math.min(m.x + m.w, r.x) - m.x, by - ty);                 // left
    const right = Math.max(m.x, r.x + r.w);
    push(right, ty, m.x + m.w - right, by - ty);                            // right
  }
  return out;
};

function run(steps) {
  const noop = () => {};
  let width = 300, height = 150;   // a canvas element's default size
  let page = 'transparent';        // the colour the whole canvas was last painted
  let marks = [];                  // what is drawn on top of it
  let path = [];                   // the current path, as points
  let circle = null;               // an arc waiting for stroke()

  const add = (tag, b) => marks.push({ tag, ...b });
  const ctx2d = {
    fillStyle: '#000000', strokeStyle: '#000000', lineWidth: 1, lineCap: 'butt',
    beginPath() { path = []; circle = null; },
    moveTo(x, y) { path = [[x, y]]; },
    lineTo(x, y) { path.push([x, y]); },
    arc(x, y, r) { circle = { x, y, r }; },
    fillRect(x, y, w, h) {
      if (x === 0 && y === 0 && w === width && h === height) { page = this.fillStyle; marks = []; }
      else { add(`fill ${this.fillStyle}`, box(x, y, w, h)); }
    },
    stroke() {
      if (circle) {
        add(`circle ${this.strokeStyle}`,
            box(circle.x - circle.r, circle.y - circle.r, 2 * circle.r, 2 * circle.r));
        return;
      }
      // A lineTo() on an empty path only starts a subpath; it draws nothing.
      for (let i = 1; i < path.length; i++) {
        if (path[i][0] === path[i - 1][0] && path[i][1] === path[i - 1][1]) continue;
        const [x1, y1] = path[i - 1], [x2, y2] = path[i];
        add(`stroke ${this.strokeStyle}`, box(x1, y1, x2 - x1, y2 - y1));
      }
    },
    fill() {
      if (circle) {
        add(`dot ${this.fillStyle}`,
            box(circle.x - circle.r, circle.y - circle.r, 2 * circle.r, 2 * circle.r));
      }
    },
    strokeRect(x, y, w, h) { add(`rect ${this.strokeStyle}`, box(x, y, w, h)); },
    getImageData(x, y, w, h) {
      const r = { x, y, w, h };
      const kept = marks.map(m => intersect(m, r)).filter(Boolean)
        .map(m => ({ ...m, x: m.x - x, y: m.y - y }));
      return { page, marks: kept, width: w, height: h };
    },
    putImageData(img, dx, dy) {
      const dest = { x: dx, y: dy, w: img.width, h: img.height };
      if (dx <= 0 && dy <= 0 && dx + img.width >= width && dy + img.height >= height) page = img.page;
      const under = marks.flatMap(m => subtract(m, dest));
      const over = img.marks.map(m => ({ ...m, x: m.x + dx, y: m.y + dy }))
        .map(m => intersect(m, { x: 0, y: 0, w: width, h: height })).filter(Boolean);
      marks = under.concat(over);
    },
  };
  const listeners = {};
  const on = (target) => (type, fn) => { (listeners[`${target}:${type}`] ||= []).push(fn); };
  const fire = (target, type, ev) => (listeners[`${target}:${type}`] || []).forEach(fn => fn(ev));
  const canvas = {
    offsetWidth: 600, offsetHeight: 400,
    get width() { return width; },
    set width(v) { width = v; marks = []; page = 'transparent'; path = []; circle = null; },
    get height() { return height; },
    set height(v) { height = v; marks = []; page = 'transparent'; path = []; circle = null; },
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

  const ev = (p) => ({ clientX: p[0], clientY: p[1], preventDefault: noop });
  for (const step of steps) {
    const [kind, a, b] = step;
    if (kind === 'tool') vm.runInContext(`tool=${JSON.stringify(a)}`, ctx);
    else if (kind === 'down') fire('canvas', 'mousedown', ev(a));
    else if (kind === 'move') fire('canvas', 'mousemove', ev(a));
    // The finger that left is in changedTouches only.
    else if (kind === 'touch') fire('canvas', 'touchstart', { touches: [ev(a)], changedTouches: [ev(a)], preventDefault: noop });
    else if (kind === 'touch-end') fire('canvas', 'touchend', { touches: [], changedTouches: [ev(a)], preventDefault: noop });
    // A mouseup on the canvas bubbles up to the window. One released off the
    // canvas (elsewhere on the page, or outside the browser window) reaches
    // the window but never the canvas.
    else if (kind === 'up') { fire('canvas', 'mouseup', ev(a)); fire('window', 'mouseup', ev(a)); }
    else if (kind === 'up-off-canvas') fire('window', 'mouseup', ev(a));
    else if (kind === 'drag') {
      fire('canvas', 'mousedown', ev(a));
      fire('canvas', 'mousemove', ev(b));
      fire('canvas', 'mouseup', ev(b));
      fire('window', 'mouseup', ev(b));
    } else if (kind === 'resize') {
      canvas.offsetWidth = a; canvas.offsetHeight = b;
      fire('window', 'resize', {});
    } else if (kind === 'clear') fire('clearCanvas', 'click', {});
  }
  return {
    page,
    marks: marks.map(m => `${m.tag} box=${m.x},${m.y},${m.w}x${m.h}`),
    width, height,
    offsetWidth: canvas.offsetWidth, offsetHeight: canvas.offsetHeight,
  };
}

process.stdout.write(JSON.stringify(cases.map(run)));
"""

# Each case: the steps, then the marks expected on the white page afterwards.
# The canvas starts at 600x400.
CASES = {
    "pen stroke survives a resize": (
        [["drag", [10, 10], [50, 60]], ["resize", 800, 500]],
        ["stroke #ff0000 box=10,10,40x50"],
    ),
    "rectangle survives a resize": (
        [["tool", "rect"], ["drag", [20, 20], [120, 90]], ["resize", 800, 500]],
        ["rect #ff0000 box=20,20,100x70"],
    ),
    "picture survives two resizes": (
        [["drag", [10, 10], [50, 60]], ["resize", 700, 450], ["resize", 800, 500]],
        ["stroke #ff0000 box=10,10,40x50"],
    ),
    "drawing after a resize adds to the picture": (
        [
            ["drag", [10, 10], [50, 60]],
            ["resize", 800, 500],
            ["tool", "eraser"],
            ["drag", [10, 10], [20, 20]],
        ],
        ["stroke #ff0000 box=10,10,40x50", "stroke white box=10,10,10x10"],
    ),
    # The picture is put back at the top left, not at some offset into the canvas.
    "the picture comes back at the same place": (
        [["drag", [300, 200], [320, 220]], ["resize", 800, 500]],
        ["stroke #ff0000 box=300,200,20x20"],
    ),
    # A smaller window crops the picture, and growing again does not undo that.
    "a smaller window crops, and growing does not bring it back": (
        [["drag", [10, 10], [500, 300]], ["resize", 200, 500], ["resize", 800, 500]],
        ["stroke #ff0000 box=10,10,190x290"],
    ),
    # A window can be resized to nothing (a hidden tab, a collapsed layout).
    "a resize to nothing keeps the picture until it can be shown": (
        [["drag", [10, 10], [50, 60]], ["resize", 0, 0], ["resize", 800, 500]],
        ["stroke #ff0000 box=10,10,40x50"],
    ),
    # Sizing the canvas resets the path too, so a stroke in progress must restart.
    "a pen stroke continues across a resize": (
        [
            ["down", [10, 10]],
            ["move", [50, 60]],
            ["resize", 800, 500],
            ["move", [100, 120]],
            ["up", [100, 120]],
        ],
        ["stroke #ff0000 box=10,10,40x50", "stroke #ff0000 box=50,60,50x60"],
    ),
    # A shape is previewed over a snapshot; a resize must not bake the preview in.
    "a shape preview is not baked in by a resize": (
        [
            ["tool", "rect"],
            ["down", [20, 20]],
            ["move", [200, 180]],
            ["resize", 800, 500],
            ["move", [700, 300]],
            ["move", [100, 90]],
            ["up", [100, 90]],
        ],
        ["rect #ff0000 box=20,20,80x70"],
    ),
    # A drag can end with no further pointer move, so the resize is the last
    # chance to put the shape back on the refreshed snapshot.
    "a shape released right after a resize is kept": (
        [
            ["tool", "rect"],
            ["down", [20, 20]],
            ["move", [200, 180]],
            ["resize", 800, 500],
            ["up", [200, 180]],
        ],
        ["rect #ff0000 box=20,20,180x160"],
    ),
    # Clear while the canvas is zero-sized only fills a zero-sized bitmap.
    "clearing while the window is collapsed sticks": (
        [["drag", [10, 10], [50, 60]], ["resize", 0, 0], ["clear"], ["resize", 800, 500]],
        [],
    ),
    # A click with no move leaves a dot of the brush size (4) on the spot.
    "a pen click leaves a dot": (
        [["down", [30, 40]], ["up", [30, 40]]],
        ["dot #ff0000 box=28,38,4x4"],
    ),
    "an eraser click leaves a white dot": (
        [["drag", [10, 10], [50, 60]], ["tool", "eraser"], ["down", [30, 40]], ["up", [30, 40]]],
        ["stroke #ff0000 box=10,10,40x50", "dot white box=28,38,4x4"],
    ),
    "a click during a resize still leaves its dot": (
        [["down", [30, 40]], ["resize", 800, 500], ["up", [30, 40]]],
        ["dot #ff0000 box=28,38,4x4"],
    ),
    # A hand that is not perfectly still moves a fraction of a pixel.
    "a click that wobbles less than a pixel leaves a dot": (
        [["down", [30, 40]], ["move", [30.5, 40.5]], ["up", [30.5, 40.5]]],
        ["stroke #ff0000 box=30,40,1x1", "dot #ff0000 box=28,38,4x4"],
    ),
    "a short stroke gets no dot": (
        [["down", [30, 40]], ["move", [32, 40]], ["up", [32, 40]]],
        ["stroke #ff0000 box=30,40,2x1"],
    ),
    # Off the canvas there are no move events, so only the release shows the drag.
    "a quick drag off the canvas is not a click": (
        [["down", [599, 40]], ["up-off-canvas", [700, 40]]],
        [],
    ),
    "a click at the edge released a pixel off the canvas leaves a dot": (
        [["down", [599.5, 40]], ["up-off-canvas", [600.2, 40]]],
        ["dot #ff0000 box=597.5,38,4x4"],
    ),
    "a tap leaves a dot": (
        [["touch", [30, 40]], ["touch-end", [30, 40]]],
        ["dot #ff0000 box=28,38,4x4"],
    ),
    "a touch that ends away from its start leaves no dot": (
        [["touch", [599, 40]], ["touch-end", [700, 40]]],
        [],
    ),
    "a click with a shape tool draws nothing": (
        [["tool", "rect"], ["down", [30, 40]], ["up", [30, 40]]],
        [],
    ),
    "a release with no press draws nothing": ([["up", [30, 40]]], []),
    # A drag released off the canvas has ended: moving the pointer back over the
    # canvas with no button held must not go on drawing.
    "a pen stroke released off the canvas stops there": (
        [
            ["down", [10, 10]],
            ["move", [50, 60]],
            ["up-off-canvas", [700, 60]],
            ["move", [100, 120]],
            ["move", [150, 130]],
        ],
        ["stroke #ff0000 box=10,10,40x50"],
    ),
    "a shape released off the canvas keeps its last size": (
        [
            ["tool", "rect"],
            ["down", [20, 20]],
            ["move", [200, 180]],
            ["up-off-canvas", [700, 180]],
            ["move", [100, 90]],
        ],
        ["rect #ff0000 box=20,20,180x160"],
    ),
    "drawing again after a release off the canvas starts a new stroke": (
        [
            ["down", [10, 10]],
            ["move", [50, 60]],
            ["up-off-canvas", [700, 60]],
            ["move", [300, 300]],
            ["drag", [100, 100], [120, 130]],
        ],
        ["stroke #ff0000 box=10,10,40x50", "stroke #ff0000 box=100,100,20x30"],
    ),
    # unchanged behaviour
    "new page is blank": ([], []),
    "stroke without a resize": (
        [["drag", [10, 10], [50, 60]]],
        ["stroke #ff0000 box=10,10,40x50"],
    ),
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
    got = results[name]
    assert got["page"] == "white", got
    assert got["marks"] == expected


@pytest.mark.parametrize("name", list(CASES))
def test_the_canvas_follows_the_window(results, name):
    """The page must size the canvas to the element on load and on every resize."""
    got = results[name]
    assert (got["width"], got["height"]) == (got["offsetWidth"], got["offsetHeight"]), got
