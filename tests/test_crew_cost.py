import ast
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from kgme import conductor, crew_cost, crew_io, crew_resume, events, ledger
from tests import test_crew_run as toy

pytestmark = pytest.mark.blocking

BASE = datetime.fromisoformat("2026-12-02T10:00:00.000-08:00")


def _event(n: int, at: float, kind: str, job: str, key: str, ref: str | None = None, **more):
    stamp = (BASE + timedelta(seconds=at)).isoformat(timespec="milliseconds")
    return {
        "id": f"E{n:05d}",
        "ts": stamp,
        "run_id": more.pop("run_id", "R1"),
        "kind": kind,
        "status": more.pop("status", None),
        "job": job,
        "key": key,
        "ref": ref,
        "summary": more.pop("summary", ""),
    }


def _task(
    n: int,
    name: str,
    at: float,
    gate: int,
    review: int,
    trial: int,
    build: int,
    session: str | None = "S",
    stranger: bool = False,
    same: str = "",
    looped: bool = True,
):
    unit = f"HANDOFF-0900:{name}"
    job = f"review:{unit}"
    base = n * 100
    t = at
    rows = [_event(base, t, "note", "crew:HANDOFF-0900", f"task:{name}:start")]
    if session is not None:
        said = f"loop {unit} builder session {session}: its hook events carry this run id"
        rows.append(_event(base + 7, t, "note", job, f"loop:{unit}:L", summary=said))
    t += build
    sid = session or "S"
    call = _event(base + 1, t, "intent", "tool:Bash", f"toolu_{n}", run_id=sid)
    rows.append(call)
    t += gate
    if stranger:
        rows.append(_event(base + 8, t - 1, "intent", "tool:Bash", f"toolu_x{n}", run_id="X"))
    if same:
        other = _event(base + 10, t - 1, "intent", "tool:Bash", f"toolu_y{n}", run_id=sid)
        ends = t - 0.5 if same == "short" else t + 0.5
        done = _event(base + 11, ends, "outcome", "tool:Bash", other["key"], other["id"])
        rows += [other, done]
    rows.append(_event(base + 2, t, "note", job, f"gate:{unit}:1"))
    intent = _event(base + 3, t + 1, "intent", job, f"review:{unit}:abc")
    rows.append(intent)
    t += 1 + review
    rows.append(
        _event(base + 4, t, "outcome", job, f"review:{unit}:abc", intent["id"], status="ok")
    )
    rows.append(_event(base + 9, t, "outcome", "tool:Bash", call["key"], call["id"], run_id=sid))
    t += 1
    if looped:
        rows.append(_event(base + 5, t, "outcome", job, f"loop:{unit}:L", status="ok"))
    t += trial
    rows.append(_event(base + 6, t, "note", "crew:HANDOFF-0900", f"task:{name}:integrated"))
    return rows, t


def _ledger(specs, **more):
    rows, at = [], 0.0
    for n, spec in enumerate(specs, start=1):
        made, at = _task(n, f"t{n}", at + 10, *spec, **more)
        rows += made
    return rows


SPECS = [
    (600, 120, 300, 900),
    (700, 180, 360, 600),
    (800, 240, 420, 300),
    (900, 300, 480, 1200),
    (1000, 360, 540, 60),
]


def test_cost_on_five_tasks_gives_their_medians_and_the_count():
    cost = crew_cost.task_cost(_ledger(SPECS))
    assert cost is not None
    assert (cost.gate, cost.review, cost.trial, cost.count) == (800, 240, 420, 5)


def test_a_tool_call_from_another_session_never_times_the_gate():
    cost = crew_cost.task_cost(_ledger(SPECS, stranger=True))
    assert cost is not None
    assert cost.gate == 800


def test_a_call_of_the_same_builder_that_ends_before_the_gate_never_times_it():
    cost = crew_cost.task_cost(_ledger(SPECS, same="short"))
    assert cost is not None
    assert cost.gate == 800


def test_two_calls_of_the_same_builder_across_the_gate_leave_it_unknown():
    assert crew_cost.task_cost(_ledger(SPECS, same="long")) is None
    rows = _ledger(SPECS[:2])
    made, _ = _task(9, "t9", 99999, 5, 5, 5, 5, same="long")
    cost = crew_cost.task_cost(rows + made)
    assert cost is not None
    assert (cost.gate, cost.count) == (650, 2)


def test_a_task_with_no_loop_outcome_has_no_trial_and_is_not_counted():
    assert crew_cost.task_cost(_ledger(SPECS, looped=False)) is None
    rows = _ledger(SPECS[:2])
    made, _ = _task(9, "t9", 99999, 5, 5, 5, 5, looped=False)
    cost = crew_cost.task_cost(rows + made)
    assert cost is not None
    assert (cost.trial, cost.count) == (330, 2)


def test_a_task_whose_gate_cannot_be_timed_is_not_counted():
    rows = _ledger(SPECS[:2])
    made, _ = _task(9, "t9", 99999, 5, 5, 5, 5, session=None)
    cost = crew_cost.task_cost(rows + made)
    assert cost is not None
    assert (cost.gate, cost.count) == (650, 2)
    assert crew_cost.task_cost(made) is None


def test_a_task_started_in_two_runs_is_left_out_of_the_whole_task_median():
    rows = _ledger(SPECS[:3])
    again = _event(1, 15, "note", "crew:HANDOFF-0900", "task:t1:start", run_id="R0")
    cost = crew_cost.task_cost([again, *rows])
    assert cost is not None
    assert cost.count == 3
    assert cost.task_count == 2


def test_the_forecast_counts_only_the_tasks_a_builder_will_build():
    start = crew_resume.Start(
        done={"a": "x"},
        waiting=["d"],
        gate={"b": (None, {})},
        resume={"c": (None, {})},
        build=["d", "e"],
    )
    cost = crew_cost.Cost(gate=300, review=120, trial=600, count=5, task=1800, task_count=5)
    line = crew_cost.forecast_line(crew_cost.building(start), len(start.gate), cost, None)
    assert "2 tasks to build, 1 to gate" in line
    assert "; 1.2 hours" in line


def test_the_whole_recorded_forecast_survives_the_longest_id_and_mark(monkeypatch):
    longest = "c" * 32
    monkeypatch.setenv("KGME_CONDUCTOR", longest)
    handoff = "HANDOFF-" + "9" * 40
    cost = crew_cost.Cost(gate=1, review=1, trial=99999, count=20, task=99999, task_count=20)
    line = crew_cost.forecast_line(99, 99, cost, crew_cost.Power(True, 999))
    summary = crew_io._event(handoff, "R", "note", "forecast", None, line)["summary"]
    assert len(handoff) == 48
    assert summary == line + conductor.mark(longest)
    assert line.endswith(f"on battery, 999 min of charge; {crew_cost.WARNING}")
    assert "99 tasks to build, 99 to gate; 5499.9 hours" in line
    assert len(summary) <= events.MAX_SUMMARY_CHARS


def test_a_crew_start_prints_and_records_the_forecast_before_any_builder(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("PATH", toy.bin_with_fake_codex(tmp_path))
    monkeypatch.setattr(crew_io, "read_power", lambda: crew_cost.Power(True, 40))
    monkeypatch.setattr(
        crew_cost,
        "task_cost",
        lambda events, last=20: crew_cost.Cost(300, 120, 180, 5, 3600, 5),
    )
    h = toy.unit_id("F")
    main, settings, places = toy.fixture_main(tmp_path, h)
    asked, seen = [], []

    def run_task(main, settings, places, task, ws, run, parent, arbiters, template, stall):
        seen.append([e["key"] for e in ledger.read(places.dirs, stream="ledger")])
        return {"status": "halted", "reason": "stub", "audits": [], "cycles": 1}

    crew_io.run_crew(
        h,
        main,
        settings,
        places,
        [],
        None,
        planner=lambda r, c: asked.append(r) or toy.PLAN_GOOD.replace(toy.HANDOFF, h),
        run_task=run_task,
        merge_gate=toy.stub_gate(),
    )
    screen = capsys.readouterr().out
    assert "A task costs about 10 minutes of checks" in asked[0]
    line = (
        "kgme crew forecast: 3 tasks to build, 0 to gate; 3.0 hours (60 min a task, last 5); "
        "on battery, 40 min of charge; longer than the charge"
    )
    assert line in screen
    notes = [
        e["summary"]
        for e in ledger.read(places.dirs, stream="ledger")
        if e["job"] == f"crew:{h}" and e["key"] == "forecast"
    ]
    assert notes == [line]
    assert seen and "forecast" in seen[0]


def test_cost_on_an_empty_ledger_is_none_and_the_line_is_left_out():
    assert crew_cost.task_cost([]) is None
    assert crew_cost.request_line(None) == ""
    request = crew_io.planner_request("HANDOFF-0900", "", "", [], "", 1)
    assert crew_cost.with_line(request, "") == request


def test_cost_keeps_the_last_twenty_tasks():
    cost = crew_cost.task_cost(_ledger([(60, 60, 60, 60)] * 3 + [(600, 60, 60, 60)] * 20))
    assert cost is not None
    assert (cost.gate, cost.count) == (600, 20)


def test_the_planners_request_carries_the_cost_line():
    cost = crew_cost.task_cost(_ledger(SPECS))
    line = crew_cost.request_line(cost)
    assert line.startswith("A task costs about 24 minutes of checks and one review")
    assert "the last 5 tasks, median" in line
    asked = []
    planner = crew_cost.carry(lambda request, cycle: asked.append(request) or "", line)
    planner(crew_io.planner_request("HANDOFF-0900", "", "", [], "", 1), 1)
    assert line in asked[0]
    assert asked[0].startswith("Plan HANDOFF-0900")


def test_forecast_for_three_tasks_at_fifteen_minutes_reads_point_eight_hours():
    cost = crew_cost.Cost(gate=300, review=120, trial=180, count=5, task=900, task_count=5)
    line = crew_cost.forecast_line(3, 0, cost, crew_cost.Power(False, None))
    assert line.startswith("kgme crew forecast: 3 tasks to build")
    assert "; 0.8 hours" in line
    assert "on mains power" in line
    assert "longer than the charge" not in line


def test_forecast_on_battery_longer_than_the_charge_carries_the_warning():
    cost = crew_cost.Cost(gate=300, review=120, trial=180, count=5, task=3600, task_count=5)
    line = crew_cost.forecast_line(3, 0, cost, crew_cost.Power(True, 40))
    assert "; 3.0 hours" in line
    assert line.endswith("on battery, 40 min of charge; longer than the charge")


def test_forecast_with_no_cost_and_unknown_power_still_reads():
    line = crew_cost.forecast_line(2, 0, None, None)
    assert "2 tasks to build" in line
    assert "hours unknown" in line
    assert "power unknown" in line


def test_power_is_parsed_from_pmset_text():
    battery = (
        "Now drawing from 'Battery Power'\n"
        " -InternalBattery-0\t44%; discharging; 1:02 remaining present: true\n"
    )
    mains = (
        "Now drawing from 'AC Power'\n"
        " -InternalBattery-0\t80%; charging; 0:40 remaining present: true\n"
    )
    unknown = (
        "Now drawing from 'Battery Power'\n"
        " -InternalBattery-0\t44%; discharging; (no estimate) present: true\n"
    )
    assert crew_cost.parse_power(battery) == crew_cost.Power(True, 62)
    assert crew_cost.parse_power(mains) == crew_cost.Power(False, None)
    assert crew_cost.parse_power(unknown) == crew_cost.Power(True, None)
    assert crew_cost.parse_power("") is None


@pytest.mark.blocking
def test_crew_cost_imports_no_subprocess():
    tree = ast.parse(Path(crew_cost.__file__).read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    assert "subprocess" not in imported
    assert not hasattr(crew_cost, "read_power")


def test_the_suite_never_reads_the_real_power():
    assert crew_io.read_power() == crew_cost.Power(False, None)
