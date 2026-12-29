"""CHANGELOG.md is merged with git's built-in union driver (.gitattributes).

Two branches that each add an entry at the same line merge and rebase without a
conflict, and both entries stay whole. The merges run in a temporary repository
that uses this repository's .gitattributes. Skipped when git is not installed.

The driver works on lines and knows nothing about entries. The last test pins
what follows from that: a line that both entries begin or end with is kept once.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
GIT = shutil.which("git")
pytestmark = pytest.mark.skipif(GIT is None, reason="git is not installed")

HEAD = "# Changelog\n\n## [Unreleased]\n\n### Fixed\n"
OLD = "- An older entry that\n  takes two lines.\n"
ONE = "- The first app no longer loses\n  its settings when it\n  is closed.\n"
TWO = "- The second app starts\n  without a network.\n"


def git(repo, *args):
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    done = subprocess.run([GIT, *args], cwd=repo, env=env, capture_output=True, text=True)
    assert done.returncode == 0, f"git {' '.join(args)}: {done.stdout}{done.stderr}"


def write(repo, text):
    (repo / "CHANGELOG.md").write_text(text, encoding="utf-8", newline="\n")


def combine(repo, one, two, how):
    """Add `one` on branch one and `two` on branch two, and bring one into two."""
    git(repo, "init", "-q", "-b", "master")
    shutil.copy(REPO / ".gitattributes", repo)
    write(repo, HEAD + OLD)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    for branch, entry in (("one", one), ("two", two)):
        git(repo, "checkout", "-q", "-b", branch, "master")
        write(repo, HEAD + entry + OLD)
        git(repo, "commit", "-qam", branch)
    git(repo, *(["merge", "-q", "--no-edit"] if how == "merge" else ["rebase", "-q"]), "one")
    return (repo / "CHANGELOG.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("how", ["merge", "rebase"])
def test_both_entries_stay_whole(tmp_path, how):
    merged = combine(tmp_path, ONE, TWO, how)
    assert merged in (HEAD + ONE + TWO + OLD, HEAD + TWO + ONE + OLD)


@pytest.mark.parametrize("how", ["merge", "rebase"])
def test_the_same_entry_on_both_sides_is_kept_once(tmp_path, how):
    assert combine(tmp_path, ONE, ONE, how) == HEAD + ONE + OLD


@pytest.mark.parametrize("how", ["merge", "rebase"])
def test_limit_a_shared_last_line_is_kept_once(tmp_path, how):
    """Not wanted, but how the driver works: check the entries after such a merge."""
    shared = "  See the README.\n"
    merged = combine(tmp_path, ONE + shared, TWO + shared, how)
    assert merged.count(shared) == 1
    assert ONE in merged and TWO in merged
