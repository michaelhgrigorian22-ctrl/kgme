"""Tests for the crew task trial borrowing main's vendor folder (HANDOFF-0105).

Purpose: `kgme.crew_io.run_task_trial` links main's gitignored `logs/scratch/vendor` into its
temporary clone by the merge trial's rule before `make check`, so a check that reads the
vendored file is green, and its line says `vendor linked; `; without the folder the same check
is red and the line has no marker; the clone's cleanup never reaches main's folder.
Inputs: `tmp_path`; the fixture repository builder from `tests/test_crew_run.py`.
Outputs: pytest assertions.
Side effects: repositories and files under `tmp_path`; the trial's temporary clone, removed.
"""

import subprocess
from pathlib import Path

import pytest

from kgme import crew_io
from tests.test_crew_run import GIT, fixture_main

# a `make check` that is green only when the trial sees the vendored file
READS_VENDOR = "check:\n\t@test -f logs/scratch/vendor/x\n"


def write_trial_repo(tmp_path: Path) -> tuple[Path, str, str]:
    """Effect: the fixture main with the vendor-reading check on `main` and one task commit on
    a branch; (main, the task's sha, the base sha)."""
    main, _, _ = fixture_main(tmp_path)
    (main / "Makefile").write_text(READS_VENDOR)
    subprocess.run([*GIT, "commit", "-q", "-am", "toy: a check on vendor"], cwd=main, check=True)
    base = read_sha(main, "main")
    subprocess.run([*GIT, "checkout", "-q", "-b", "task"], cwd=main, check=True)
    (main / "toy.py").write_text("x = 1\n")
    subprocess.run([*GIT, "add", "toy.py"], cwd=main, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "toy: the task"], cwd=main, check=True)
    sha = read_sha(main, "task")
    subprocess.run([*GIT, "checkout", "-q", "main"], cwd=main, check=True)
    return main, sha, base


def read_sha(main: Path, ref: str) -> str:
    """Effect: the sha `ref` names in `main`."""
    return subprocess.run(
        ["git", "rev-parse", ref], cwd=main, check=True, capture_output=True, text=True
    ).stdout.strip()


def write_vendor(main: Path) -> Path:
    """Effect: main's `logs/scratch/vendor/x`, a real folder; the file."""
    vendor = main / "logs" / "scratch" / "vendor"
    vendor.mkdir(parents=True)
    (vendor / "x").write_text("three\n")
    return vendor / "x"


@pytest.mark.blocking
def test_present_links_and_the_check_is_green(tmp_path: Path) -> None:
    main, sha, base = write_trial_repo(tmp_path)
    write_vendor(main)
    check_ok, _, _, line = crew_io.run_task_trial(main, sha, base, "", "toy merge")
    assert check_ok is True
    assert line.startswith("vendor linked; ")


@pytest.mark.blocking
def test_absent_is_red_and_unmarked(tmp_path: Path) -> None:
    main, sha, base = write_trial_repo(tmp_path)
    check_ok, _, _, line = crew_io.run_task_trial(main, sha, base, "", "toy merge")
    assert check_ok is False
    assert "vendor linked" not in line


@pytest.mark.blocking
def test_the_cleanup_leaves_mains_vendor_intact(tmp_path: Path) -> None:
    main, sha, base = write_trial_repo(tmp_path)
    original = write_vendor(main)
    crew_io.run_task_trial(main, sha, base, "", "toy merge")
    assert original.is_file() and original.read_text() == "three\n"
