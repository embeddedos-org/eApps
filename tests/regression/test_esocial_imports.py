"""Relative imports in eSocial must stay inside lib/."""
import re
from pathlib import PurePosixPath

from dart_source import ROOT, read


def imports_leaving_lib(lib):
    outside = []
    for file in sorted(lib.rglob("*.dart")):
        folder = PurePosixPath(file.parent.relative_to(lib).as_posix())
        source = read(file.relative_to(ROOT / "mobile-apps"))
        for target in re.findall(r"^import '(\.\./[^']*)'", source, re.M):
            if target.count("../") > len(folder.parts):
                outside.append(f"{file.name}: {target}")
    return outside


def test_no_import_leaves_the_lib_folder():
    lib = ROOT / "mobile-apps" / "esocial" / "lib"
    assert any(lib.rglob("*.dart"))
    assert imports_leaving_lib(lib) == []
