"""Regression test: the Office 365 add-in manifest must be well-formed XML.

``extensions/office365/manifest.xml`` used the ``xsi:type`` attribute on
``<OfficeApp>`` without declaring the ``xsi`` prefix, so every XML parser
rejected the file ("unbound prefix").
"""

import os
import unittest
import xml.etree.ElementTree as ET

MANIFEST = os.path.normpath(os.path.join(
    os.path.dirname(__file__), os.pardir,
    "extensions", "office365", "manifest.xml",
))

XSI = "http://www.w3.org/2001/XMLSchema-instance"
OFFICE = "http://schemas.microsoft.com/office/appforoffice/1.1"


class Office365ManifestTest(unittest.TestCase):
    def test_manifest_parses(self):
        root = ET.parse(MANIFEST).getroot()
        self.assertEqual(root.tag, "{%s}OfficeApp" % OFFICE)

    def test_xsi_type_is_task_pane_app(self):
        root = ET.parse(MANIFEST).getroot()
        self.assertEqual(root.get("{%s}type" % XSI), "TaskPaneApp")


if __name__ == "__main__":
    unittest.main()
