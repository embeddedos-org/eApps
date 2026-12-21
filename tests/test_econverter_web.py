"""
eConverter web app: conversion results keep the zeros of their integer part.

The inline script in web-apps/econverter/index.html is run in Node with a
minimal DOM stub, and the result shown in the "toVal" field is checked.
Skipped when Node.js is not installed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).parent.parent / "web-apps" / "econverter" / "index.html"
NODE = shutil.which("node")

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const els = {};
const listeners = {};
function el(id) {
  if (!els[id]) {
    els[id] = {
      id, value: '', textContent: '', innerHTML: '', selectedIndex: 0,
      addEventListener(type, fn) {
        listeners[id] = listeners[id] || {};
        (listeners[id][type] = listeners[id][type] || []).push(fn);
      },
    };
  }
  return els[id];
}
const tabs = ['length', 'weight', 'temp', 'area'].map(cat => ({
  dataset: { cat }, handlers: {},
  classList: { add() {}, remove() {} },
  addEventListener(type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); },
}));
const document = {
  getElementById: el,
  querySelectorAll: sel => (sel === '.conv-tab' ? tabs : []),
};
const ctx = vm.createContext({ document, navigator: {}, console });
vm.runInContext(script, ctx);

const out = [];
// Only the listeners registered for the real user event are fired, so a
// handler wired to the wrong event type fails the test instead of passing.
function fire(registered, type, what) {
  const fns = (registered || {})[type] || [];
  if (fns.length === 0) throw new Error(`no '${type}' listener registered on ${what}`);
  fns.forEach(fn => fn());
}

for (const [cat, value, from, to] of JSON.parse(casesJson)) {
  const tab = tabs.find(t => t.dataset.cat === cat);
  fire(tab.handlers, 'click', `the ${cat} tab`);
  el('fromUnit').value = from;
  el('toUnit').value = to;
  el('fromVal').value = String(value);
  fire(listeners.fromVal, 'input', 'fromVal');
  out.push(el('toVal').value);
}
process.stdout.write(JSON.stringify(out));
"""

CASES = [
    # category, value, from, to, expected "toVal"
    ("length", 1, "km", "cm", "100000"),
    ("length", 1.2, "km", "cm", "120000"),
    ("weight", 500, "kg", "g", "500000"),
    ("area", 10, "ha", "m²", "100000"),
    ("length", 1, "km", "mm", "1e+6"),
    ("length", 1500, "km", "mm", "1.5e+9"),
    ("length", 1, "km", "m", "1000"),
    ("length", 100, "m", "cm", "10000"),
    ("length", 1, "mm", "m", "0.001"),
    ("length", 1, "in", "cm", "2.54"),
    ("length", 0, "km", "m", "0"),
    ("weight", 1, "mg", "t", "1e-9"),
    ("temp", 100, "°C", "°F", "212"),
    ("temp", -40, "°C", "°F", "-40"),
    ("temp", 0, "K", "°C", "-273.15"),
]


def run_cases(cases):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(HTML), json.dumps([c[:4] for c in cases])],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_econverter_results():
    got = run_cases(CASES)
    failures = [
        f"{value} {frm} -> {to}: shows {shown!r}, expected {expected!r}"
        for (_, value, frm, to, expected), shown in zip(CASES, got)
        if shown != expected
    ]
    assert not failures, "\n".join(failures)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_econverter_result_is_a_valid_number_input_value():
    # toVal is <input type="number">: no dangling "." and no "1.e+6".
    for shown in run_cases(CASES):
        assert re.fullmatch(r"-?\d+(\.\d*[1-9])?(e[+-]\d+)?", shown), shown


# A mile is 5280 ft and an acre is 43560 ft² by definition, and the yard and
# foot rates are exact, so these must come out whole at the 6 digits shown.
EXACT_CASES = [
    ("length", 1, "mi", "ft", "5280"),
    ("length", 1, "mi", "yd", "1760"),
    ("length", 1, "mi", "in", "63360"),
    ("length", 1, "km", "mi", "0.621371"),
    ("length", 1, "mi", "m", "1609.34"),
    ("area", 1, "acre", "ft²", "43560"),
    ("area", 1, "acre", "in²", "6.27264e+6"),
    ("area", 1, "in²", "ft²", "0.00694444"),
    ("area", 1, "ft²", "in²", "144"),
    ("area", 1, "acre", "m²", "4046.86"),
]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_econverter_imperial_units_are_exact():
    got = run_cases(EXACT_CASES)
    failures = [
        f"{value} {frm} -> {to}: shows {shown!r}, expected {expected!r}"
        for (_, value, frm, to, expected), shown in zip(EXACT_CASES, got)
        if shown != expected
    ]
    assert not failures, "\n".join(failures)


# Clearing the input must clear the result line under the output box too,
# both when the input is emptied and when a tab is switched with it empty.
CLEAR_HARNESS = HARNESS[:HARNESS.index("for (const [cat")] + r"""
const length = tabs.find(t => t.dataset.cat === 'length');
const weight = tabs.find(t => t.dataset.cat === 'weight');
fire(length.handlers, 'click', 'the length tab');
el('fromUnit').value = 'km';
el('toUnit').value = 'm';
el('fromVal').value = '5';
fire(listeners.fromVal, 'input', 'fromVal');
out.push([el('toVal').value, el('convResult').textContent]);
el('fromVal').value = '';
fire(listeners.fromVal, 'input', 'fromVal');
out.push([el('toVal').value, el('convResult').textContent]);
el('fromVal').value = '5';
fire(listeners.fromVal, 'input', 'fromVal');
el('fromVal').value = '';
fire(weight.handlers, 'click', 'the weight tab');
out.push([el('toVal').value, el('convResult').textContent]);
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_econverter_empty_input_clears_the_result_line():
    proc = subprocess.run(
        [NODE, "-e", CLEAR_HARNESS, str(HTML), "[]"],
        check=False, capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    converted, cleared, tab_switched = json.loads(proc.stdout)
    # Precondition: the result line was filled before the input was cleared.
    assert converted == ["5000", "5 km = 5000 m"], converted
    assert cleared == ["", ""], f"after clearing the input: {cleared!r}"
    assert tab_switched == ["", ""], \
        f"after switching tabs with an empty input: {tab_switched!r}"
