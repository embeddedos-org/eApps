"""Behaviour tests for scripts/create_eosim_stubs.py and
scripts/create_eostudio_stubs.py.

Each script writes placeholder files under ``desktop-apps/eosim`` or
``desktop-apps/eostudio`` beside its own ``scripts/`` folder, keeps any file
already there, and prints how many files it left in place.

Tests copy the scripts into a temporary tree and run the copies, so the
repository itself is never written to.
"""

import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
EOSIM_SCRIPT = REPO / "scripts" / "create_eosim_stubs.py"
EOSTUDIO_SCRIPT = REPO / "scripts" / "create_eostudio_stubs.py"


def _install(root, script):
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    dest = root / "scripts" / script.name
    shutil.copy(script, dest)
    return dest


def _run(script, cwd):
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(script)],
        capture_output=True, text=True, timeout=60, cwd=str(cwd),
        encoding="utf-8", errors="replace",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _count(path):
    return sum(1 for p in path.rglob("*") if p.is_file())


def _files(root):
    return sorted(p.relative_to(root).as_posix()
                  for p in root.rglob("*") if p.is_file())


@pytest.fixture
def eosim(tmp_path):
    root = tmp_path / "repo"
    stdout = _run(_install(root, EOSIM_SCRIPT), tmp_path)
    return root / "desktop-apps" / "eosim", stdout


@pytest.fixture
def eostudio(tmp_path):
    root = tmp_path / "repo"
    stdout = _run(_install(root, EOSTUDIO_SCRIPT), tmp_path)
    return root / "desktop-apps" / "eostudio", stdout


# ── EoSim ───────────────────────────────────────────────────────────────────

def test_eosim_entry_points_are_created(eosim):
    base, _ = eosim
    for rel in ["eosim/__main__.py", "eosim/cli/main.py", "eosim/cli/__init__.py",
                "eosim/engine/backend.py", "eosim/engine/qemu/qmp_client.py",
                "eosim/engine/native/cpu/cpu.py",
                "eosim/gui/renderers/satellite.py",
                "eosim/integrations/eos_runner.py"]:
        assert (base / rel).is_file(), f"missing {rel}"


def test_eosim_platforms_have_config_and_linker_script(eosim):
    base, _ = eosim
    platforms = sorted(p.name for p in (base / "platforms").iterdir())
    assert len(platforms) == 71
    assert len(set(platforms)) == len(platforms)
    for plat in platforms:
        cfg = (base / "platforms" / plat / "config.yaml").read_text(encoding="utf-8")
        assert cfg.startswith(f"name: {plat}\n"), plat
        assert (base / "platforms" / plat / "memory.ld").is_file(), plat
        assert sorted(p.name for p in (base / "platforms" / plat).iterdir()) == [
            "config.yaml", "memory.ld"]


def test_eosim_printed_counts_match_the_tree(eosim):
    base, stdout = eosim
    assert f"EoSim eosim files: {_count(base / 'eosim')}" in stdout
    assert f"EoSim platforms: {len(list((base / 'platforms').iterdir()))}" in stdout
    assert f"EoSim tests: {_count(base / 'tests')}" in stdout
    assert _count(base / "eosim") == 34
    assert _count(base / "tests") == 11


def test_eosim_python_stubs_parse_and_tests_pass(eosim):
    base, _ = eosim
    for py in (base / "eosim").rglob("*.py"):
        ast.parse(py.read_text(encoding="utf-8"), str(py))
    # The placeholder tests are real pytest files that pass.
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         str(base / "tests")],
        capture_output=True, text=True, timeout=120, cwd=str(base),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"\b11 passed\b", result.stdout), result.stdout


def test_eosim_renderer_class_names(eosim):
    base, _ = eosim
    src = (base / "eosim/gui/renderers/vehicle.py").read_text(encoding="utf-8")
    assert src == "class VehicleRenderer: pass\n"


# ── EoStudio ────────────────────────────────────────────────────────────────

def test_eostudio_layout(eostudio):
    base, _ = eostudio
    codegen = sorted(p.name for p in (base / "eostudio/codegen").iterdir())
    assert len(codegen) == 12 and "__init__.py" in codegen
    for mod in ["ai", "cad", "design", "design3d", "game",
                "geometry", "hardware", "ide", "image"]:
        assert sorted(p.name for p in (base / "eostudio/core" / mod).iterdir()) == sorted(
            ["__init__.py", f"{mod}.py", "models.py", "utils.py", "types.py"]), mod
    for rel in ["eostudio/cli/main.py", "eostudio/gui/app.py",
                "eostudio/plugins/plugin_base.py",
                "eostudio/version_control/version_control.py"]:
        assert (base / rel).is_file(), rel


def test_eostudio_printed_counts_match_the_tree(eostudio):
    base, stdout = eostudio
    assert f"EoStudio eostudio files: {_count(base / 'eostudio')}" in stdout
    assert f"EoStudio tests: {_count(base / 'tests')}" in stdout
    # cli 4 + codegen 12 + core 9x5 + gui 6 + plugins 4 + 7 modules x 3
    assert _count(base / "eostudio") == 4 + 12 + 45 + 6 + 4 + 21
    assert _count(base / "tests") == 9


def test_eostudio_python_stubs_parse(eostudio):
    base, _ = eostudio
    for py in base.rglob("*.py"):
        ast.parse(py.read_text(encoding="utf-8"), str(py))


# ── Both ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("script, app, keep", [
    (EOSIM_SCRIPT, "eosim", ["eosim/cli/main.py", "platforms/esp32/config.yaml",
                             "tests/test_01.py"]),
    (EOSTUDIO_SCRIPT, "eostudio", ["eostudio/cli/main.py", "eostudio/gui/app.py",
                                   "tests/test_01.py"]),
])
def test_existing_files_are_never_overwritten(tmp_path, script, app, keep):
    root = tmp_path / "repo"
    installed = _install(root, script)
    base = root / "desktop-apps" / app
    for rel in keep:
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"# real {rel}\n", encoding="utf-8")
    _run(installed, tmp_path)
    for rel in keep:
        assert (base / rel).read_text(encoding="utf-8") == f"# real {rel}\n", rel


@pytest.mark.parametrize("script, app", [(EOSIM_SCRIPT, "eosim"),
                                         (EOSTUDIO_SCRIPT, "eostudio")])
def test_only_its_own_app_directory_is_written(tmp_path, script, app):
    root = tmp_path / "repo"
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _run(_install(root, script), elsewhere)
    assert list(elsewhere.iterdir()) == []
    assert sorted(p.name for p in root.iterdir()) == ["desktop-apps", "scripts"]
    assert [p.name for p in (root / "desktop-apps").iterdir()] == [app]


@pytest.mark.parametrize("script", [EOSIM_SCRIPT, EOSTUDIO_SCRIPT])
def test_second_run_is_a_no_op(tmp_path, script):
    root = tmp_path / "repo"
    installed = _install(root, script)
    first = _run(installed, tmp_path)
    snapshot = {rel: (root / rel).read_bytes() for rel in _files(root)}
    second = _run(installed, tmp_path)
    assert {rel: (root / rel).read_bytes() for rel in _files(root)} == snapshot
    assert first == second


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
