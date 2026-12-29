"""The TV platform file must report the real CPU count, not always 4."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")

pytestmark = pytest.mark.skipif(
    CC is None or os.name == "nt", reason="needs a POSIX C compiler")

HARNESS = r'''
#include <stdio.h>
int eapps_sysinfo_cpu_count(void);
static long cpus = 7;
long fake_sysconf(int name) { (void)name; return cpus; }
int main(void) {
    int seven = eapps_sysinfo_cpu_count();
    cpus = -1;
    printf("%d %d\n", seven, eapps_sysinfo_cpu_count());
    return 0;
}
'''

def build(tmp_path, harness, *args):
    """Compile the harness with the repository files in args."""
    source = tmp_path / "harness.c"
    source.write_text(harness)
    exe = tmp_path / "harness"
    done = subprocess.run(
        [CC, "-Wall", "-Wextra", "-Werror=implicit-function-declaration", str(source),
         *map(str, args), "-o", str(exe)],
        capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return exe


def test_cpu_count_comes_from_sysconf(tmp_path):
    # sysconf is replaced, because a runner can really have 4 CPUs.
    exe = build(tmp_path, HARNESS, "-DEAPPS_PLATFORM_TV=1", "-Dsysconf=fake_sysconf",
                "-I", ROOT / "core/platform/include", ROOT / "core/platform/src/platform_tv.c")
    done = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    # 7 as reported, and the old default of 4 when sysconf fails
    assert done.stdout.split() == ["7", "4"]
