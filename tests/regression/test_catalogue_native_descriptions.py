# SPDX-License-Identifier: MIT
"""The catalogue must not describe a native app as a different product.

Each entry starts with the description in the app's own source, and the
generator holds the same text as data/apps.json.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
APPS = ["eremote", "eplay", "eslice", "ebirds", "eblocks"]


def catalogue(app):
    apps = json.loads((ROOT / "data/apps.json").read_text(encoding="utf-8"))["apps"]
    return next(a["description"] for a in apps if a["source"] == f"apps/{app}/")


@pytest.mark.parametrize("app", APPS)
def test_catalogue_matches_the_app(app):
    source = (ROOT / f"apps/{app}/{app}.c").read_text(encoding="utf-8")
    own = re.search(r'\.description = "([^"]+)"', source).group(1)
    assert catalogue(app).startswith(own)


@pytest.mark.parametrize("app", APPS)
def test_generator_matches_the_catalogue(app):
    source = (ROOT / "scripts/generate_apps_json.py").read_text(encoding="utf-8")
    texts = set(re.findall(rf'\("{app}", "[^"]+", "([^"]+)"\)', source))
    assert texts == {catalogue(app)}
