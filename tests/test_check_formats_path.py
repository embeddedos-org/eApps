"""Regression test: check_formats.py must not use a hardcoded Windows path.

The script originally opened ``r'c:\\Users\\spatchava\\...'`` which only
works on the original author's Windows machine.  It must resolve apps.json
relative to its own location so it works on any platform.
"""

import ast
import os


def test_no_hardcoded_windows_path():
    script = os.path.normpath(os.path.join(
        os.path.dirname(__file__), os.pardir,
        "scripts", "check_formats.py",
    ))
    with open(script, encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source, script)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.lower()
            assert "c:\\users" not in val and "c:/users" not in val, (
                f"Hardcoded Windows path found on line {node.lineno}: {node.value!r}"
            )


def test_script_runs_successfully():
    """The script should run without error on this platform."""
    import subprocess
    script = os.path.normpath(os.path.join(
        os.path.dirname(__file__), os.pardir,
        "scripts", "check_formats.py",
    ))
    result = subprocess.run(
        ["python3", "-I", script],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, (
        f"check_formats.py failed (rc={result.returncode}):\n{result.stderr}"
    )
