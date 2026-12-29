"""A provider used on an eServiceApps screen must be in scope there."""
import re
from pathlib import Path

from dart_source import ROOT, read


LIB = ROOT / "mobile-apps/eserviceapps/lib"
DECLARED = re.compile(r"^final (\w+Provider)\b", re.M)


def dart(file):
    return read(file.relative_to(ROOT / "mobile-apps"))


def undeclared(file, declared_in):
    """Providers of this app that file uses without declaring or importing them."""
    source = dart(file)
    visible = set(DECLARED.findall(source))
    for target, show in re.findall(r"^import '([^':]+)'(?:\s+show ([^;]+))?;", source, re.M):
        other = (file.parent / target).resolve()
        if other.is_file():
            names = set(DECLARED.findall(dart(other)))
            visible |= names & set(re.split(r",\s*", show)) if show else names
    used = set(re.findall(r"\b\w+Provider\b", source))
    return sorted(used & declared_in - visible)


def test_every_provider_is_declared_or_imported():
    files = sorted(Path(LIB).resolve().rglob("*.dart"))
    declared_in = {name for file in files for name in DECLARED.findall(dart(file))}
    assert "chatServiceProvider" in declared_in
    missing = {file.name: undeclared(file, declared_in) for file in files}
    assert {name: found for name, found in missing.items() if found} == {}
