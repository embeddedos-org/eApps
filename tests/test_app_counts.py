"""The number of native apps in the docs must match the folders in apps/.

CONTRIBUTING.md said 38 application modules when there were 45. The counts are
typed by hand, so this test fails when an app is added or removed without them.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = len([p for p in (ROOT / "apps").iterdir() if (p / "CMakeLists.txt").is_file()])


@pytest.mark.parametrize("doc,pattern,expected", [
    ("CONTRIBUTING.md", r"`apps/` — (\d+) application modules plus the `suite` launcher", FOLDERS - 1),
    ("README.md", r"(\d+) app folders, all wired into CMake", FOLDERS),
    ("README.md", r"All (\d+) folders under `apps/`", FOLDERS),
    ("README.md", r"(\d+) native C/LVGL apps \(incl\. suite launcher\)", FOLDERS),
])
def test_app_count(doc, pattern, expected):
    counts = re.findall(pattern, (ROOT / doc).read_text(encoding="utf-8"))
    assert counts == [str(expected)], f"{doc}: {pattern}"
