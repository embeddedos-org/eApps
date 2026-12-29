"""Configuring again must not change the compiler flags the toolchain files set."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CMAKE = shutil.which("cmake")

# No language is enabled, so this needs neither the iOS SDK nor the Android NDK.
PROJECT = """
cmake_minimum_required(VERSION 3.14)
project(flags NONE)
include("{toolchain}")
file(WRITE "${{CMAKE_BINARY_DIR}}/flags.txt"
     "${{CMAKE_C_FLAGS}} ${{CMAKE_C_FLAGS_INIT}}\n${{CMAKE_CXX_FLAGS}} ${{CMAKE_CXX_FLAGS_INIT}}\n")
"""


@pytest.mark.skipif(CMAKE is None, reason="needs cmake")
@pytest.mark.parametrize("name", ["ios", "tv_android"])
def test_flags_stay_the_same_on_every_configure(tmp_path, name):
    (tmp_path / "CMakeLists.txt").write_text(
        PROJECT.format(toolchain=(ROOT / f"cmake/{name}.cmake").as_posix()))
    build = tmp_path / "build"
    for _ in range(3):
        done = subprocess.run([CMAKE, "-S", str(tmp_path), "-B", str(build)],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        flags = (build / "flags.txt").read_text().splitlines()
        assert [line.split() for line in flags] == [["-O2", "-Wall", "-Wextra"]] * 2
