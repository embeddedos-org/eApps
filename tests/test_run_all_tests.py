"""
run_all_tests.py runs the real suites with this interpreter and its exit
status reflects what happened: 0 only when every suite ran and passed, 1 when
any failed, 2 when none failed but one was not run.

subprocess.run is replaced by a recorder, so no suite is actually started.
"""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "run_all_tests.py"


@pytest.fixture
def rat():
    spec = importlib.util.spec_from_file_location("run_all_tests", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Recorder:
    """Stands in for subprocess.run; fails any command containing a marker."""

    def __init__(self, fail_on=()):
        self.cmds = []
        self.fail_on = fail_on

    def __call__(self, cmd, *args, **kwargs):
        self.cmds.append(cmd)
        text = cmd if isinstance(cmd, str) else " ".join(cmd)
        rc = 1 if any(m in text for m in self.fail_on) else 0
        return subprocess.CompletedProcess(cmd, rc)


def text(cmd):
    return cmd if isinstance(cmd, str) else " ".join(cmd)


def run_main(rat, monkeypatch, fail_on=(), have_cmake=True, have_pytest=True, argv=()):
    # The process-wide functions are patched (not attributes of the module),
    # and the script is driven through sys.argv and SystemExit, so the same
    # test can observe any version of the script.
    rec = Recorder(fail_on)
    monkeypatch.setattr(subprocess, "run", rec)
    real_which = shutil.which
    monkeypatch.setattr(shutil, "which",
                        lambda name, *a, **k: (f"/usr/bin/{name}" if have_cmake else None)
                        if name in ("cmake", "ctest") else real_which(name, *a, **k))
    real_find_spec = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a, **k: (real_find_spec(name, *a, **k) if have_pytest else None)
                        if name == "pytest" else real_find_spec(name, *a, **k))
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), *argv])
    try:
        code = rat.main()
    except SystemExit as e:
        code = e.code
    return code, rec.cmds


def test_all_pass_exits_zero_and_runs_every_suite(rat, monkeypatch, capsys):
    code, cmds = run_main(rat, monkeypatch)
    assert code == 0
    assert [sys.executable, "-m", "pytest", "tests"] in cmds
    joined = [text(c) for c in cmds]
    assert any("-DBUILD_TESTING=ON" in c for c in joined)
    assert any(c.startswith("/usr/bin/cmake --build") for c in joined)
    assert any(c.startswith("/usr/bin/ctest --test-dir") for c in joined)
    out = capsys.readouterr().out
    assert "COVERAGE" not in out.upper()


def test_pytest_failure_exits_nonzero(rat, monkeypatch):
    code, _ = run_main(rat, monkeypatch, fail_on=("pytest",))
    assert code == 1


@pytest.mark.parametrize("step", ["-DBUILD_TESTING=ON", "--build", "--test-dir"])
def test_cmake_step_failure_exits_nonzero(rat, monkeypatch, step):
    code, _ = run_main(rat, monkeypatch, fail_on=(step,))
    assert code == 1


def test_missing_cmake_is_not_run_not_pass(rat, monkeypatch, capsys):
    code, cmds = run_main(rat, monkeypatch, have_cmake=False)
    assert code == 2
    assert not any("cmake" in text(c) or "ctest" in text(c) for c in cmds)
    assert "ctest    NOT RUN" in capsys.readouterr().out


def test_missing_pytest_is_not_run(rat, monkeypatch):
    code, cmds = run_main(rat, monkeypatch, have_pytest=False)
    assert code == 2
    assert not any("pytest" in text(c) for c in cmds)


def test_failure_wins_over_not_run(rat, monkeypatch):
    code, _ = run_main(rat, monkeypatch, fail_on=("pytest",), argv=["--skip-cmake"])
    assert code == 1


def test_cmake_args_are_passed_to_configure(rat, monkeypatch):
    _, cmds = run_main(rat, monkeypatch, argv=["--cmake-arg=-DEAPPS_EOS_ROOT=/x"])
    configure = next(c for c in cmds if "-DBUILD_TESTING=ON" in c)
    assert "-DEAPPS_EOS_ROOT=/x" in configure


def test_exit_code():
    spec = importlib.util.spec_from_file_location("run_all_tests", SCRIPT)
    rat = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rat)
    P, F, N = rat.PASS, rat.FAIL, rat.NOT_RUN
    assert rat.exit_code([("a", P, ""), ("b", P, "")]) == 0
    assert rat.exit_code([("a", P, ""), ("b", F, "")]) == 1
    assert rat.exit_code([("a", N, ""), ("b", P, "")]) == 2
    assert rat.exit_code([("a", N, ""), ("b", F, "")]) == 1
