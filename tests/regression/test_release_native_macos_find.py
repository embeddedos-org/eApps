"""release-native.yml finds the standalone apps with macOS's find too.

`-executable` exists only in GNU find. A `find` stand-in refuses it, as the macOS
one does, and passes everything else on.
"""

import os
import shutil
import re
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def fill(script, values):
    """Replace each ${{ expression }} with its value for this test."""
    return re.sub(r"\$\{\{\s*(.*?)\s*\}\}", lambda m: values.get(m.group(1), ""), script)


def step(job, name):
    return next(s for s in job["steps"] if s.get("name") == name)


def run(tmp_path, job, name):
    shims = tmp_path / "shims"
    shims.mkdir()
    find = shims / "find"
    find.write_text('#!/bin/bash\nfor a in "$@"; do\n'
                    '  if [ "$a" = -executable ]; then echo "find: -executable: unknown primary" >&2; exit 1; fi\n'
                    f'done\nexec {shutil.which("find")} "$@"\n')
    find.chmod(0o755)
    app = tmp_path / "build/apps/dice/dice_standalone"
    app.parent.mkdir(parents=True)
    app.write_text("#!/bin/sh\n")
    app.chmod(0o755)
    (app.parent / "notes_standalone").write_text("not executable")
    values = {"matrix.platform": "macos", "matrix.ext": "tar.gz", "github.ref_name": "v1", "inputs.tag": "v1"}
    script = fill(step(load("release-native.yml")["jobs"][job], name)["run"], values)
    subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, check=True,
                   env=dict(os.environ, PATH=f"{shims}:{os.environ['PATH']}"))


def test_suite_package_holds_the_standalone_apps(tmp_path):
    run(tmp_path, "build-suite", "Package Suite (Unix)")
    assert [p.name for p in tmp_path.glob("eapps-suite-*/bin/*")] == ["dice_standalone"]


def test_each_app_gets_its_own_archive(tmp_path):
    run(tmp_path, "build-individual", "Package Individual Apps (Unix)")
    assert [p.name for p in (tmp_path / "individual").iterdir()] == ["eapps-dice-v1-macos.tar.gz"]
