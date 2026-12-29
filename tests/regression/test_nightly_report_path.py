"""nightly.yml uploads the test report from where ctest writes it."""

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


def step(job, name):
    return next(s for s in job["steps"] if s.get("name") == name)


@pytest.mark.skipif(not (shutil.which("cmake") and shutil.which("ctest")), reason="cmake is needed")
def test_uploaded_path_is_the_written_report(tmp_path):
    (tmp_path / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.14)\nproject(t NONE)\nenable_testing()\n"
        "add_test(NAME ok COMMAND ${CMAKE_COMMAND} -E true)\n")
    subprocess.run(["cmake", "-B", "build"], cwd=tmp_path, check=True, capture_output=True)
    job = load("nightly.yml")["jobs"]["full-build"]
    subprocess.run(["bash", "-e", "-c", step(job, "Generate test report")["run"]], cwd=tmp_path, check=True,
                   capture_output=True)
    assert (tmp_path / step(job, "Upload test report")["with"]["path"]).is_file()
