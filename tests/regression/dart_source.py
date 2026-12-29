"""Read Dart source for the tests in this folder: CI has no Dart or Flutter."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

_TOKEN = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*\"""", re.S)


def read(path):
    """The source of a Dart file under mobile-apps/, without its comments."""
    source = (ROOT / "mobile-apps" / path).read_text(encoding="utf-8")
    return _TOKEN.sub(lambda m: "" if m[0][:2] in ("//", "/*") else m[0], source)


def squash(source):
    """The source on one line, so that a test does not depend on line breaks."""
    return re.sub(r"\s+", " ", source).strip()


def _end_of_bracket(source, start):
    """The index after the bracket that closes the one at start."""
    depth, i = 0, start
    while True:
        token = _TOKEN.match(source, i)
        if token:
            i = token.end()
            continue
        if source[i] in "([{":
            depth += 1
        elif source[i] in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1


def method(source, name):
    """The braces and body of the method or class called name."""
    declared = re.search(
        r"(?:class |(?<!=)[\w>?\])] )" + re.escape(name) + r"\b(?=[^;{]*(?:\{|=>))", source
    )
    assert declared, f"{name} is not declared"
    i = declared.end()
    if source[i] == "(":
        i = _end_of_bracket(source, i)
    brace = source.index("{", i)
    return squash(source[brace:_end_of_bracket(source, brace)])


def argument(source, name, before=None):
    """The value of the named argument name; with before, the last one ahead of that text."""
    label = f"{name}: "
    at = source.index(label) if before is None else source.rindex(label, 0, source.index(before))
    start = i = at + len(label)
    while source[i] not in ",)":
        i = _end_of_bracket(source, i) if source[i] in "([{" else i + 1
    return squash(source[start:i])
