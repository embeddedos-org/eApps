"""
eTrack web app (web-apps/etrack/index.html): the task list.

The page's inline script is run in Node with a minimal DOM stub and an
in-memory localStorage. Each test sends a list of actions (type a task and
press Add, tick, delete, pick a filter, reload the page) and checks the list
markup, the counter and what was saved. Skipped when Node.js is not installed.

Covers adding (trimmed, blank ignored, newest first, priority kept), ticking
and unticking, deleting, the All / Active / Done filters (including ticking
and deleting from a filtered view, which must act on the right task), the
"n/m completed" counter, persistence across a reload, and, as the regression
test for #138, that task text is shown as text and not parsed as HTML.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "web-apps" / "etrack" / "index.html"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, actionsJson] = process.argv.slice(1);
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const actions = JSON.parse(actionsJson);

const store = {};
const localStorage = {
  getItem: k => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
};

let els, filterBtns, ctx;
function makeEl(id) {
  const listeners = {};
  return {
    id, value: '', innerHTML: '', textContent: '', dataset: {},
    classList: {
      set: new Set(),
      add(c) { this.set.add(c); }, remove(c) { this.set.delete(c); },
      contains(c) { return this.set.has(c); },
    },
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    fire(type) { (listeners[type] || []).forEach(fn => fn({})); },
  };
}
function load() {
  els = {};
  filterBtns = ['all', 'active', 'done'].map(f => {
    const b = makeEl('filter-' + f); b.dataset.filter = f;
    if (f === 'all') b.classList.add('active');
    return b;
  });
  const document = {
    getElementById: id => (els[id] = els[id] || makeEl(id)),
    querySelectorAll: sel => (sel === '.filter-btn' ? filterBtns : []),
  };
  ['taskInput', 'taskPriority', 'addTask', 'taskList', 'taskStats'].forEach(document.getElementById);
  els.taskPriority.value = 'medium';
  ctx = vm.createContext({ document, localStorage, navigator: {}, console, JSON, Date });
  vm.runInContext(script, ctx);
}

const out = { snapshots: [] };
try {
  load();
  for (const a of actions) {
    if (a.op === 'add') {
      els.taskInput.value = a.text;
      els.taskPriority.value = a.priority || 'medium';
      els.addTask.fire('click');
    } else if (a.op === 'toggle') {
      vm.runInContext(`toggleTask(${a.index})`, ctx);
    } else if (a.op === 'delete') {
      vm.runInContext(`deleteTask(${a.index})`, ctx);
    } else if (a.op === 'filter') {
      filterBtns.find(b => b.dataset.filter === a.name).fire('click');
    } else if (a.op === 'reload') {
      load();
    } else if (a.op === 'snap') {
      out.snapshots.push({
        list: els.taskList.innerHTML,
        stats: els.taskStats.textContent,
        input: els.taskInput.value,
        active: filterBtns.filter(b => b.classList.contains('active')).map(b => b.dataset.filter),
        saved: store.eos_tasks === undefined ? null : JSON.parse(store.eos_tasks)
          .map(t => ({ text: t.text, priority: t.priority, done: t.done })),
      });
    }
  }
} catch (e) {
  out.error = String(e && e.stack || e);
}
process.stdout.write(JSON.stringify(out));
"""


def run(*actions):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps(list(actions))],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    got = json.loads(proc.stdout)
    assert "error" not in got, got["error"]
    return got["snapshots"]


def add(text, priority="medium"):
    return {"op": "add", "text": text, "priority": priority}


SNAP = {"op": "snap"}


def items(snapshot):
    """The visible tasks as (text markup, done) pairs, in list order."""
    import re

    rows = re.findall(r'<li class="task-item ([^"]*)">(.*?)</li>', snapshot["list"], re.S)
    return [
        (re.search(r'<span class="task-text">(.*?)</span>', body, re.S).group(1), "done" in cls)
        for cls, body in rows
    ]


def test_empty_list_on_first_load():
    (snap,) = run(SNAP)
    assert "No tasks here!" in snap["list"]
    assert snap["stats"] == "0/0 completed"
    assert snap["saved"] is None


def test_add_trims_clears_input_and_puts_newest_first():
    (snap,) = run(add("  first  "), add("second", "high"), SNAP)
    assert items(snap) == [("second", False), ("first", False)]
    assert snap["input"] == ""
    assert snap["stats"] == "0/2 completed"
    assert snap["saved"] == [
        {"text": "second", "priority": "high", "done": False},
        {"text": "first", "priority": "medium", "done": False},
    ]


@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def test_blank_task_is_not_added(text):
    (snap,) = run(add(text), SNAP)
    assert items(snap) == []
    assert snap["saved"] is None


def test_priority_colour_is_shown_and_unknown_priority_falls_back():
    (snap,) = run(add("a", "high"), add("b", "low"), add("c", "urgent"), SNAP)
    assert "background:#ef4444" in snap["list"]  # high
    assert "background:#22c55e" in snap["list"]  # low
    assert "background:#94a3b8" in snap["list"]  # not a known priority


def test_toggle_and_untoggle_update_list_counter_and_storage():
    first, second = run(
        add("a"), add("b"), {"op": "toggle", "index": 1}, SNAP, {"op": "toggle", "index": 1}, SNAP
    )
    assert items(first) == [("b", False), ("a", True)]
    assert first["stats"] == "1/2 completed"
    assert first["saved"][1]["done"] is True
    assert items(second) == [("b", False), ("a", False)]
    assert second["stats"] == "0/2 completed"


def test_delete_removes_only_that_task():
    (snap,) = run(add("a"), add("b"), add("c"), {"op": "delete", "index": 1}, SNAP)
    assert items(snap) == [("c", False), ("a", False)]
    assert [t["text"] for t in snap["saved"]] == ["c", "a"]


def test_filters_show_active_and_done_tasks():
    active, done, everything = run(
        add("a"),
        add("b"),
        add("c"),
        {"op": "toggle", "index": 1},  # b done
        {"op": "filter", "name": "active"},
        SNAP,
        {"op": "filter", "name": "done"},
        SNAP,
        {"op": "filter", "name": "all"},
        SNAP,
    )
    assert items(active) == [("c", False), ("a", False)]
    assert active["active"] == ["active"]
    assert items(done) == [("b", True)]
    assert done["active"] == ["done"]
    assert len(items(everything)) == 3
    # The counter always counts every task, whatever the filter.
    assert active["stats"] == done["stats"] == "1/3 completed"


def test_actions_in_a_filtered_view_hit_the_right_task():
    # In the Active view the second row is "a", which is tasks[2]; the
    # handlers must be wired with the index into the full list.
    (snap,) = run(
        add("a"),
        add("b"),
        add("c"),
        {"op": "toggle", "index": 1},
        {"op": "filter", "name": "active"},
        SNAP,
    )
    assert 'onchange="toggleTask(0)"' in snap["list"]
    assert 'onchange="toggleTask(2)"' in snap["list"]
    assert 'onclick="deleteTask(2)"' in snap["list"]
    assert "toggleTask(1)" not in snap["list"]


def test_tasks_survive_a_reload():
    (snap,) = run(add("keep me", "low"), {"op": "toggle", "index": 0}, {"op": "reload"}, SNAP)
    assert items(snap) == [("keep me", True)]
    assert snap["stats"] == "1/1 completed"


def test_non_ascii_text_is_kept():
    (snap,) = run(add("café ☕ 日本語"), SNAP)
    assert items(snap) == [("café ☕ 日本語", False)]
    assert snap["saved"][0]["text"] == "café ☕ 日本語"


# --- #138: task text is shown as text ------------------------------------------


@pytest.mark.parametrize(
    "text, shown",
    [
        ("<img src=x onerror=alert(1)>", "&lt;img src=x onerror=alert(1)&gt;"),
        ("fix <title> tag", "fix &lt;title&gt; tag"),
        ("Tom & Jerry", "Tom &amp; Jerry"),
        ('say "hi" it\'s', "say &quot;hi&quot; it&#39;s"),
    ],
)
def test_task_text_is_escaped(text, shown):
    (snap,) = run(add(text), SNAP)
    assert items(snap) == [(shown, False)]
    assert "<img" not in snap["list"]
    # Stored as typed: escaping is for display only.
    assert snap["saved"][0]["text"] == text


def test_html_saved_by_an_older_version_is_escaped_after_reload():
    (snap,) = run(add("<b>bold</b>"), {"op": "reload"}, SNAP)
    assert items(snap) == [("&lt;b&gt;bold&lt;/b&gt;", False)]
