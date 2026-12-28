"""Show, check and save a change to data/apps.json.

The release-format scripts change the catalogue in place. Without --write they
only show what would change. With --write the changed catalogue must pass the
same rules as in CI (validate_apps.py) before the file is replaced.
"""
import difflib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python3 -I does not add the script's folder
from validate_apps import validate  # noqa: E402

APPS_JSON = os.path.normpath(os.path.join(HERE, os.pardir, "data", "apps.json"))


def load():
    with open(APPS_JSON, encoding="utf-8") as f:
        return json.load(f)


def _text(data):
    # The formatting data/apps.json has, so that only real changes show in git.
    return json.dumps(data, indent=1)


def finish(data, argv):
    """Print the change from the file to `data`; save it when argv has --write.

    Returns the exit code: 0, 1 when `data` is not a valid catalogue, or 2 for
    an unknown argument.
    """
    if [a for a in argv if a != "--write"]:
        print("usage: [--write]   without --write nothing is saved", file=sys.stderr)
        return 2
    sys.stdout.writelines(line + "\n" for line in difflib.unified_diff(
        _text(load()).split("\n"), _text(data).split("\n"),
        "data/apps.json", "data/apps.json (new)", n=1, lineterm=""))
    errors = validate(data)
    if errors:
        print("Not saved, the result is not a valid catalogue:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    if "--write" not in argv:
        print("Nothing saved. Run again with --write to save this change.")
        return 0
    tmp = APPS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(_text(data))
    os.replace(tmp, APPS_JSON)  # never a half-written catalogue
    print(f"Saved {APPS_JSON}")
    return 0
