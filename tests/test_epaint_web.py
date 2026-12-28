"""
ePaint web app: resizing the window keeps the picture.

The inline script in web-apps/epaint/index.html is run in Node with a minimal
DOM stub. The canvas stub models the bitmap as the marks on it, each with the
box it occupies, and follows the four canvas rules these tests rely on:

* setting width or height clears the bitmap *and* resets the current path, so a
  stroke in progress is broken unless the page restarts it;
* a full-canvas fillRect repaints the page and wipes the marks;
* getImageData() copies the marks inside the requested rectangle;
* putImageData() replaces its destination rectangle and clips to the canvas, so
  a picture put back at the wrong origin, or content left outside the
  destination, is visible to a test.

Strokes are drawn with the page's own mouse handlers and resizes fire the
page's own resize listener, so a missing listener fails these tests too.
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
        const [x1, y1] = path[i - 1], [x2, y2] = path[i];
        add(`stroke ${this.strokeStyle}`, box(x1, y1, x2 - x1, y2 - y1));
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
    else if (kind === 'up') fire('canvas', 'mouseup', ev(a));
    else if (kind === 'drag') {
      fire('canvas', 'mousedown', ev(a));
      fire('canvas', 'mousemove', ev(b));
      fire('canvas', 'mouseup', ev(b));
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


# --- Fill tool --------------------------------------------------------------
#
# The flood fill reads and writes real pixels, so these cases use a second
# canvas stub backed by an RGBA byte array. It implements what the page uses
# on the way to a fill: fillRect (the white page), strokeRect (as a 1-pixel
# outline on integer coordinates, so a closed shape has a known border), and
# getImageData()/putImageData() over the whole bitmap. Paths draw nothing.
# The canvas is 20x12 so the expected pictures can be written out in full.

FILL_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const RGB = { white: [255, 255, 255], '#ffffff': [255, 255, 255], '#ff0000': [255, 0, 0],
              '#0000ff': [0, 0, 255], '#00ff00': [0, 255, 0] };
const NAME = { '255,255,255,255': 'W', '255,0,0,255': 'R', '0,0,255,255': 'B',
               '0,255,0,255': 'G', '0,0,0,0': '.' };

function run(steps) {
  const noop = () => {};
  let width = 300, height = 150, px = new Uint8ClampedArray(width * height * 4);
  const resizeBitmap = () => { px = new Uint8ClampedArray(width * height * 4); };
  const set = (x, y, rgb) => {
    if (x < 0 || y < 0 || x >= width || y >= height) return;
    px.set([...rgb, 255], (y * width + x) * 4);
  };
  let reads = 0, writes = 0;
  const ctx2d = {
    fillStyle: '#000000', strokeStyle: '#000000', lineWidth: 1, lineCap: 'butt',
    beginPath: noop, moveTo: noop, lineTo: noop, arc: noop, stroke: noop,
    fillRect(x, y, w, h) {
      for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) set(i, j, RGB[this.fillStyle]);
    },
    strokeRect(x, y, w, h) {
      const x2 = x + w, y2 = y + h;
      for (let i = Math.min(x, x2); i <= Math.max(x, x2); i++) { set(i, y, RGB[this.strokeStyle]); set(i, y2, RGB[this.strokeStyle]); }
      for (let j = Math.min(y, y2); j <= Math.max(y, y2); j++) { set(x, j, RGB[this.strokeStyle]); set(x2, j, RGB[this.strokeStyle]); }
    },
    getImageData(x, y, w, h) {
      if (x !== 0 || y !== 0 || w !== width || h !== height) throw new Error('partial getImageData');
      reads++;
      return { data: new Uint8ClampedArray(px), width: w, height: h };
    },
    putImageData(img, dx, dy) {
      if (dx !== 0 || dy !== 0 || img.width !== width || img.height !== height) throw new Error('partial putImageData');
      writes++;
      px = new Uint8ClampedArray(img.data);
    },
  };
  const listeners = {};
  const on = (target) => (type, fn) => { (listeners[`${target}:${type}`] ||= []).push(fn); };
  const fire = (target, type, ev) => (listeners[`${target}:${type}`] || []).forEach(fn => fn(ev));
  const canvas = {
    offsetWidth: 20, offsetHeight: 12,
    get width() { return width; },
    set width(v) { width = v; resizeBitmap(); },
    get height() { return height; },
    set height(v) { height = v; resizeBitmap(); },
    getContext: () => ctx2d,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    addEventListener: on('canvas'),
    toDataURL: () => '',
  };
  const inputs = { colorPicker: { value: '#0000ff' }, sizeSlider: { value: '1' } };
  const el = id => (id === 'paintCanvas' ? canvas
    : inputs[id] || { addEventListener: on(id), value: '' });
  const document = { getElementById: el, querySelectorAll: () => [], createElement: () => ({ click: noop }) };
  const window = { addEventListener: on('window') };
  const ctx = vm.createContext({ document, window, navigator: {}, console, Math });
  vm.runInContext(script, ctx);
  // Count what the page puts on an array: the fill's stack is its only one.
  vm.runInContext(`var pushed = 0; { const push = Array.prototype.push;
    Array.prototype.push = function (...v) { pushed += v.length; return push.apply(this, v); }; }`, ctx);

  const ev = (p) => ({ clientX: p[0], clientY: p[1], preventDefault: noop });
  const tev = (p) => ({ touches: [{ clientX: p[0], clientY: p[1] }], preventDefault: noop });
  let writesBefore = 0;
  for (const [kind, a, b] of steps) {
    if (kind === 'tool') vm.runInContext(`tool=${JSON.stringify(a)}`, ctx);
    else if (kind === 'color') inputs.colorPicker.value = a;
    else if (kind === 'mark') writesBefore = writes;
    else if (kind === 'click') { fire('canvas', 'mousedown', ev(a)); fire('canvas', 'mouseup', ev(a)); }
    else if (kind === 'tap') { fire('canvas', 'touchstart', tev(a)); fire('canvas', 'touchend', { touches: [] }); }
    else if (kind === 'drag') {
      fire('canvas', 'mousedown', ev(a));
      fire('canvas', 'mousemove', ev(b));
      fire('canvas', 'mouseup', ev(b));
    }
  }
  const rows = [];
  for (let y = 0; y < height; y++) {
    let row = '';
    for (let x = 0; x < width; x++) row += NAME[px.slice((y * width + x) * 4, (y * width + x) * 4 + 4).join(',')] || '?';
    rows.push(row);
  }
  return { rows, writes: writes - writesBefore, pushed: vm.runInContext('pushed', ctx) };
}

process.stdout.write(JSON.stringify(JSON.parse(casesJson).map(run)));
"""

# A blue 1-pixel rectangle outline from (4,2) to (14,8) on the white page.
OUTLINE = [["tool", "rect"], ["color", "#0000ff"], ["drag", [4, 2], [14, 8]]]


def picture(inside, outside):
    """The 20x12 picture with the OUTLINE rectangle, interior and exterior as given."""
    rows = []
    for y in range(12):
        row = ""
        for x in range(20):
            on_edge = (x in (4, 14) and 2 <= y <= 8) or (y in (2, 8) and 4 <= x <= 14)
            inner = 4 < x < 14 and 2 < y < 8
            row += "B" if on_edge else inside if inner else outside
        rows.append(row)
    return rows


# Each case: the steps, the picture afterwards, and whether the last fill
# (after a "mark" step) wrote the canvas.
FILL_CASES = {
    "fill inside a closed shape": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["click", [8, 5]]],
        picture("R", "W"),
        1,
    ),
    "fill outside a closed shape": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["click", [1, 1]]],
        picture("W", "R"),
        1,
    ),
    "fill the shape's border": (
        OUTLINE + [["tool", "fill"], ["color", "#00ff00"], ["mark"], ["click", [4, 5]]],
        [r.replace("B", "G") for r in picture("W", "W")],
        1,
    ),
    "a fill by touch": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["tap", [8, 5]]],
        picture("R", "W"),
        1,
    ),
    "a click between pixels fills the pixel it is on": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["click", [13.9, 7.9]]],
        picture("R", "W"),
        1,
    ),
    "a blank page fills whole": (
        [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["click", [10, 6]]],
        ["R" * 20] * 12,
        1,
    ),
    "filling with the region's own colour changes nothing": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["click", [8, 5]], ["mark"], ["click", [8, 5]]],
        picture("R", "W"),
        0,
    ),
    "a drag with the fill tool fills once and draws no shape": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["drag", [8, 5], [18, 10]]],
        picture("R", "W"),
        1,
    ),
    "a press off the canvas does nothing": (
        OUTLINE + [["tool", "fill"], ["color", "#ff0000"], ["mark"], ["click", [-3, 5]]],
        picture("W", "W"),
        0,
    ),
}


@pytest.fixture(scope="module")
def fill_results():
    payload = [steps for steps, _, _ in FILL_CASES.values()]
    proc = subprocess.run(
        [NODE, "-e", FILL_HARNESS, str(HTML), json.dumps(payload)],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return dict(zip(FILL_CASES, json.loads(proc.stdout)))


@pytest.mark.parametrize("name", list(FILL_CASES))
def test_fill_tool_floods_the_region(fill_results, name):
    _, expected, writes = FILL_CASES[name]
    got = fill_results[name]
    assert got["rows"] == expected, "\n" + "\n".join(got["rows"])
    assert got["writes"] == writes


def test_fill_puts_each_pixel_on_the_stack_once(fill_results):
    """Queuing every neighbour of every pixel took about 160 MB on a 4K page."""
    pixels = 20 * 12
    assert fill_results["a blank page fills whole"]["pushed"] == 2 * pixels  # x and y
