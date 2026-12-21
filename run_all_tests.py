#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Run the repository's test suites and report what each one did.

Suites:
  pytest  - every Python test under tests/ (including tests/functional,
            tests/performance and tests/simulation), with the interpreter
            running this script.
  ctest   - the native C tests: configure with CMake (BUILD_TESTING=ON) into
            build-run-all-tests/, build, and run ctest.

A suite that cannot be started (pytest not installed, cmake not on PATH, or
--skip-cmake) is reported as NOT RUN, never as passed.

Exit status:
  0  every suite ran and passed
  1  at least one suite failed
  2  nothing failed, but at least one suite was not run

No coverage is measured, so none is reported.

Extra CMake configure arguments can be passed with --cmake-arg, for example
--cmake-arg=-DEAPPS_EOS_ROOT=/path/to/eos.
"""

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys

PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT RUN"

BASE = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(BASE, "build-run-all-tests")


def run_cmd(cmd, cwd=None):
    print(f"Executing: {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, cwd=cwd).returncode == 0


def run_pytest():
    if importlib.util.find_spec("pytest") is None:
        return NOT_RUN, f"pytest is not installed for {sys.executable}"
    ok = run_cmd([sys.executable, "-m", "pytest", "tests"], cwd=BASE)
    return (PASS, "") if ok else (FAIL, "pytest reported failures or errors")


def run_ctest(cmake_args, skip):
    if skip:
        return NOT_RUN, "--skip-cmake given"
    cmake, ctest = shutil.which("cmake"), shutil.which("ctest")
    if cmake is None or ctest is None:
        return NOT_RUN, "cmake/ctest not found on PATH"
    steps = [
        ("configure", [cmake, "-S", BASE, "-B", BUILD_DIR,
                       "-DCMAKE_BUILD_TYPE=Debug", "-DBUILD_TESTING=ON", *cmake_args]),
        ("build", [cmake, "--build", BUILD_DIR, "-j"]),
        ("ctest", [ctest, "--test-dir", BUILD_DIR, "--output-on-failure"]),
    ]
    for name, cmd in steps:
        if not run_cmd(cmd, cwd=BASE):
            return FAIL, f"{name} step failed"
    return PASS, ""


def exit_code(results):
    """0 if every suite passed, 1 if any failed, 2 if none failed but some did not run."""
    statuses = [status for _, status, _ in results]
    if FAIL in statuses:
        return 1
    if NOT_RUN in statuses:
        return 2
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cmake-arg", action="append", default=[],
                        help="extra argument for the CMake configure step (repeatable)")
    parser.add_argument("--skip-cmake", action="store_true",
                        help="do not build or run the native C tests (reported as NOT RUN)")
    args = parser.parse_args(argv)

    results = []
    print("\n[1/2] pytest tests/", flush=True)
    results.append(("pytest", *run_pytest()))
    print("\n[2/2] CMake build + ctest", flush=True)
    results.append(("ctest", *run_ctest(args.cmake_arg, args.skip_cmake)))

    print("\n==============================================================")
    for name, status, note in results:
        print(f"{name:8} {status}" + (f"  ({note})" if note else ""))
    code = exit_code(results)
    print({0: "All suites ran and passed.",
           1: "Some suites FAILED. See the logs above.",
           2: "No suite failed, but not every suite ran."}[code])
    print("==============================================================")
    return code


if __name__ == '__main__':
    sys.exit(main())
