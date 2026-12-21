"""
Web apps: an installed app opens itself, not the site root.

Each web app is served from its own folder (<site>/<app>/) and its
index.html links "manifest.json" relatively. A browser resolves start_url
and scope against the manifest's URL, so "/" points at the origin root,
outside the app. Every web-apps/*/manifest.json is checked by resolving
start_url and scope against an example deployment URL.
"""

import json
from pathlib import Path
from urllib.parse import urljoin

import pytest

WEB_APPS = Path(__file__).parent.parent / "web-apps"
MANIFESTS = sorted(WEB_APPS.glob("*/manifest.json"))
SITE = "https://example.org/pages/"


def test_manifests_found():
    assert MANIFESTS, f"no manifest.json under {WEB_APPS}"


@pytest.mark.parametrize("manifest", MANIFESTS, ids=[m.parent.name for m in MANIFESTS])
def test_start_url_and_scope_stay_in_the_app_folder(manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    app_url = f"{SITE}{manifest.parent.name}/"
    manifest_url = urljoin(app_url, "manifest.json")

    assert "scope" in data, "no scope: the browser falls back to the start_url's folder"
    start = urljoin(manifest_url, data["start_url"])
    scope = urljoin(manifest_url, data["scope"])

    assert start.startswith(app_url), f"start_url resolves to {start}, outside {app_url}"
    assert scope.startswith(app_url), f"scope resolves to {scope}, outside {app_url}"
    # The manifest's start_url must be inside its scope, or browsers ignore the scope.
    assert start.startswith(scope), f"start_url {start} is outside scope {scope}"
