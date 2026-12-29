"""eapps_prefs_save must return false when the file could not be written."""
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
#include "eapps/prefs.h"
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>

/* A file size limit makes write() fail, as a full disk does. */
static bool save_with_limit(eapps_prefs_t *p, rlim_t limit) {
    struct rlimit old, small;
    getrlimit(RLIMIT_FSIZE, &old);
    small = old;
    small.rlim_cur = limit;
    setrlimit(RLIMIT_FSIZE, &small);
    bool ok = eapps_prefs_save(p);
    setrlimit(RLIMIT_FSIZE, &old);
    return ok;
}

int main(void) {
    char key[16], value[250];
    signal(SIGXFSZ, SIG_IGN);
    memset(value, 'a', sizeof(value) - 1);
    value[sizeof(value) - 1] = '\0';
    eapps_prefs_t *p = eapps_prefs_init("app");
    eapps_prefs_set_string(p, "k", value);
    bool one = save_with_limit(p, 100);
    for (int i = 0; i < 60; i++) {
        snprintf(key, sizeof(key), "k%d", i);
        eapps_prefs_set_string(p, key, value);
    }
    bool many = save_with_limit(p, 100);
    bool normal = eapps_prefs_save(p);
    eapps_prefs_deinit(p);
    printf("one=%d many=%d normal=%d\n", one, many, normal);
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


def test_failed_write_is_reported(tmp_path):
    exe = build(tmp_path, HARNESS, "-I", ROOT / "core/storage/include",
                ROOT / "core/storage/src/prefs.c")
    done = subprocess.run([str(exe)], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert done.stdout.strip() == "one=0 many=0 normal=1"
    assert len((tmp_path / "app.ini").read_text().splitlines()) == 61
