"""
Template web apps: Word Count and Shuffle Text treat an emoji as one character.

Eighteen web apps share the same feature script (Copy to Clipboard, Search
Web, Word Count, Shuffle Text). Each app's inline script is run in Node with
a minimal DOM stub and the text shown in the result area is checked.
Skipped when Node.js is not installed.

The Shuffle harness is deterministic: Math.random is replaced by a seeded
Park-Miller generator, so every run sees the same sequence.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB_APPS = Path(__file__).parent.parent / "web-apps"
NODE = shutil.which("node")

TEMPLATE_APPS = [
    "ebot", "ebuffer", "ecal", "echat", "efiles", "egallery", "emusic",
    "epdf", "eplay", "eride", "esocial", "esurfer", "etools", "etravel",
    "evideo", "eviewer", "eweb", "ezip",
]

HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const [htmlPath, label, input, runs] = process.argv.slice(1);  // node -e: argv[0] is node
const html = fs.readFileSync(htmlPath, 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const els = {};
function el(id) {
  if (!els[id]) els[id] = { id, value: '', textContent: '', innerHTML: '', addEventListener() {} };
  return els[id];
}
const ctx = vm.createContext({ document: { getElementById: el }, navigator: {}, console });
vm.runInContext(script, ctx);

// Seeded Park-Miller generator in place of Math.random, so Shuffle is reproducible.
vm.runInContext(
  'let seed = 12345; Math.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;', ctx);

const features = vm.runInContext('features', ctx);
const feature = features.find(f => f.label === label);
if (!feature) throw new Error(`no feature labelled '${label}'`);
el('mainInput').value = input;
const out = [];
for (let i = 0; i < Number(runs); i++) {
  feature.action();
  out.push(el('resultArea').textContent);
}
process.stdout.write(JSON.stringify(out));
"""


def run_feature(app, label, text, runs=1):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(WEB_APPS / app / "index.html"), label, text, str(runs)],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="surrogatepass",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_template_scripts_are_identical():
    # The fix is applied to all eighteen copies; a copy left behind differs.
    scripts = {
        app: (WEB_APPS / app / "index.html").read_text(encoding="utf-8").split("<script>")[1]
        .split("const features=")[1].split("\n")[0]
        for app in TEMPLATE_APPS
    }
    assert len(set(scripts.values())) == 1, sorted(scripts)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("app", TEMPLATE_APPS)
def test_word_count_counts_an_emoji_once(app):
    assert run_feature(app, "Word Count", "😀👍") == ["Words: 1 | Chars: 2"]
    assert run_feature(app, "Word Count", "hi 😀") == ["Words: 2 | Chars: 4"]
    assert run_feature(app, "Word Count", "") == ["Words: 0 | Chars: 0"]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize("app", TEMPLATE_APPS)
def test_shuffle_keeps_every_character_whole(app):
    text = "😀👍a🎉"
    for shown in run_feature(app, "Shuffle Text", text, runs=50):
        # A split emoji leaves lone surrogates, which do not sort back into
        # the input's characters.
        assert sorted(shown) == sorted(text), repr(shown)
