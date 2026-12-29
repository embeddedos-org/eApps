"""Every install component must be packaged, or its apps are built and left out."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_every_install_component_is_packaged():
    root = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
    suite = (ROOT / "apps/suite/CMakeLists.txt").read_text(encoding="utf-8")
    packaged = set(re.search(r"set\(CPACK_COMPONENTS_ALL\s+([^)]*)\)", root).group(1).split())
    installed = set(re.findall(r"\bCOMPONENT\s+(\w+)", suite))
    assert installed, "no install component found"
    assert installed - packaged == set()
    for name in packaged:
        assert f"CPACK_COMPONENT_{name.upper()}_DISPLAY_NAME" in root
