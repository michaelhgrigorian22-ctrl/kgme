import importlib.util
import os
import time
from datetime import UTC, datetime

import pytest
from clocktools import freeze

from kgme import brief_io, config, daily_io, events, paths

pytestmark = pytest.mark.blocking

MACHINES = ("America/Denver", "Asia/Tokyo", "America/Los_Angeles")
AT = datetime(2026, 10, 23, 6, 30, tzinfo=UTC)
DAYS = {"America/Los_Angeles": "2026-10-22", "Asia/Tokyo": "2026-10-23"}
GIVEN = "2026-02-03"
EXIT = 3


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


def daily_call(date: str, settings: dict, dry_run: bool) -> tuple:
    return (date, paths.root(), settings, None, dry_run)


def brief_call(date: str, settings: dict, dry_run: bool) -> tuple:
    return (date, dry_run, paths.root(), settings)


JOBS = (("daily", daily_io, "run_daily", daily_call), ("brief", brief_io, "run_brief", brief_call))


def load_job(name: str):
    where = paths.root() / "jobs" / name / "run.py"
    spec = importlib.util.spec_from_file_location(f"job_{name}", where)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_job(monkeypatch, job: tuple, zone: str, argv: list[str]) -> tuple[list, dict]:
    name, module, function, _ = job
    settings = {"brief": {"timezone": zone}}
    reads, calls = [], []
    entry = load_job(name)
    freeze(monkeypatch, AT)
    monkeypatch.setattr(entry, "datetime", events.datetime, raising=False)
    monkeypatch.setattr(config, "read_config", lambda: reads.append(zone) or settings)
    monkeypatch.setattr(module, function, lambda *args: calls.append(args) or EXIT)
    assert entry.main(argv) == EXIT
    assert reads == [zone]
    return calls, settings


@pytest.mark.parametrize("job", JOBS, ids=lambda job: job[0])
def test_the_default_day_follows_the_config_and_not_the_machine(machine, job, monkeypatch) -> None:
    for zone, day in DAYS.items():
        calls, settings = run_job(monkeypatch, job, zone, ["--dry-run"])
        assert calls == [job[3](day, settings, True)]


@pytest.mark.parametrize("job", JOBS, ids=lambda job: job[0])
def test_a_given_date_passes_through(machine, job, monkeypatch) -> None:
    calls, settings = run_job(monkeypatch, job, "America/Los_Angeles", ["--date", GIVEN])
    assert calls == [job[3](GIVEN, settings, False)]
