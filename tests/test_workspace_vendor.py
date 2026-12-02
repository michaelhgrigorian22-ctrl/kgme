"""Tests for a crew workspace getting its own copy of main's vendor folder (HANDOFF-0105).

Purpose: `kgme.workspace.run_create` copies main's gitignored `logs/scratch/vendor` (three.js)
into the new worktree as a real directory, by the merge trial's rule
(`kgme.merge.read_vendor_link`), so a builder's write there never lands in main's folder; no
folder, or a symlinked one, gives the workspace nothing and leaves main untouched; the
record says which with `"vendor"`.
Inputs: `tmp_path`; the fixture repository builder from `tests/test_workspace.py`.
Outputs: pytest assertions.
Side effects: repositories, worktrees and files under `tmp_path`.
"""

import subprocess
from pathlib import Path

import pytest

from kgme import workspace
from tests.test_workspace import repo, task


def write_vendor(main: Path) -> Path:
    """Effect: main's `logs/scratch/vendor/x`, a real folder; the file."""
    vendor = main / "logs" / "scratch" / "vendor"
    vendor.mkdir(parents=True)
    (vendor / "x").write_bytes(b"three\x00js\n")
    return vendor / "x"


def read_status(main: Path) -> bytes:
    """Effect: `git status --porcelain` in `main`, byte for byte."""
    return subprocess.run(
        ["git", "status", "--porcelain", "--ignored"], cwd=main, check=True, capture_output=True
    ).stdout


@pytest.mark.blocking
def test_present_is_a_real_copy_and_recorded(tmp_path: Path) -> None:
    main, settings = repo(tmp_path)
    original = write_vendor(main)
    where, record = workspace.run_create(settings, main, task())
    copied = where / "logs" / "scratch" / "vendor"
    assert copied.is_dir() and not copied.is_symlink(), "a copy, never a link"
    assert (copied / "x").read_bytes() == original.read_bytes()
    assert record["vendor"] is True
    assert workspace.read_record(settings, main, where.name)["vendor"] is True


@pytest.mark.blocking
def test_a_write_in_the_workspace_leaves_main_alone(tmp_path: Path) -> None:
    main, settings = repo(tmp_path)
    original = write_vendor(main)
    before = original.read_bytes()
    where, _ = workspace.run_create(settings, main, task())
    (where / "logs" / "scratch" / "vendor" / "x").write_bytes(b"builder wrote here\n")
    assert original.read_bytes() == before


@pytest.mark.blocking
def test_absent_gives_nothing_and_records_false(tmp_path: Path) -> None:
    main, settings = repo(tmp_path)
    where, record = workspace.run_create(settings, main, task())
    assert not (where / "logs" / "scratch" / "vendor").exists()
    assert record["vendor"] is False


@pytest.mark.blocking
def test_a_symlinked_vendor_copies_nothing_and_touches_nothing(tmp_path: Path) -> None:
    main, settings = repo(tmp_path)
    (main / "docs").mkdir()
    (main / "docs" / "x").write_text("human\n")
    subprocess.run(["git", "add", "docs"], cwd=main, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c",
         "core.hooksPath=/dev/null", "commit", "-q", "-m", "toy: docs"],
        cwd=main, check=True,
    )  # fmt: skip
    (main / "logs" / "scratch").mkdir(parents=True)
    (main / "logs" / "scratch" / "vendor").symlink_to(main / "docs", target_is_directory=True)
    before = read_status(main)
    where, record = workspace.run_create(settings, main, task())
    assert not (where / "logs" / "scratch" / "vendor").exists()
    assert record["vendor"] is False
    assert read_status(main) == before
