"""
shared/js/utils.js formatBytes: the unit rolls over at 1024 and is never
"undefined".

The module is copied into a temporary directory next to a package.json that
marks it as an ES module, so any Node version that supports ES modules imports
it the same way. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SHARED_JS = Path(__file__).parent.parent / "shared" / "js"
NODE = shutil.which("node")

HARNESS = r"""
const [modPath, casesJson] = process.argv.slice(1);  // node -e: argv[0] is node
import(require('url').pathToFileURL(modPath).href).then(({ formatBytes }) => {
  const out = JSON.parse(casesJson).map(([bytes, decimals]) =>
    decimals === null ? formatBytes(bytes) : formatBytes(bytes, decimals));
  process.stdout.write(JSON.stringify(out));
});
"""

CASES = [
    # bytes, decimals (None = default), expected
    (0, None, "0 B"),
    (1, None, "1 B"),
    (1023, None, "1023 B"),
    (1024, None, "1 KB"),
    (1536, None, "1.5 KB"),
    (1048575, None, "1 MB"),
    (1048576, None, "1 MB"),
    (1073741823, None, "1 GB"),
    (1099511627776, None, "1 TB"),
    (1125899906842624, None, "1024 TB"),
    (0.5, None, "0.5 B"),
    (-1, None, "-1 B"),
    (-2048, None, "-2 KB"),
    (1048575, 6, "1023.999023 KB"),
]


def run_cases(tmp_path, cases):
    shutil.copy(SHARED_JS / "utils.js", tmp_path / "utils.js")
    (tmp_path / "package.json").write_text('{"type": "module"}\n')
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(tmp_path / "utils.js"),
         json.dumps([[b, d] for b, d, _ in cases])],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_format_bytes(tmp_path):
    got = run_cases(tmp_path, CASES)
    failures = [
        f"formatBytes({b}{'' if d is None else f', {d}'}): got {shown!r}, expected {expected!r}"
        for (b, d, expected), shown in zip(CASES, got)
        if shown != expected
    ]
    assert not failures, "\n".join(failures)
