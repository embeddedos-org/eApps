"""The book's shell examples use folders and files that exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOK = (ROOT / "docs/book/book.md").read_text(encoding="utf-8")
FOLDERS = "apps|cli-tools|desktop-apps|dev-tools|enterprise|extensions|mobile-apps|service-apps|web-apps"


def test_cd_targets_exist():
    used = re.findall(rf"^cd ((?:{FOLDERS})/\S+)", BOOK, re.M)
    assert used
    assert [p for p in used if not (ROOT / p).is_dir()] == []


def test_cmake_options_exist():
    sources = "".join(p.read_text(encoding="utf-8") for p in [ROOT / "CMakeLists.txt", *ROOT.glob("cmake/*.cmake")])
    used = set(re.findall(r"-D(\w+)=", BOOK))
    assert [o for o in used if not o.startswith("CMAKE_") and o not in sources] == []
