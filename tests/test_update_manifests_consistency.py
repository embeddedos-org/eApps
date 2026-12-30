"""
Browser-extension auto-update manifests in updates/: format and consistency
with the eOffice extension build.

Firefox and Chrome fetch these files to find new versions of the installed
extension, and both drop an entry they cannot match to it. These checks read
updates/chrome-updates.xml and updates/firefox-updates.json and compare them
with what .github/workflows/build-browser-extensions.yml builds and publishes
(the gecko id, the update_url that points Firefox at the JSON file, the asset
names). The download URLs themselves are checked by the open PR #259 and are
left out here. Offline: no network access.
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).parent.parent
UPDATES = ROOT / "updates"
WORKFLOW = ROOT / ".github" / "workflows" / "build-browser-extensions.yml"
GUPDATE_NS = "http://www.google.com/update2/response"
PAGES_ROOT = "https://embeddedos-org.github.io/eApps/"

# Chrome: one to four dot-separated integers, each 0-65535, no leading zeros.
CHROME_VERSION = re.compile(r"^(0|[1-9]\d{0,4})(\.(0|[1-9]\d{0,4})){0,3}$")
# Firefox (since 2023, the format AMO accepts for new versions): the same shape.
FIREFOX_VERSION = CHROME_VERSION
# A Chrome extension id is 32 letters from a to p.
CHROME_EXTENSION_ID = re.compile(r"^[a-p]{32}$")


def chrome_root():
    return ET.parse(UPDATES / "chrome-updates.xml").getroot()


def firefox_data():
    return json.loads((UPDATES / "firefox-updates.json").read_text(encoding="utf-8"))


def workflow_text():
    return WORKFLOW.read_text(encoding="utf-8")


def firefox_build_gecko():
    """The gecko settings the Firefox build job writes into manifest.json."""
    text = workflow_text()
    block = re.search(r'"gecko":\s*\{(.*?)\}', text, re.DOTALL)
    assert block, "build-browser-extensions.yml no longer writes browser_specific_settings.gecko"
    return dict(re.findall(r'"(\w+)":\s*"([^"]*)"', block.group(1)))


def valid_chrome_version(v):
    return bool(CHROME_VERSION.match(v)) and all(int(p) <= 65535 for p in v.split("."))


# --- Chrome ---------------------------------------------------------------


def test_chrome_manifest_is_a_gupdate_document():
    root = chrome_root()
    assert root.tag == f"{{{GUPDATE_NS}}}gupdate"
    assert root.get("protocol") == "2.0"


def test_chrome_manifest_lists_one_app_with_one_updatecheck():
    apps = chrome_root().findall(f"{{{GUPDATE_NS}}}app")
    assert len(apps) == 1
    checks = apps[0].findall(f"{{{GUPDATE_NS}}}updatecheck")
    assert len(checks) == 1


def test_chrome_updatecheck_version_is_a_valid_chrome_version():
    check = chrome_root().find(f"{{{GUPDATE_NS}}}app/{{{GUPDATE_NS}}}updatecheck")
    assert valid_chrome_version(check.get("version", "")), check.get("version")


def test_chrome_updatecheck_codebase_is_an_https_zip():
    check = chrome_root().find(f"{{{GUPDATE_NS}}}app/{{{GUPDATE_NS}}}updatecheck")
    url = urlparse(check.get("codebase", ""))
    assert url.scheme == "https"
    assert url.netloc == "github.com"
    assert url.path.endswith(".zip")


@pytest.mark.xfail(
    strict=True,
    reason=(
        "appid is 'eoffice-suite-embeddedos', and the release job writes 'eoffice-extension-id': "
        "neither is a Chrome extension id, which comes from the extension's signing key, so Chrome "
        "never matches this entry. Needs the real id from the maintainers."
    ),
)
def test_chrome_app_id_is_a_chrome_extension_id():
    app = chrome_root().find(f"{{{GUPDATE_NS}}}app")
    assert CHROME_EXTENSION_ID.match(app.get("appid", ""))


# --- Firefox --------------------------------------------------------------


def test_firefox_manifest_has_one_addon_with_updates():
    addons = firefox_data()["addons"]
    assert len(addons) == 1
    (entry,) = addons.values()
    assert isinstance(entry["updates"], list) and entry["updates"]


def test_firefox_addon_id_is_the_gecko_id_the_build_gives_the_extension():
    (addon_id,) = firefox_data()["addons"]
    assert addon_id == firefox_build_gecko()["id"]


def test_firefox_build_update_url_points_at_this_file_on_pages():
    update_url = firefox_build_gecko()["update_url"]
    assert update_url.startswith(PAGES_ROOT), update_url
    served = ROOT / update_url[len(PAGES_ROOT) :]
    assert served.resolve() == (UPDATES / "firefox-updates.json").resolve()


def test_firefox_build_update_url_is_https():
    # Firefox refuses an update_url that is not https.
    assert urlparse(firefox_build_gecko()["update_url"]).scheme == "https"


def test_firefox_update_entries_are_well_formed():
    (entry,) = firefox_data()["addons"].values()
    for update in entry["updates"]:
        assert FIREFOX_VERSION.match(update["version"]), update["version"]
        assert valid_chrome_version(update["version"])
        link = urlparse(update["update_link"])
        assert link.scheme == "https"
        assert link.path.endswith(".xpi")
        gecko = update.get("applications", {}).get("gecko", {})
        if "strict_min_version" in gecko:
            assert re.match(r"^\d+(\.\d+)*$", gecko["strict_min_version"])


def test_firefox_update_versions_are_unique():
    (entry,) = firefox_data()["addons"].values()
    versions = [u["version"] for u in entry["updates"]]
    assert len(versions) == len(set(versions))


# --- Both -----------------------------------------------------------------


def test_asset_names_match_what_the_build_produces():
    # The build jobs name the files eoffice-chrome-<v>.zip and
    # eoffice-firefox-<v>.xpi; an update manifest naming anything else points
    # at an asset no release carries.
    text = workflow_text()
    assert "eoffice-chrome-${VERSION}.zip" in text
    assert "eoffice-firefox-${VERSION}.xpi" in text
    check = chrome_root().find(f"{{{GUPDATE_NS}}}app/{{{GUPDATE_NS}}}updatecheck")
    assert Path(urlparse(check.get("codebase")).path).name == f"eoffice-chrome-{check.get('version')}.zip"
    (entry,) = firefox_data()["addons"].values()
    for update in entry["updates"]:
        name = Path(urlparse(update["update_link"]).path).name
        assert name == f"eoffice-firefox-{update['version']}.xpi"


def test_both_files_are_utf8_without_a_byte_order_mark():
    for name in ("chrome-updates.xml", "firefox-updates.json"):
        raw = (UPDATES / name).read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), name
        raw.decode("utf-8")
