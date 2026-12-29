"""build-installers.sh must not say that no installer was found after it made one."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASH = shutil.which("bash")
MESSAGE = "(no installer files found)"


@pytest.mark.skipif(BASH is None or os.name == "nt", reason="needs bash on a POSIX system")
@pytest.mark.parametrize("made", ["eApps-Suite.deb", "eApps Suite.dmg", None])
def test_summary_matches_what_was_built(tmp_path, made):
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/build-installers.sh", tmp_path / "scripts")
    # Stand-ins: cmake makes the build folder, cpack makes the installer.
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "cmake").write_text(f"#!/bin/sh\nmkdir -p '{tmp_path}/build-installer'\n")
    (tools / "cpack").write_text(f"#!/bin/sh\ntouch '{made}'\n" if made else "#!/bin/sh\n")
    for tool in tools.iterdir():
        tool.chmod(0o755)
    done = subprocess.run(
        [BASH, str(tmp_path / "scripts/build-installers.sh"), "macos"],
        env={**os.environ, "PATH": f"{tools}:{os.environ['PATH']}"},
        capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    summary = done.stdout.split("Installers created in:")[1]
    assert (made is None) == (MESSAGE in summary)
    if made:
        assert made in summary
