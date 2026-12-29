import argparse
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from brieftools import SETTINGS
from capturetools import run_daily, write_vault
from clocktools import ZONE, freeze

from kgme import brief_io, brief_read, daily, daily_io, events, ledger
from kgme.commands import brief as brief_command
from kgme.commands import daily as daily_command

pytestmark = pytest.mark.blocking

MACHINES = ("America/Denver", "Asia/Tokyo", "America/Los_Angeles")
DAY = "2026-10-22"
NEXT = "2026-10-23"
LATE = datetime(2026, 10, 22, 23, 30, tzinfo=ZONE)
EARLY = LATE + timedelta(hours=1)
LATE_UTC = "2026-10-23T06:30:00+00:00"
EARLY_UTC = "2026-10-23T07:30:00+00:00"
DATED = (("docs/handoff/done/done.md", "completed"), ("docs/audit/report.md", "created"))
COMMANDS = ((daily_command, daily_io, "run_daily"), (brief_command, brief_io, "run_brief"))


@pytest.fixture(params=MACHINES)
def machine(request):
    before = os.environ.get("TZ")
    try:
        os.environ["TZ"] = request.param
        time.tzset()
        yield request.param
    finally:
        if before is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = before
        time.tzset()


def plant(base: Path, at: datetime, summary: str) -> dict:
    ts = at.astimezone().isoformat(timespec="milliseconds")
    event = events.make_event(source="human", actor="test", kind="note", summary=summary, ts=ts)
    ledger.append(event, ledger.read_base_dirs(SETTINGS, base))
    return event


def drafted(base: Path, day: str) -> str:
    assert run_daily(base, day) == 0
    return (base / "memory" / "daily" / f"{day}.md").read_text()


def write_dated(base: Path, value: str) -> None:
    for rel, field in DATED:
        path = base / rel
        text = path.read_text()
        stamped = f"{field}: {DAY}T10:00:00-07:00"
        assert stamped in text
        path.write_text(text.replace(stamped, f"{field}: {value}"))


def test_an_event_is_in_the_note_of_its_day_in_his_zone(machine, tmp_path, monkeypatch) -> None:
    freeze(monkeypatch)
    base = write_vault(tmp_path, DAY)
    plant(base, LATE, "half past eleven")
    plant(base, EARLY, "half past midnight")
    first = drafted(base, DAY)
    assert "half past eleven" in first and "half past midnight" not in first
    second = drafted(base, NEXT)
    assert "half past midnight" in second and "half past eleven" not in second


@pytest.mark.parametrize(
    ("value", "day"), [(LATE_UTC, DAY), (EARLY_UTC, NEXT), (DAY, DAY), (NEXT, NEXT)]
)
def test_a_report_and_a_handoff_are_dated_in_his_zone(
    machine, value, day, tmp_path, monkeypatch
) -> None:
    freeze(monkeypatch)
    base = write_vault(tmp_path, DAY)
    write_dated(base, value)
    plant(base, LATE, "one")
    plant(base, EARLY, "two")
    for asked in (DAY, NEXT):
        text = drafted(base, asked)
        assert ("- HANDOFF-0899 done:" in text) == (asked == day)
        assert ("- AUDIT-0900:" in text) == (asked == day)


def test_an_event_whose_ts_is_no_instant_does_not_stop_the_draft(tmp_path, monkeypatch) -> None:
    freeze(monkeypatch)
    base = write_vault(tmp_path, DAY)
    event = plant(base, LATE, "the good one")
    where = next((base / "logs" / "ledger").glob("*.jsonl"))
    bad = {**event, "id": events.new_ulid(), "ts": f"{DAY} at noon", "summary": "the bad one"}
    with where.open("a") as handle:
        handle.write(json.dumps(bad) + "\n")
    text = drafted(base, DAY)
    assert "the good one" in text and "the bad one" not in text


@pytest.mark.parametrize(("command", "module", "name"), COMMANDS)
@pytest.mark.parametrize(("at", "day"), [(LATE, DAY), (EARLY, NEXT)])
def test_the_default_day_is_today_in_his_zone(
    machine, command, module, name, at, day, monkeypatch
) -> None:
    freeze(monkeypatch, at)
    asked = []
    monkeypatch.setattr(module, name, lambda date, *rest: asked.append(date) or 0)
    assert command.run(argparse.Namespace(date=None, dry_run=True)) == 0
    assert asked == [day]


@pytest.mark.parametrize(
    ("value", "day"),
    [
        (LATE_UTC, DAY),
        (EARLY_UTC, NEXT),
        ("2026-10-23T06:30:00Z", DAY),
        (DAY, DAY),
        (f"{DAY}T10:00:00", None),
        ("2026-02-30", None),
        ("0001-01-01T00:00:00+00:00", None),
        ("soon", None),
        ("", None),
        (None, None),
        (20261022, None),
    ],
)
def test_the_day_of_a_value(value, day) -> None:
    assert brief_read.day_in(value, ZONE) == day


def test_the_pure_half_imports_no_effects_module() -> None:
    assert not hasattr(daily, "brief_read")
