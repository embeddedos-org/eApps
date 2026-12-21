"""
Regression test for #307: the install must stay inside its prefix.

CPack and `cmake --install --prefix <dir>` stage the project into a prefix of
their choosing. LVGL's own install rules wrote its headers to
"${CMAKE_INSTALL_PREFIX}/include/lvgl", which CMake expands at configure
time, so the generated install script held absolute destinations such as
"/usr/local/include/lvgl" that ignore the staging prefix.

The test configures the project (no build), then follows the generated
cmake_install.cmake scripts the way `cmake --install` does, starting at the
top-level one, and fails on any absolute DESTINATION it reaches. It never runs
an install, so it cannot write outside its temporary directory even when the
bug is present.

Skipped when cmake is not installed. LVGL is fetched with FetchContent unless
EAPPS_LVGL_SOURCE_DIR names a local LVGL checkout, which is passed on as
FETCHCONTENT_SOURCE_DIR_LVGL.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CMAKE = shutil.which("cmake")

INCLUDE_RE = re.compile(r'^\s*include\("([^"]+/cmake_install\.cmake)"\)', re.M)
ABS_DEST_RE = re.compile(r'DESTINATION\s+"(/[^"]*|[A-Za-z]:/[^"]*)"')


def reachable_install_scripts(top):
    """Every cmake_install.cmake the top-level script includes, transitively."""
    seen, todo = [], [Path(top)]
    while todo:
        script = todo.pop()
        if script in seen:
            continue
        seen.append(script)
        todo.extend(Path(p) for p in INCLUDE_RE.findall(script.read_text()))
    return seen


@pytest.fixture(scope="module")
def build_dir(tmp_path_factory):
    if not CMAKE:
        pytest.skip("cmake is not installed")
    build = tmp_path_factory.mktemp("build")
    args = [
        CMAKE, "-S", str(ROOT), "-B", str(build),
        # Only the install rules matter here; skip the port layer's lookup of
        # the sibling eos checkout so the result does not depend on it.
        "-DEAPPS_EOS_ROOT=" + str(build / "no-eos"),
    ]
    lvgl = os.environ.get("EAPPS_LVGL_SOURCE_DIR")
    if lvgl:
        args.append("-DFETCHCONTENT_SOURCE_DIR_LVGL=" + lvgl)
    result = subprocess.run(args, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    return build


def test_install_has_no_absolute_destination(build_dir):
    scripts = reachable_install_scripts(build_dir / "cmake_install.cmake")
    found = [
        f"{script}: {dest}"
        for script in scripts
        for dest in ABS_DEST_RE.findall(script.read_text())
    ]
    assert not found, "install writes outside its prefix:\n" + "\n".join(found)


def test_install_into_a_prefix_stays_inside_it(build_dir, tmp_path):
    # Guarded by the static check, so a regression fails here instead of
    # writing to an absolute path.
    test_install_has_no_absolute_destination(build_dir)
    stage = tmp_path / "stage"
    result = subprocess.run(
        [CMAKE, "--install", str(build_dir), "--prefix", str(stage)],
        capture_output=True, text=True, timeout=600,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    manifest = build_dir / "install_manifest.txt"
    installed = manifest.read_text().split() if manifest.exists() else []
    outside = [p for p in installed if not Path(p).resolve().is_relative_to(stage.resolve())]
    assert not outside, "installed outside the prefix:\n" + "\n".join(outside)
