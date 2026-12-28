"""
shared/js/utils.js: throttle, debounce, generateId, deepClone, formatBytes and
the environment checks (isElectron, isBrowser, isMobile).

The module source is run in a fresh Node vm context per case with the
`export` keywords removed, so each case controls the globals the helpers read
(window, navigator, Date.now, Math.random, setTimeout, structuredClone) without
touching the real ones. Timers and the clock are fakes, so nothing waits on
real time. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

UTILS = Path(__file__).parent.parent / "shared" / "js" / "utils.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")

# Each case is a JS function body that receives `load(globals)` and returns a
# JSON-serialisable value. load() runs utils.js in a new context whose globals
# are `globals` plus the JS built-ins, and returns the module's exports.
HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [utilsPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const src = fs.readFileSync(utilsPath, 'utf8').replace(/^export\s+(default\s+)?/gm, '');
const names = [...src.matchAll(/^function\s+(\w+)/gm)].map(m => m[1]);
function load(globals = {}) {
  const ctx = vm.createContext({ ...globals });
  vm.runInContext(`${src}\n;globalThis.__exports = { ${names.join(', ')} };`, ctx);
  return ctx.__exports;
}
// A fake clock and timer queue: advance(ms) moves the clock and runs every
// timer that has come due, in order.
function fakeTime(start = 1_700_000_000_000) {
  let now = start, seq = 0;
  let timers = [];
  const t = {
    Date: { now: () => now },
    setTimeout: (fn, ms) => { const id = ++seq; timers.push({ id, at: now + (ms || 0), fn }); return id; },
    clearTimeout: id => { timers = timers.filter(x => x.id !== id); },
    advance(ms) {
      const end = now + ms;
      for (;;) {
        timers.sort((a, b) => a.at - b.at || a.id - b.id);
        const next = timers[0];
        if (!next || next.at > end) break;
        timers.shift();
        now = next.at;
        next.fn();
      }
      now = end;
    },
    pending: () => timers.length,
    set: v => { now = v; },
  };
  return t;
}
const out = {};
for (const [name, body] of Object.entries(JSON.parse(casesJson))) {
  try {
    out[name] = { ok: new Function('load', 'fakeTime', body)(load, fakeTime) };
  } catch (e) {
    out[name] = { error: String(e && e.stack || e) };
  }
}
process.stdout.write(JSON.stringify(out));
"""


def run(cases):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(UTILS), json.dumps(cases)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    results = json.loads(proc.stdout)
    for name, res in results.items():
        assert "error" not in res, f"{name}: {res['error']}"
    return {name: res["ok"] for name, res in results.items()}


# --- throttle -------------------------------------------------------------


def test_throttle_runs_first_call_and_drops_calls_inside_the_window():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { throttle } = load({ Date: t.Date });
        const calls = [];
        const f = throttle(x => calls.push(x), 300);
        f(1); t.advance(100); f(2); t.advance(199); f(3);  // 299 ms after the first: dropped
        t.advance(1); f(4);                                // exactly 300 ms: runs
        t.advance(299); f(5);
        t.advance(1); f(6);
        return calls;
    """
        }
    )
    assert r["t"] == [1, 4, 6]


def test_throttle_passes_every_argument_and_returns_undefined():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { throttle } = load({ Date: t.Date });
        const seen = [];
        const f = throttle((...a) => { seen.push(a); return 'value'; }, 50);
        return { ret: f('a', 2, null) === undefined, seen };
    """
        }
    )
    assert r["t"] == {"ret": True, "seen": [["a", 2, None]]}


def test_throttle_default_window_is_300_ms():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { throttle } = load({ Date: t.Date });
        let n = 0;
        const f = throttle(() => n++);
        f(); t.advance(299); f(); const a = n; t.advance(1); f();
        return [a, n];
    """
        }
    )
    assert r["t"] == [1, 2]


def test_throttle_first_call_runs_when_the_clock_reads_less_than_the_window():
    # Regression: `last` started at 0, so while Date.now() was below `ms` (a
    # fake clock starting at 0, a device clock that has not been set) the
    # first call, and every call until the clock passed `ms`, was dropped.
    r = run(
        {
            "t": """
        const t = fakeTime(0);
        const { throttle } = load({ Date: t.Date });
        const calls = [];
        const f = throttle(x => calls.push(x), 300);
        f('first'); t.advance(100); f('dropped'); t.advance(200); f('second');
        return calls;
    """
        }
    )
    assert r["t"] == ["first", "second"]


def test_throttles_are_independent():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { throttle } = load({ Date: t.Date });
        const calls = [];
        const a = throttle(() => calls.push('a'), 100);
        const b = throttle(() => calls.push('b'), 100);
        a(); b(); a(); b();
        return calls;
    """
        }
    )
    assert r["t"] == ["a", "b"]


# --- debounce -------------------------------------------------------------


def test_debounce_runs_once_with_the_last_arguments_after_the_quiet_period():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { debounce } = load({ setTimeout: t.setTimeout, clearTimeout: t.clearTimeout });
        const calls = [];
        const f = debounce((...a) => calls.push(a), 200);
        f(1); t.advance(150); f(2, 'x'); t.advance(199);
        const before = calls.length;
        t.advance(1);
        return { before, calls, pending: t.pending() };
    """
        }
    )
    assert r["t"] == {"before": 0, "calls": [[2, "x"]], "pending": 0}


def test_debounce_default_delay_is_300_ms_and_rearms_after_firing():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { debounce } = load({ setTimeout: t.setTimeout, clearTimeout: t.clearTimeout });
        const calls = [];
        const f = debounce(x => calls.push(x));
        f('a'); t.advance(299); const early = calls.length; t.advance(1);
        f('b'); t.advance(300);
        return { early, calls };
    """
        }
    )
    assert r["t"] == {"early": 0, "calls": ["a", "b"]}


def test_debounce_never_fires_while_calls_keep_coming():
    r = run(
        {
            "t": """
        const t = fakeTime();
        const { debounce } = load({ setTimeout: t.setTimeout, clearTimeout: t.clearTimeout });
        let n = 0;
        const f = debounce(() => n++, 100);
        for (let i = 0; i < 50; i++) { f(); t.advance(99); }
        const during = n;
        t.advance(1);
        return [during, n];
    """
        }
    )
    assert r["t"] == [0, 1]


# --- generateId -----------------------------------------------------------


def test_generate_id_format_uses_prefix_time_and_random_part():
    r = run(
        {
            "t": """
        const { generateId } = load({
          Date: { now: () => 1700000000000 },
          Math: Object.assign(Object.create(Math), { random: () => 0.123456789 }),
        });
        return {
          ids: [generateId(), generateId('note'), generateId('')],
          rand: (0.123456789).toString(36).slice(2, 8),
        };
    """
        }
    )
    time36 = format_base36(1700000000000)
    rand = r["t"]["rand"]
    assert len(rand) == 6
    assert r["t"]["ids"] == [f"eos_{time36}_{rand}", f"note_{time36}_{rand}", f"_{time36}_{rand}"]


def test_generate_id_is_unique_within_one_millisecond():
    # Seeded LCG in place of Math.random, so the result is deterministic.
    r = run(
        {
            "t": """
        let s = 12345;
        const random = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
        const { generateId } = load({
          Date: { now: () => 1700000000000 },
          Math: Object.assign(Object.create(Math), { random }),
        });
        const ids = Array.from({ length: 1000 }, () => generateId());
        return { unique: new Set(ids).size, pattern: ids.every(id => /^eos_[0-9a-z]+_[0-9a-z]{1,6}$/.test(id)) };
    """
        }
    )
    assert r["t"] == {"unique": 1000, "pattern": True}


def format_base36(n):
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        n, d = divmod(n, 36)
        out = digits[d] + out
    return out or "0"


# --- deepClone ------------------------------------------------------------


def test_deep_clone_copies_nested_data_without_sharing_it():
    r = run(
        {
            "t": """
        const { deepClone } = load({ structuredClone });
        const src = { a: 1, list: [1, { b: 2 }], nested: { s: 'é😀', n: null } };
        const copy = deepClone(src);
        copy.list[1].b = 99; copy.nested.s = 'changed'; copy.list.push(3);
        return { src, copy, same: copy === src };
    """
        }
    )
    assert r["t"]["src"] == {"a": 1, "list": [1, {"b": 2}], "nested": {"s": "é😀", "n": None}}
    assert r["t"]["copy"] == {"a": 1, "list": [1, {"b": 99}, 3], "nested": {"s": "changed", "n": None}}
    assert r["t"]["same"] is False


def test_deep_clone_keeps_dates_maps_and_cycles_with_structured_clone():
    r = run(
        {
            "t": """
        const { deepClone } = load({ structuredClone });
        const src = { when: new Date(0), m: new Map([['k', 1]]) };
        src.self = src;
        const c = deepClone(src);
        return {
          date: c.when instanceof Date && c.when.getTime() === 0 && c.when !== src.when,
          map: c.m instanceof Map && c.m.get('k') === 1 && c.m !== src.m,
          cycle: c.self === c,
        };
    """
        }
    )
    assert r["t"] == {"date": True, "map": True, "cycle": True}


def test_deep_clone_falls_back_to_json_without_structured_clone():
    r = run(
        {
            "t": """
        const { deepClone } = load({});  // no structuredClone in this context
        const src = { a: [1, 2, { b: 'x' }], when: new Date(0) };
        const c = deepClone(src);
        c.a[2].b = 'y';
        return { src: src.a[2].b, c, dateBecomesString: typeof c.when };
    """
        }
    )
    assert r["t"] == {
        "src": "x",
        "c": {"a": [1, 2, {"b": "y"}], "when": "1970-01-01T00:00:00.000Z"},
        "dateBecomesString": "string",
    }


@pytest.mark.parametrize("value", ["0", "'text'", "null", "[]", "true"])
def test_deep_clone_returns_primitives_and_empty_values_as_they_are(value):
    r = run(
        {
            "t": f"""
        const {{ deepClone }} = load({{ structuredClone }});
        return deepClone({value});
    """
        }
    )
    assert r["t"] == json.loads(value.replace("'", '"'))


# --- formatBytes (cases unaffected by the open rounding fix, PR #273) ------


@pytest.mark.parametrize(
    "args, expected",
    [
        ("0", "0 B"),
        ("1", "1 B"),
        ("1023", "1023 B"),
        ("1024", "1 KB"),
        ("1536", "1.5 KB"),
        ("1234567", "1.18 MB"),
        ("1234567, 0", "1 MB"),
        ("1234567, 4", "1.1774 MB"),
        ("5 * 1024 ** 3", "5 GB"),
        ("3 * 1024 ** 4", "3 TB"),
    ],
)
def test_format_bytes(args, expected):
    r = run(
        {
            "t": f"""
        const {{ formatBytes }} = load({{}});
        return formatBytes({args});
    """
        }
    )
    assert r["t"] == expected


# --- environment checks ---------------------------------------------------

ENVIRONMENTS = {
    # name: (globals JS expression, isElectron, isBrowser, isMobile)
    "node": ("{}", False, False, False),
    "browser": (
        "{ window: {}, navigator: { userAgent: 'Mozilla/5.0 (Windows NT 10.0) Chrome/120' } }",
        False,
        True,
        False,
    ),
    "electron_renderer": (
        "{ window: { process: { type: 'renderer' } }, navigator: { userAgent: 'Electron/30' } }",
        True,
        False,
        False,
    ),
    "window_with_browser_process": ("{ window: { process: { type: 'browser' } } }", False, True, False),
    "window_process_not_object": ("{ window: { process: 'renderer' } }", False, True, False),
    "android": (
        "{ window: {}, navigator: { userAgent: 'Mozilla/5.0 (Linux; Android 14) Chrome/120' } }",
        False,
        True,
        True,
    ),
    "iphone": (
        "{ window: {}, navigator: { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148' } }",
        False,
        True,
        True,
    ),
    "worker_navigator_only": ("{ navigator: { userAgent: 'Mozilla/5.0 (Android 14)' } }", False, False, True),
}


@pytest.mark.parametrize("env", list(ENVIRONMENTS))
def test_environment_checks(env):
    globals_js, electron, browser, mobile = ENVIRONMENTS[env]
    r = run(
        {
            "t": f"""
        const u = load({globals_js});
        return [u.isElectron(), u.isBrowser(), u.isMobile()];
    """
        }
    )
    assert r["t"] == [electron, browser, mobile]
