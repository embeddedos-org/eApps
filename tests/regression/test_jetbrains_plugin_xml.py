"""Every JetBrains plugin.xml in dev-tools must be well-formed XML.

The eNote one had a bare "&" in its name and description.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

DEV_TOOLS = Path(__file__).resolve().parents[2] / "dev-tools"
PLUGINS = sorted(DEV_TOOLS.glob("*/jetbrains/plugin.xml"))


def test_plugins_are_found():
    assert DEV_TOOLS / "enote" / "jetbrains" / "plugin.xml" in PLUGINS


@pytest.mark.parametrize("path", PLUGINS, ids=lambda path: path.parts[-3])
def test_plugin_xml_parses(path):
    root = ET.parse(path).getroot()
    assert root.tag == "idea-plugin"
    for field in ("id", "name", "version", "description"):
        assert root.findtext(field), field


def test_enote_name_reads_as_intended():
    root = ET.parse(DEV_TOOLS / "enote" / "jetbrains" / "plugin.xml").getroot()
    assert root.findtext("name") == "Code Notes & Snippets — EoS"
