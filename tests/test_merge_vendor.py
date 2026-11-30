"""Tests for the design merge trial borrowing main's vendor folder (HANDOFF-0104).

Purpose: the trial clone links main's gitignored `logs/scratch/vendor` (three.js) only when it
is a real directory strictly inside main's `logs/scratch/`, and every linked result says so;
a symlinked vendor or a symlinked `logs/scratch` links nothing and touches no tracked file.
Inputs: `tmp_path`; the fixture repository builder from `tests/test_merge.py`.
Outputs: pytest assertions.
Side effects: repositories and ledger streams under `tmp_path`; the trial's temporary clone,
removed.
"""

import subprocess
from pathlib import Path

import pytest

from kgme import events, merge
from tests.test_merge import SETTINGS, read_merge_events, write_commit, write_repo

# a check that is green only when the trial sees the vendored file
READS_VENDOR = ["sh", "-c", "test -f logs/scratch/vendor/x"]


def read_settings(check: list[str]) -> dict:
    """Pure: the repository's settings with the design track's check replaced."""
    return {**SETTINGS, "tracks": {"design": {"check": check}}}


def read_status(repo: Path) -> str:
    """Effect: `git status --porcelain` in `repo`, byte for byte."""
    return subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo, check=True, capture_output=True
    ).stdout.decode("utf-8", "surrogateescape")


def read_tracked(repo: Path) -> dict[str, bytes]:
    """Effect: every tracked file's bytes in `repo`."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.split("\0")
    return {p: (repo / p).read_bytes() for p in listed if p}


def write_vendor(repo: Path) -> Path:
    """Effect: main's `logs/scratch/vendor/x`, a real folder; the folder."""
    vendor = repo / "logs" / "scratch" / "vendor"
    vendor.mkdir(parents=True)
    (vendor / "x").write_text("three\n")
    return vendor


@pytest.mark.blocking
def test_vendor_present_lands(tmp_path: Path, capsys) -> None:
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    vendor = write_vendor(repo)
    sha = write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    assert read_vendor_link(repo, tmp_path / "trial") == vendor.resolve()
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 0
    assert "vendor linked; " in capsys.readouterr().out
    subprocess.run(["git", "merge-base", "--is-ancestor", sha, "main"], cwd=repo, check=True)
    closing = read_merge_events(repo)[-1]
    assert closing["status"] == "ok" and "vendor linked; " in closing["summary"]


@pytest.mark.blocking
def test_vendor_absent_red(tmp_path: Path, capsys) -> None:
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    before = subprocess.run(
        ["git", "rev-parse", "main"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout
    assert read_vendor_link(repo, tmp_path / "trial") is None
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 1
    err = capsys.readouterr().err
    assert "trial red" in err and "vendor linked" not in err
    after = subprocess.run(
        ["git", "rev-parse", "main"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout
    assert after == before
    closing = read_merge_events(repo)[-1]
    assert closing["status"] == "error" and "vendor linked" not in closing["summary"]


@pytest.mark.blocking
def test_vendor_symlink_refused(tmp_path: Path, capsys) -> None:
    """Main's vendor is a link into tracked `docs/`: no link, no marker, nothing written."""
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    write_commit(repo, "main", {"docs/vendor/x": "tracked\n"})
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    (repo / "logs" / "scratch").mkdir(parents=True)
    (repo / "logs" / "scratch" / "vendor").symlink_to(repo / "docs" / "vendor")
    tracked, status = read_tracked(repo), read_status(repo)
    assert read_vendor_link(repo, tmp_path / "trial") is None
    merge.run_merge(repo, read_settings(["true"]), dry_run=True)
    assert "vendor linked" not in capsys.readouterr().out
    assert read_tracked(repo) == tracked and read_status(repo) == status


@pytest.mark.blocking
def test_vendor_ancestor_symlink_refused(tmp_path: Path, capsys) -> None:
    """Main's `logs/scratch` is a link to tracked `docs/`: the boundary does not move with it."""
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    write_commit(repo, "main", {"docs/vendor/x": "tracked\n"})
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    (repo / "logs").mkdir()
    (repo / "logs" / "scratch").symlink_to(repo / "docs")
    tracked, status = read_tracked(repo), read_status(repo)
    assert read_vendor_link(repo, tmp_path / "trial") is None
    merge.run_merge(repo, read_settings(["true"]), dry_run=True)
    assert "vendor linked" not in capsys.readouterr().out
    assert read_tracked(repo) == tracked and read_status(repo) == status


@pytest.mark.blocking
def test_vendor_long_failure_clipped(tmp_path: Path, capsys) -> None:
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    write_vendor(repo)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    assert read_vendor_link(repo, tmp_path / "trial") is not None
    long_line = "FAILED " + "x" * 1200
    check = ["sh", "-c", f"test -f logs/scratch/vendor/x && echo '{long_line}' && exit 1"]
    assert merge.run_merge(repo, read_settings(check)) == 1
    assert "vendor linked; " in capsys.readouterr().err
    summary = read_merge_events(repo)[-1]["summary"]
    assert "vendor linked; " in summary
    assert len(summary) <= events.MAX_SUMMARY_CHARS


@pytest.mark.blocking
def test_vendor_isolation(tmp_path: Path) -> None:
    """The trial leaves main's status alone and its cleanup leaves main's vendor whole."""
    from kgme.merge import read_vendor_link

    repo = write_repo(tmp_path)
    vendor = write_vendor(repo)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    status = read_status(repo)
    trunk = subprocess.run(
        ["git", "rev-parse", "main"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    track = subprocess.run(
        ["git", "rev-parse", "design"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert read_vendor_link(repo, tmp_path / "trial") is not None
    green, _, result = merge.run_trial(repo, track, trunk, tuple(READS_VENDOR))
    assert green and result.startswith("vendor linked; ")
    subprocess.run(["git", "update-ref", "-d", merge.TRIAL_REF], cwd=repo, check=True)
    assert read_status(repo) == status
    assert (vendor / "x").read_text() == "three\n"
    assert not vendor.is_symlink() and vendor.is_dir()


@pytest.mark.blocking
def test_vendor_waiting_marked(tmp_path: Path, capsys) -> None:
    """A green trial that waits on a staged file keeps the marker (F4)."""
    repo = write_repo(tmp_path)
    write_vendor(repo)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    (repo / "README.md").write_text("an edit in progress\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 0
    assert "vendor linked; " in capsys.readouterr().err
    closing = read_merge_events(repo)[-1]
    assert closing["class"] == "transient" and "waiting" in closing["summary"]
    assert "vendor linked; " in closing["summary"]


@pytest.mark.blocking
def test_vendor_outside_marked(tmp_path: Path, capsys) -> None:
    repo = write_repo(tmp_path)
    write_vendor(repo)
    write_commit(repo, "design", {"docs/design/a.md": "x\n", "control/review/design.md": "p\n"})
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 1
    assert "vendor linked; " in capsys.readouterr().err
    closing = read_merge_events(repo)[-1]
    assert closing["status"] == "refused" and "vendor linked; " in closing["summary"]


@pytest.mark.blocking
def test_vendor_not_landed_marked(tmp_path: Path, capsys, monkeypatch) -> None:
    repo = write_repo(tmp_path)
    write_vendor(repo)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
    monkeypatch.setattr(merge, "write_landing", lambda *args: ("", "why", ""))
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 0
    assert "vendor linked; " in capsys.readouterr().err
    closing = read_merge_events(repo)[-1]
    assert "not landed: why" in closing["summary"] and "vendor linked; " in closing["summary"]


@pytest.mark.blocking
def test_vendor_failed_marked(tmp_path: Path, capsys, monkeypatch) -> None:
    repo = write_repo(tmp_path)
    write_vendor(repo)
    write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})

    def raise_os_error(main: Path) -> None:
        raise OSError("no checkout")

    monkeypatch.setattr(merge, "read_checkout", raise_os_error)
    assert merge.run_merge(repo, read_settings(READS_VENDOR)) == 1
    assert "vendor linked; failed: OSError" in capsys.readouterr().err
    closing = read_merge_events(repo)[-1]
    assert closing["status"] == "error" and closing["class"] == "transient"
    assert "vendor linked; failed: OSError: no checkout" in closing["summary"]


def read_head(repo: Path) -> str:
    """Effect: `git rev-parse HEAD` in `repo`."""
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.mark.blocking
def test_vendor_trial_raises_marked(tmp_path: Path) -> None:
    """The check cannot start after the link exists: the raised error keeps the marker, and
    main's HEAD and status are unchanged (F4, F5); without a vendor folder, no marker."""
    import uuid

    missing = [f"kgme-no-such-check-{uuid.uuid4().hex}"]
    for vendored in (True, False):
        where = tmp_path / ("with" if vendored else "without")
        where.mkdir()
        repo = write_repo(where)
        if vendored:
            write_vendor(repo)
        write_commit(repo, "design", {"docs/design/canvas.md": "v1\n"})
        head, status = read_head(repo), read_status(repo)
        assert merge.run_merge(repo, read_settings(missing)) == 1
        closing = read_merge_events(repo)[-1]
        assert closing["status"] == "error" and closing["class"] == "transient"
        assert "failed: FileNotFoundError" in closing["summary"]
        assert ("vendor linked" in closing["summary"]) is vendored
        assert read_head(repo) == head and read_status(repo) == status
