"""
shared/js/utils.js: formatDate() shows a date-only string as that same day.

JavaScript parses a date-only ISO string such as "2024-03-15" as midnight UTC,
so formatting it in the local time zone gave the day before ("Mar 14, 2024")
everywhere west of UTC. The module is imported in Node with the TZ variable
set before the first Date is made. Skipped when Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

UTILS = Path(__file__).parent.parent / "shared" / "js" / "utils.js"
NODE = shutil.which("node")

HARNESS = r"""
const [utilsPath, tz, inputsJson] = process.argv.slice(1);  // node -e: argv[0] is node
process.env.TZ = tz;
const { pathToFileURL } = require('url');
import(pathToFileURL(utilsPath).href).then(({ formatDate }) => {
  const out = JSON.parse(inputsJson).map(v => formatDate(v));
  process.stdout.write(JSON.stringify(out));
});
"""

ZONES = ["America/Los_Angeles", "America/New_York", "UTC", "Asia/Tokyo", "Pacific/Kiritimati"]


def format_dates(tz, inputs):
    proc = subprocess.run(
        [NODE, "-e", HARNESS, str(UTILS), tz, json.dumps(inputs)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
@pytest.mark.parametrize("tz", ZONES)
def test_date_only_string_keeps_its_day(tz):
    assert format_dates(tz, ["2024-03-15", "2024-01-01", "2023-12-31"]) == [
        "Mar 15, 2024", "Jan 1, 2024", "Dec 31, 2023",
    ]


@pytest.mark.skipif(NODE is None, reason="Node.js not installed")
@pytest.mark.parametrize("tz", ZONES)
def test_local_date_time_string_unchanged(tz):
    # A string with a time is already read as local time: it must not move.
    assert format_dates(tz, ["2024-03-15T00:00:00", "2024-03-15T23:59:59"]) == [
        "Mar 15, 2024", "Mar 15, 2024",
    ]
