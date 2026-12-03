import dataclasses
import math
import re
import statistics
import subprocess
from collections.abc import Callable
from datetime import datetime

LAST = 20
INTEGRATED = re.compile(r"^task:(?P<name>[a-z0-9-]+):integrated$")
SESSION = re.compile(r"builder session (?P<sid>[^\s:]+):")
CHARGE = re.compile(r"(\d+):(\d{2}) remaining")
CHECKS = ("gate", "review", "trial")
WARNING = "longer than the charge"


@dataclasses.dataclass(frozen=True)
class Cost:
    gate: float
    review: float
    trial: float
    count: int
    task: float | None = None
    task_count: int = 0

    @property
    def checks_minutes(self) -> float:
        return (self.gate + self.review + self.trial) / 60


@dataclasses.dataclass(frozen=True)
class Power:
    on_battery: bool
    minutes: int | None


def _at(event: dict) -> datetime:
    return datetime.fromisoformat(event["ts"])


def _seconds(start: dict, end: dict) -> float:
    return (_at(end) - _at(start)).total_seconds()


def _last(events: list[dict], test: Callable[[dict], bool]) -> dict | None:
    found = [e for e in events if test(e)]
    return found[-1] if found else None


def _gate(before: list[dict], job: str, review_at: dict) -> float | None:
    gate = _last(
        before,
        lambda e: e["job"] == job and (e["key"] or "").startswith("gate:")
        and _at(e) <= _at(review_at),
    )  # fmt: skip
    if gate is None:
        return None
    sessions = {
        m.group("sid")
        for e in before
        if e["job"] == job and e["kind"] == "note" and (m := SESSION.search(e["summary"] or ""))
    }
    earlier = [e for e in before if _at(e) < _at(gate)]
    floor = _last(earlier, lambda e: e["job"] == job)
    ended = {
        e["ref"]: e
        for e in before
        if e["kind"] == "outcome" and (e["job"] or "").startswith("tool:") and e["ref"]
    }
    spanning = [
        e
        for e in earlier
        if e["kind"] == "intent" and (e["job"] or "").startswith("tool:")
        and e["run_id"] in sessions and (floor is None or _at(e) >= _at(floor))
        and e["id"] in ended and _at(ended[e["id"]]) >= _at(gate)
    ]  # fmt: skip
    return _seconds(spanning[0], gate) if len(spanning) == 1 else None


def _measure(events: list[dict], index: int, note: dict, name: str) -> dict:
    handoff = (note["job"] or "").removeprefix("crew:")
    job = f"review:{handoff}:{name}"
    before = events[:index]
    by_id = {e["id"]: e for e in before}
    start = _last(
        before,
        lambda e: e["job"] == note["job"] and e["key"] == f"task:{name}:start"
        and e["run_id"] == note["run_id"],
    )  # fmt: skip
    outcome = _last(
        before,
        lambda e: e["job"] == job and e["kind"] == "outcome" and e["status"] == "ok"
        and (e["key"] or "").startswith("review:"),
    )  # fmt: skip
    intent = by_id.get(outcome["ref"]) if outcome is not None else None
    looped = _last(
        before,
        lambda e: e["job"] == job and e["kind"] == "outcome"
        and (e["key"] or "").startswith("loop:"),
    )  # fmt: skip
    found: dict = {}
    if intent is not None:
        found["review"] = _seconds(intent, outcome)
        gate = _gate(before, job, intent)
        if gate is not None:
            found["gate"] = gate
    if start is not None and looped is not None and _at(looped) >= _at(start):
        found["trial"] = _seconds(looped, note)
    starts = [e for e in before if e["job"] == note["job"] and e["key"] == f"task:{name}:start"]
    if start is not None and len(starts) == 1:
        found["task"] = _seconds(start, note)
    return found


def _median(rows: list[dict], name: str) -> float:
    return float(statistics.median(r[name] for r in rows))


def task_cost(events: list[dict], last: int = LAST) -> Cost | None:
    notes = [
        (i, e, m.group("name"))
        for i, e in enumerate(events)
        if (e["job"] or "").startswith("crew:") and e["kind"] == "note"
        and (m := INTEGRATED.match(e["key"] or ""))
    ][-last:]  # fmt: skip
    rows = [_measure(events, i, e, name) for i, e, name in notes]
    full = [r for r in rows if all(part in r for part in CHECKS)]
    whole = [r for r in rows if "task" in r]
    if not full:
        return None
    return Cost(
        gate=_median(full, "gate"),
        review=_median(full, "review"),
        trial=_median(full, "trial"),
        count=len(full),
        task=_median(whole, "task") if whole else None,
        task_count=len(whole),
    )


def request_line(cost: Cost | None) -> str:
    if cost is None:
        return ""
    return (
        f"A task costs about {round(cost.checks_minutes)} minutes of checks and one review "
        f"before its own work; the last {cost.count} tasks, median."
    )


def with_line(request: str, line: str) -> str:
    if not line:
        return request
    head, sep, tail = request.partition("\n")
    return f"{head}{sep or chr(10)}{line}\n{tail}"


def carry(planner: Callable[[str, int], str], line: str) -> Callable[[str, int], str]:
    return lambda request, cycle: planner(with_line(request, line), cycle)


def _tenths(value: float) -> str:
    return f"{math.floor(value * 10 + 0.5) / 10:.1f}"


def building(start) -> int:
    return len([n for n in [*start.build, *start.resume] if n not in start.waiting])


def power_text(power: Power | None) -> str:
    if power is None:
        return "power unknown"
    if not power.on_battery:
        return "on mains power"
    if power.minutes is None:
        return "on battery, no charge estimate"
    return f"on battery, {power.minutes} min of charge"


def outlasts(power: Power | None, minutes: float | None) -> bool:
    return (
        power is not None and power.on_battery and power.minutes is not None
        and minutes is not None and minutes > power.minutes
    )  # fmt: skip


def forecast_line(tasks: int, gated: int, cost: Cost | None, power: Power | None) -> str:
    counted = f"{tasks} tasks to build, {gated} to gate"
    if cost is None or cost.task is None:
        told, minutes = "hours unknown", None
    else:
        minutes = (tasks * cost.task + gated * cost.trial) / 60
        told = (
            f"{_tenths(minutes / 60)} hours "
            f"({round(cost.task / 60)} min a task, last {cost.task_count})"
        )
    warning = f"; {WARNING}" if outlasts(power, minutes) else ""
    return f"kgme crew forecast: {counted}; {told}; {power_text(power)}{warning}"


def parse_power(text: str) -> Power | None:
    if "drawing from" not in text:
        return None
    on_battery = "'Battery Power'" in text
    charge = CHARGE.search(text) if on_battery else None
    minutes = int(charge.group(1)) * 60 + int(charge.group(2)) if charge else None
    return Power(on_battery, minutes)


def read_power() -> Power | None:
    try:
        done = subprocess.run(
            ["pmset", "-g", "batt"], capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_power(done.stdout) if done.returncode == 0 else None
