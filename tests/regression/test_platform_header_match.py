"""The TV, iOS and Android platform files must match eapps/platform.h (no SDK needed)."""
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
#include <stdio.h>

int main(void) {
    char host[32] = "untouched", os[32] = "untouched", tiny[3] = "zz";
    eapps_sysinfo_hostname(host, sizeof(host));
    eapps_sysinfo_os(os, sizeof(os));
    eapps_sysinfo_os(tiny, sizeof(tiny));
    eapps_keepawake_enable();
    eapps_keepawake_disable();
    printf("%s|%s|%s\n", host, os, tiny);
    return 0;
}
'''

# <sys/system_properties.h> is an Android header; the port calls this one function.
PROPERTIES = """
#include <string.h>
static inline int __system_property_get(const char *name, char *value) {
    (void)name;
    strcpy(value, "Pixel");
    return 5;
}
"""


@pytest.mark.parametrize("name,define,expected", [
    ("tv", "EAPPS_PLATFORM_TV=1", "Smart TV|TV OS|TV"),
    ("ios", "EAPPS_PLATFORM_IOS=1", "iPhone|iOS|iO"),
    ("android", "__ANDROID__=1", "Pixel|Android|An"),
])
def test_names_are_written_to_the_buffer(tmp_path, name, define, expected):
    (tmp_path / "sys").mkdir()
    (tmp_path / "sys/system_properties.h").write_text(PROPERTIES)
    (tmp_path / "main.c").write_text(HARNESS)
    source = ROOT / f"core/platform/src/platform_{name}.c"
    include = ["-I", str(ROOT / "core/platform/include")]
    # The iOS file is guarded by __APPLE__ too. Set it for that one file only.
    apple = ["-D__APPLE__"] if name == "ios" and os.uname().sysname != "Darwin" else []
    # Including the header first turns any difference into a compile error.
    port = subprocess.run(
        [CC, "-Wall", "-Wextra", "-include", "eapps/platform.h", "-D" + define, *apple, *include,
         "-I", str(tmp_path), "-c", str(source), "-o", str(tmp_path / "port.o")],
        capture_output=True, text=True)
    assert port.returncode == 0, port.stderr
    link = subprocess.run(
        [CC, *include, str(tmp_path / "main.c"), str(tmp_path / "port.o"), "-o", str(tmp_path / "main")],
        capture_output=True, text=True)
    assert link.returncode == 0, link.stderr
    done = subprocess.run([str(tmp_path / "main")], capture_output=True, text=True, timeout=60)
    assert done.stdout.strip() == expected
