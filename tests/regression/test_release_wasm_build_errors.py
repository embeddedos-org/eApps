"""release.yml's WebAssembly job fails when the WebAssembly build fails."""

import os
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


def run(tmp_path, configure, build):
    """Run the step with stand-ins for emcmake and cmake that exit as told."""
    shims = tmp_path / "shims"
    shims.mkdir()
    for name, body in {
        "emcmake": f"mkdir -p build-wasm; touch build-wasm/app.wasm; exit {configure}",
        "cmake": f'if [ "$1" = --build ]; then exit {build}; fi; mkdir -p build-wasm; exit 0',
    }.items():
        (shims / name).write_text(f"#!/bin/bash\n{body}\n")
        (shims / name).chmod(0o755)
    script = step(load("release.yml")["jobs"]["build-wasm"], "Build WASM")["run"]
    values = {"steps.version.outputs.version": "1.0.0"}
    return subprocess.run(["bash", "-e", "-c", fill(script, values)], cwd=tmp_path, capture_output=True,
                          env=dict(os.environ, PATH=f"{shims}:{os.environ['PATH']}")).returncode


def test_failed_configure_fails_the_job(tmp_path):
    assert run(tmp_path, configure=1, build=0) != 0


def test_failed_build_fails_the_job(tmp_path):
    assert run(tmp_path, configure=0, build=1) != 0


def test_good_build_is_packaged(tmp_path):
    assert run(tmp_path, configure=0, build=0) == 0
    assert (tmp_path / "eapps-1.0.0-wasm.tar.gz").is_file()
