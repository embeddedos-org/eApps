"""
Google Workspace extension: appsscript.json has the shape Apps Script expects.

In that manifest "webapp" is an object that says who may open the web app and as
whom it runs. It is only for projects whose script answers web requests.
"""

import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent.parent / "extensions" / "google-workspace"


def test_webapp_is_an_object_and_only_there_for_a_web_app():
    manifest = json.loads((FOLDER / "appsscript.json").read_text(encoding="utf-8"))
    assert manifest["timeZone"]
    assert isinstance(manifest["dependencies"], dict)
    if "webapp" in manifest:
        assert isinstance(manifest["webapp"], dict)
        code = "".join(p.read_text(encoding="utf-8")
                       for ext in ("*.gs", "*.js", "*.ts") for p in FOLDER.rglob(ext))
        assert "doGet" in code or "doPost" in code
