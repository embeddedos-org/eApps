"""
Relative links in the repository's Markdown files point at files that exist.

README.md, CONTRIBUTING.md, docs/ and the agent guides (CLAUDE.md, .ai/ and
the files they route to) link to one another and to source files by relative
path. A file that is moved or deleted leaves those links dead, and nothing
checked them.

Checked: inline links and images, [text](path) and ![alt](path), and
reference definitions, [label]: path. Skipped: URLs with a scheme (https:,
mailto:), in-page anchors (#section), site-absolute paths (/...), and anything
inside fenced or inline code. The anchor part of a link (#...) is ignored;
only the file is checked.

docs/wiki/ is published as a GitHub wiki, where pages link to each other by
name without the .md extension ([FAQ](FAQ)), so there a link also resolves
when <path>.md exists.
"""

import os
import re
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "extern", "node_modules", "build", "__pycache__", ".pytest_cache"}
WIKI = ROOT / "docs" / "wiki"

FENCE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
INLINE_CODE = re.compile(r"`[^`\n]*`")
INLINE_LINK = re.compile(r"!?\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_DEF = re.compile(r"^\s{0,3}\[[^\]\n]+\]:\s*<?(\S+?)>?(?:\s+.*)?$", re.M)
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def markdown_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.lower().endswith(".md"):
                yield Path(dirpath) / name


def link_targets(text):
    """Every link target in Markdown text, code removed first."""
    text = FENCE.sub("", text)
    text = INLINE_CODE.sub("", text)
    for pattern in (INLINE_LINK, REF_DEF):
        for match in pattern.finditer(text):
            yield match.group(1)


def is_checkable(target):
    return bool(target) and not target.startswith(("#", "/")) and not SCHEME.match(target)


def resolves(md_file, target, wiki):
    path = target.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return True
    candidate = (md_file.parent / unquote(path)).resolve()
    if candidate.exists():
        return True
    in_wiki = wiki in md_file.parents
    return in_wiki and candidate.with_name(candidate.name + ".md").exists()


def broken_links(root, wiki=WIKI):
    broken = []
    for md in sorted(markdown_files(root)):
        text = md.read_text(encoding="utf-8", errors="replace")
        for target in link_targets(text):
            if is_checkable(target) and not resolves(md, target, wiki):
                broken.append(f"{md.relative_to(root).as_posix()}: {target}")
    return broken


def test_repository_has_markdown_to_check():
    names = {p.relative_to(ROOT).as_posix() for p in markdown_files(ROOT)}
    assert "README.md" in names
    assert "CONTRIBUTING.md" in names


def test_relative_markdown_links_resolve():
    broken = broken_links(ROOT)
    assert not broken, "dead relative links:\n" + "\n".join(broken)


# --- the checker itself ------------------------------------------------------


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "docs" / "wiki").mkdir(parents=True)
    (tmp_path / "docs" / "guide.md").write_text("guide", encoding="utf-8")
    (tmp_path / "docs" / "wiki" / "FAQ.md").write_text("faq", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a b.c").write_text("int x;", encoding="utf-8")
    return tmp_path


def check(tree, name, body):
    path = tree / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return broken_links(tree, wiki=tree / "docs" / "wiki")


def test_checker_accepts_links_that_exist(tree):
    body = (
        "[g](docs/guide.md) [anchor](docs/guide.md#part) ![img](src/a%20b.c)\n"
        "[ref]: docs/guide.md\n"
        "[web](https://example.com/missing.md) [top](#top) [mail](mailto:x@example.com)\n"
    )
    assert check(tree, "README.md", body) == []


def test_checker_reports_a_missing_file(tree):
    assert check(tree, "README.md", "see [old](docs/removed.md)") == ["README.md: docs/removed.md"]


def test_checker_reports_a_missing_reference_definition(tree):
    assert check(tree, "README.md", "[x][r]\n\n[r]: ./gone/file.c\n") == [
        "README.md: ./gone/file.c"
    ]


def test_checker_resolves_relative_to_the_linking_file(tree):
    assert check(tree, "docs/other.md", "[g](guide.md) [up](../src/a%20b.c)") == []
    assert check(tree, "docs/other2.md", "[g](docs/guide.md)") == ["docs/other2.md: docs/guide.md"]


def test_checker_ignores_code(tree):
    body = "```\n[x](missing.md)\n```\nand `[y](missing2.md)` inline\n"
    assert check(tree, "README.md", body) == []


def test_wiki_pages_may_omit_the_extension_but_others_may_not(tree):
    assert check(tree, "docs/wiki/Home.md", "[faq](FAQ)") == []
    assert check(tree, "docs/page.md", "[faq](wiki/FAQ)") == ["docs/page.md: wiki/FAQ"]
