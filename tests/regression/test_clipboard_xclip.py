"""The clipboard must report an error, not success or a crash, when xclip is missing."""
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
#include "eapps/platform.h"
#include <signal.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    static char big[200001], got[64];
    (void)argv;
    memset(big, 'x', sizeof(big) - 1);
    setvbuf(stdout, NULL, _IONBF, 0);
    printf("set=%d\n", eapps_clipboard_set(argc > 1 ? big : "hello"));
    int n = eapps_clipboard_get(got, sizeof(got));
    printf("get=%d %.5s\n", n, got);
    struct sigaction now;
    sigaction(SIGPIPE, NULL, &now);
    printf("sigpipe default=%d\n", now.sa_handler == SIG_DFL);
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


@pytest.fixture
def harness(tmp_path):
    return build(tmp_path, HARNESS, "-I", ROOT / "core/platform/include",
                 ROOT / "core/platform/src/platform_linux.c")


def run(exe, path, *args):
    done = subprocess.run([str(exe), *args], capture_output=True, text=True,
                          env={"PATH": path}, timeout=60)
    assert done.returncode == 0, f"exit {done.returncode}"
    return done.stdout.splitlines()


@pytest.mark.parametrize("args", [[], ["200 KB"]])
def test_missing_xclip_is_an_error(harness, tmp_path, args):
    empty = tmp_path / "empty"
    empty.mkdir()
    # Repeat it: on a short text the write can win or lose the race with the shell.
    for _ in range(5):
        assert run(harness, str(empty), *args) == ["set=-1", "get=-1 ", "sigpipe default=1"]


@pytest.mark.parametrize("args,text,size", [([], "hello", 5), (["200 KB"], "xxxxx", 63)])
def test_copy_and_paste_with_xclip(harness, tmp_path, args, text, size):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    xclip = bin_dir / "xclip"
    xclip.write_text(f"""#!/bin/sh
case "$*" in *-o*) cat '{tmp_path}/board' ;; *) cat > '{tmp_path}/board' ;; esac
""")
    xclip.chmod(0o755)
    lines = run(harness, f"{bin_dir}:/usr/bin:/bin", *args)
    assert lines == ["set=0", f"get={size} {text}", "sigpipe default=1"]
