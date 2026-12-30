"""
browser-extensions/*/manifest.json: structural rules Chrome and the Chrome Web
Store enforce that tests/test_browser_extensions.py does not check.

- every icon the manifest names is a PNG of the size it is listed under,
- the toolbar icon set matches the extension icon set,
- name, short_name and description fit the store's length limits,
- version and minimum_chrome_version are in the form Chrome accepts,
- only Manifest V3 keys are used, permissions are unique and host patterns
  are not mixed into "permissions" (MV3 moved them to host_permissions),
- the popup page has no inline scripts or inline event handlers, which the
  MV3 content security policy blocks, and the stylesheets and images it
  loads exist.

The script files the manifests and popups name (background.js, popup.js) are
missing from the tree, issue #151, and are already checked by
tests/test_browser_extensions.py, so they are left out here. Offline, Python
only.
"""

import json
import re
import struct
from html.parser import HTMLParser
from pathlib import Path

import pytest

BASE = Path(__file__).parent.parent / "browser-extensions"
EXTENSIONS = sorted(p.name for p in BASE.iterdir() if (p / "manifest.json").is_file())

# Top-level keys Chrome accepts in a Manifest V3 manifest.json.
MV3_KEYS = {
    "manifest_version",
    "name",
    "version",
    "description",
    "icons",
    "action",
    "author",
    "background",
    "chrome_settings_overrides",
    "chrome_url_overrides",
    "commands",
    "content_scripts",
    "content_security_policy",
    "cross_origin_embedder_policy",
    "cross_origin_opener_policy",
    "declarative_net_request",
    "default_locale",
    "devtools_page",
    "export",
    "externally_connectable",
    "file_browser_handlers",
    "file_system_provider_capabilities",
    "homepage_url",
    "host_permissions",
    "import",
    "incognito",
    "input_components",
    "key",
    "minimum_chrome_version",
    "oauth2",
    "omnibox",
    "optional_host_permissions",
    "optional_permissions",
    "options_page",
    "options_ui",
    "permissions",
    "requirements",
    "sandbox",
    "short_name",
    "side_panel",
    "storage",
    "tts_engine",
    "update_url",
    "version_name",
    "web_accessible_resources",
    "browser_specific_settings",
}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def manifest(name):
    return json.loads((BASE / name / "manifest.json").read_text(encoding="utf-8"))


def png_size(path):
    head = path.read_bytes()[:24]
    assert head[:8] == PNG_SIGNATURE, f"{path} is not a PNG"
    assert head[12:16] == b"IHDR", f"{path} has no IHDR chunk first"
    return struct.unpack(">II", head[16:24])


def icon_sets(data):
    sets = {"icons": data.get("icons", {})}
    default_icon = data.get("action", {}).get("default_icon")
    if isinstance(default_icon, dict):
        sets["action.default_icon"] = default_icon
    return sets


@pytest.fixture(params=EXTENSIONS)
def ext(request):
    return request.param


def test_every_extension_is_found():
    assert len(EXTENSIONS) == 20


def test_manifest_is_utf8_without_a_byte_order_mark(ext):
    raw = (BASE / ext / "manifest.json").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    raw.decode("utf-8")


def test_every_listed_icon_is_a_png_of_its_listed_size(ext):
    for where, icons in icon_sets(manifest(ext)).items():
        assert icons, f"{ext}: {where} is empty"
        for size, rel in icons.items():
            assert size.isdigit(), f"{ext}: {where} key {size!r} is not a pixel size"
            path = BASE / ext / rel
            assert path.is_file(), f"{ext}: {where}[{size}] {rel} is missing"
            assert png_size(path) == (int(size), int(size)), f"{ext}: {rel}"


def test_toolbar_icons_match_the_extension_icons(ext):
    sets = icon_sets(manifest(ext))
    if "action.default_icon" in sets:
        assert sets["action.default_icon"] == sets["icons"]


def test_text_fields_fit_the_store_limits(ext):
    data = manifest(ext)
    assert 0 < len(data["name"]) <= 75
    assert len(data.get("short_name", "x")) <= 12
    assert 0 < len(data["description"]) <= 132
    title = data.get("action", {}).get("default_title")
    if title is not None:
        assert title.strip(), f"{ext}: action.default_title is blank"


def test_version_is_a_chrome_version(ext):
    version = manifest(ext)["version"]
    parts = version.split(".")
    assert 1 <= len(parts) <= 4, version
    for part in parts:
        assert re.fullmatch(r"0|[1-9]\d*", part), version
        assert int(part) <= 65535, version


def test_minimum_chrome_version_is_a_version_string(ext):
    data = manifest(ext)
    if "minimum_chrome_version" in data:
        value = data["minimum_chrome_version"]
        assert isinstance(value, str), f"{ext}: minimum_chrome_version must be a string"
        assert re.fullmatch(r"\d+(\.\d+){0,3}", value)


def test_module_service_worker_needs_chrome_92(ext):
    data = manifest(ext)
    if data.get("background", {}).get("type") == "module":
        assert int(data.get("minimum_chrome_version", "0").split(".")[0]) >= 92


def test_only_manifest_v3_keys_are_used(ext):
    unknown = set(manifest(ext)) - MV3_KEYS
    assert not unknown, f"{ext}: unknown manifest keys {sorted(unknown)}"


def test_permissions_are_unique_names_without_host_patterns(ext):
    perms = manifest(ext).get("permissions", [])
    assert all(isinstance(p, str) for p in perms)
    assert len(perms) == len(set(perms)), f"{ext}: duplicate permissions"
    hosts = [p for p in perms if "://" in p or p == "<all_urls>"]
    assert not hosts, f"{ext}: host patterns belong in host_permissions: {hosts}"


class PopupScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inline_scripts = 0
        self.inline_handlers = []
        self.local_refs = []
        self._in_inline_script = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for name in attrs:
            if name.startswith("on"):
                self.inline_handlers.append(f"<{tag} {name}>")
        if tag == "script":
            self._in_inline_script = "src" not in attrs
        ref = None
        if tag == "link" and "stylesheet" in (attrs.get("rel") or ""):
            ref = attrs.get("href")
        elif tag in ("img", "source"):
            ref = attrs.get("src")
        if ref and not re.match(r"^([a-z][a-z0-9+.-]*:|//|#)", ref, re.IGNORECASE):
            self.local_refs.append(ref)

    def handle_data(self, data):
        if self._in_inline_script and data.strip():
            self.inline_scripts += 1

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_inline_script = False


def popup_scan(ext):
    popup = BASE / ext / manifest(ext)["action"]["default_popup"]
    scan = PopupScan()
    scan.feed(popup.read_text(encoding="utf-8"))
    return popup, scan


def test_popup_has_no_inline_script(ext):
    _, scan = popup_scan(ext)
    assert scan.inline_scripts == 0, f"{ext}: inline <script> is blocked by the MV3 CSP"


def test_popup_has_no_inline_event_handlers(ext):
    _, scan = popup_scan(ext)
    assert not scan.inline_handlers, f"{ext}: {scan.inline_handlers} are blocked by the MV3 CSP"


def test_popup_stylesheets_and_images_exist(ext):
    popup, scan = popup_scan(ext)
    missing = [r for r in scan.local_refs if not (popup.parent / r.split("?")[0]).is_file()]
    assert not missing, f"{ext}: popup loads missing files {missing}"


# --- the scanner itself ------------------------------------------------------


def test_scanner_flags_inline_code_and_collects_local_refs():
    scan = PopupScan()
    scan.feed(
        '<link rel="stylesheet" href="popup.css"><link rel="icon" href="x.png">'
        '<img src="img/a.png"><img src="https://cdn.example/b.png"><img src="data:image/png;base64,AA">'
        '<button onclick="go()">Go</button><script>alert(1)</script><script src="popup.js"></script>'
    )
    assert scan.inline_scripts == 1
    assert scan.inline_handlers == ["<button onclick>"]
    assert scan.local_refs == ["popup.css", "img/a.png"]


def test_png_size_reads_the_header(tmp_path):
    p = tmp_path / "i.png"
    p.write_bytes(
        PNG_SIGNATURE + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 48, 16) + b"\x08\x06\x00\x00\x00"
    )
    assert png_size(p) == (48, 16)
    q = tmp_path / "not.png"
    q.write_bytes(b"GIF89a" + b"\x00" * 20)
    with pytest.raises(AssertionError):
        png_size(q)
