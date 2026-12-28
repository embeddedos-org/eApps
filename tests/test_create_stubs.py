"""Behaviour tests for scripts/create_stubs.py.

The script lays down placeholder trees (service-apps, desktop-apps/eosim,
desktop-apps/ebrowser, desktop-apps/eostudio) under the directory above its
own ``scripts/`` folder, and must never overwrite a file that is already
there: in a real checkout those paths can hold real code.

Each test copies the script into a temporary tree and runs the copy, so the
repository itself is never written to.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "create_stubs.py"


def _install(root):
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(SCRIPT, root / "scripts" / "create_stubs.py")
    return root / "scripts" / "create_stubs.py"


def _run(script, cwd):
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(script)],
        capture_output=True, text=True, timeout=60, cwd=str(cwd),
        encoding="utf-8", errors="replace",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _files(root):
    return sorted(p.relative_to(root).as_posix()
                  for p in root.rglob("*") if p.is_file())


def _count(root, rel):
    return sum(1 for p in (root / rel).rglob("*") if p.is_file())


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "repo"
    script = _install(root)
    stdout = _run(script, tmp_path)
    return root, stdout


def test_key_files_are_created(tree):
    root, _ = tree
    for rel in [
        "service-apps/lib/main.dart",
        "service-apps/lib/app.dart",
        "service-apps/pubspec.yaml",
        "service-apps/firebase.json",
        "service-apps/firestore.rules",
        "service-apps/firestore.indexes.json",
        "service-apps/lib/features/wallet/screen.dart",
        "service-apps/lib/core/router/impl.dart",
        "service-apps/test/test_7.dart",
        "desktop-apps/eosim/eosim/__init__.py",
        "desktop-apps/eosim/eosim/uart/uart.py",
        "desktop-apps/eosim/pyproject.toml",
        "desktop-apps/eosim/Dockerfile",
        "desktop-apps/eosim/platforms/embedded/__init__.py",
        "desktop-apps/ebrowser/CMakeLists.txt",
        "desktop-apps/ebrowser/src/render.cpp",
        "desktop-apps/ebrowser/include/render.h",
        "desktop-apps/ebrowser/ports/macos/CMakeLists.txt",
        "desktop-apps/ebrowser/cmake/toolchain.cmake",
        "desktop-apps/eostudio/eostudio/codegen/codegen.py",
        "desktop-apps/eostudio/pyproject.toml",
    ]:
        assert (root / rel).is_file(), f"missing {rel}"
    assert (root / "service-apps/assets").is_dir()


def test_file_counts_per_tree(tree):
    root, _ = tree
    # 11 features x 5 files + 7 core modules x 4 files + main.dart + app.dart
    assert _count(root, "service-apps/lib") == 11 * 5 + 7 * 4 + 2
    assert _count(root, "service-apps/test") == 7
    # 24 modules x 4 files + the package __init__.py
    assert _count(root, "desktop-apps/eosim/eosim") == 24 * 4 + 1
    # 8 modules + 6 extras, one .cpp each
    assert _count(root, "desktop-apps/ebrowser/src") == 14
    assert _count(root, "desktop-apps/ebrowser/include") == 14


def test_printed_counts_match_the_tree(tree):
    root, stdout = tree
    printed = dict(re.findall(r"^(\S+) files: (\d+)$", stdout, re.M))
    assert printed == {
        "service-apps/lib": str(_count(root, "service-apps/lib")),
        "service-apps/test": str(_count(root, "service-apps/test")),
        "desktop-apps/eosim/eosim": str(_count(root, "desktop-apps/eosim/eosim")),
        "desktop-apps/ebrowser/src": str(_count(root, "desktop-apps/ebrowser/src")),
    }
    assert stdout.startswith("All stub structures created.")


def test_nothing_is_written_outside_the_script_root(tmp_path, tree):
    root, _ = tree
    outside = sorted(p.name for p in tmp_path.iterdir())
    assert outside == ["repo"]
    tops = sorted(p.name for p in root.iterdir())
    assert tops == ["desktop-apps", "scripts", "service-apps"]


def test_working_directory_does_not_matter(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _run(_install(a), a)
    _run(_install(b), elsewhere)
    assert _files(a) == _files(b)
    assert list(elsewhere.iterdir()) == []


def test_existing_files_are_never_overwritten(tmp_path):
    root = tmp_path / "repo"
    script = _install(root)
    real = {
        "service-apps/lib/main.dart": "void main() { realApp(); }\n",
        "service-apps/pubspec.yaml": "name: real\n",
        "desktop-apps/ebrowser/CMakeLists.txt": "project(real)\n",
        "desktop-apps/eosim/eosim/cpu/cpu.py": "class RealCpu: ...\n",
    }
    for rel, text in real.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    # An empty real file must survive too (the check is existence, not size).
    (root / "service-apps/lib/app.dart").write_text("", encoding="utf-8")

    _run(script, tmp_path)

    for rel, text in real.items():
        assert (root / rel).read_text(encoding="utf-8") == text, rel
    assert (root / "service-apps/lib/app.dart").read_text(encoding="utf-8") == ""


def test_second_run_changes_nothing(tmp_path):
    root = tmp_path / "repo"
    script = _install(root)
    _run(script, tmp_path)
    snapshot = {rel: (root / rel).read_bytes() for rel in _files(root)}
    stdout = _run(script, tmp_path)
    assert {rel: (root / rel).read_bytes() for rel in _files(root)} == snapshot
    assert "service-apps/lib files: 85" in stdout


def test_generated_json_and_python_stubs_parse(tree):
    import ast
    import json

    root, _ = tree
    json.loads((root / "service-apps/firebase.json").read_text(encoding="utf-8"))
    json.loads((root / "service-apps/firestore.indexes.json").read_text(encoding="utf-8"))
    for py in (root / "desktop-apps").rglob("*.py"):
        ast.parse(py.read_text(encoding="utf-8"), str(py))


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
