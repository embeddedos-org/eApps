"""
Browser-extension auto-update manifests in updates/ must point at the release
asset that carries the advertised version.

``releases/latest/download/<file>`` resolves against whichever release is
newest in the repository, which is not the eOffice extension release, so it
404s. The asset lives under its own tag, ``eoffice-<browser>-v<version>``,
which is also the URL .github/workflows/build-browser-extensions.yml writes
when it regenerates these files. Offline check: the URL is derived from the
manifest's own version, no network access.
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

UPDATES = Path(__file__).parent.parent / "updates"
DOWNLOAD = "https://github.com/embeddedos-org/eApps/releases/download"
GUPDATE_NS = "{http://www.google.com/update2/response}"


def test_chrome_manifest_points_at_the_tagged_release_asset():
    root = ET.parse(UPDATES / "chrome-updates.xml").getroot()
    checks = root.findall(f"{GUPDATE_NS}app/{GUPDATE_NS}updatecheck")
    assert checks, "chrome-updates.xml has no <app><updatecheck>"
    for check in checks:
        version = check.get("version")
        assert check.get("codebase") == (
            f"{DOWNLOAD}/eoffice-chrome-v{version}/eoffice-chrome-{version}.zip"
        )


def test_firefox_manifest_points_at_the_tagged_release_asset():
    data = json.loads((UPDATES / "firefox-updates.json").read_text(
        encoding="utf-8"))
    updates = [u for addon in data["addons"].values() for u in addon["updates"]]
    assert updates, "firefox-updates.json lists no updates"
    for update in updates:
        version = update["version"]
        assert update["update_link"] == (
            f"{DOWNLOAD}/eoffice-firefox-v{version}/eoffice-firefox-{version}.xpi"
        )
