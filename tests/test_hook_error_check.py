import json
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from kgme import cli, review_io

INSTANT = "2026-12-18T12:00:00.000-08:00"
OLDER = "2026-12-18T11:59:59.000-08:00"
NEWER = "2026-12-18T12:00:01-0800"


def errors_file(tmp_path: Path, *stamps: str) -> Path:
    path = tmp_path / "hook-errors.jsonl"
    path.write_text("".join(json.dumps({"ts": ts, "error": "fixture"}) + "\n" for ts in stamps))
    return path


@pytest.mark.blocking
def test_one_line_older_than_the_instant_is_green(tmp_path: Path, capsys) -> None:
    path = errors_file(tmp_path, OLDER)
    assert review_io.run_hook_errors(path, datetime.fromisoformat(INSTANT)) == 0
    assert "older" in capsys.readouterr().out


@pytest.mark.blocking
def test_one_line_newer_than_the_instant_is_red(tmp_path: Path) -> None:
    path = errors_file(tmp_path, OLDER, NEWER)
    assert review_io.run_hook_errors(path, datetime.fromisoformat(INSTANT)) == 1


@pytest.mark.blocking
def test_no_instant_and_one_line_is_red(tmp_path: Path) -> None:
    assert review_io.run_hook_errors(errors_file(tmp_path, OLDER), None) == 1


@pytest.mark.blocking
def test_no_file_and_an_empty_file_are_green(tmp_path: Path) -> None:
    assert review_io.run_hook_errors(tmp_path / "absent.jsonl", None) == 0
    assert review_io.run_hook_errors(errors_file(tmp_path), None) == 0


@pytest.mark.blocking
def test_a_line_without_a_readable_instant_is_red(tmp_path: Path) -> None:
    path = tmp_path / "hook-errors.jsonl"
    path.write_text("not json\n")
    assert review_io.run_hook_errors(path, datetime.fromisoformat(INSTANT)) == 1


@pytest.mark.blocking
def test_the_command_reads_the_instant_it_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = errors_file(tmp_path, OLDER)
    monkeypatch.setattr(review_io, "hook_errors_path", lambda settings, base: path)
    assert cli.main(["hook-errors", "--since", INSTANT]) == 0
    assert cli.main(["hook-errors"]) == 1


@pytest.mark.blocking
def test_an_instant_without_an_offset_is_refused(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(review_io, "hook_errors_path", lambda settings, base: tmp_path / "x")
    assert cli.main(["hook-errors", "--since", "2026-12-18T12:00:00"]) == 2
    assert cli.main(["hook-errors", "--since", "yesterday"]) == 2


@pytest.mark.blocking
def test_the_gate_passes_the_instant_to_make(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[list[str]] = []

    def fake_run(argv, **kwargs):
        seen.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(review_io, "run_tree_snapshot", lambda root: "")
    monkeypatch.setattr(review_io.subprocess, "run", fake_run)
    review_io.run_make_check(tmp_path, since=INSTANT)
    review_io.run_make_check(tmp_path)
    assert seen == [["make", "check", f"HOOK_ERRORS_SINCE={INSTANT}"], ["make", "check"]]
