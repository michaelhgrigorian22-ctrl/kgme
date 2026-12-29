import json
from pathlib import Path

import pytest
from sessionnotes import read_session_note

from kgme import config, events, ledger, session

pytestmark = pytest.mark.blocking


@pytest.fixture
def dirs(tmp_path: Path) -> ledger.Dirs:
    return ledger.Dirs(tmp_path / "ledger", tmp_path / "trace", ())


def write_run_note(base: Path, dirs: ledger.Dirs, run: str) -> str:
    record = {
        "level": "tight",
        "settings_sha256": session.sha256_text("the same settings in every run"),
        "argv": ["claude", "--settings", f"sessions/{run}/tight.json"],
        "model": "m",
    }
    return session.write_note(record, base, config.read_config(), run, dirs)


def test_the_note_is_found_when_another_runs_note_comes_later(tmp_path, dirs) -> None:
    own, other = events.new_ulid(), events.new_ulid()
    written = write_run_note(tmp_path, dirs, own)
    write_run_note(tmp_path, dirs, other)
    note = read_session_note(dirs, own)
    assert note["id"] == written
    saved = json.loads(ledger.read_payload(tmp_path, note)[0])
    assert saved["argv"] == ["claude", "--settings", f"sessions/{own}/tight.json"]


def test_the_note_is_found_when_another_runs_note_comes_earlier(tmp_path, dirs) -> None:
    own, other = events.new_ulid(), events.new_ulid()
    write_run_note(tmp_path, dirs, other)
    written = write_run_note(tmp_path, dirs, own)
    assert read_session_note(dirs, own)["id"] == written


def test_no_note_is_found_when_only_other_runs_left_notes(tmp_path, dirs) -> None:
    own = events.new_ulid()
    write_run_note(tmp_path, dirs, events.new_ulid())
    write_run_note(tmp_path, dirs, events.new_ulid())
    with pytest.raises(LookupError, match=f"no session note of run {own}"):
        read_session_note(dirs, own)


def test_the_newest_of_several_notes_of_one_run_is_returned(tmp_path, dirs) -> None:
    own = events.new_ulid()
    write_run_note(tmp_path, dirs, own)
    first = read_session_note(dirs, own)
    newest = ledger.append({**first, "id": events.new_ulid()}, dirs)
    write_run_note(tmp_path, dirs, events.new_ulid())
    assert read_session_note(dirs, own)["id"] == newest


def test_an_event_of_the_same_run_from_another_job_is_not_its_note(tmp_path, dirs) -> None:
    own = events.new_ulid()
    written = write_run_note(tmp_path, dirs, own)
    ledger.append(
        events.make_event(
            source="kgme", actor="test", kind="note", job="other", run_id=own, summary="other"
        ),
        dirs,
    )
    assert read_session_note(dirs, own)["id"] == written
