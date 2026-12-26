import dataclasses
import signal
import threading
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from kgme import crew, crew_io, events, ledger
from tests.test_crew_run import bin_with_fake_codex, fixture_main, stub_gate, stub_task, unit_id

pytestmark = pytest.mark.blocking

VM_STAT = (
    "Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
    "Pages free:                               65536.\n"
    "Pages active:                            900000.\n"
    "Pages inactive:                          131072.\n"
    "Pages speculative:                        65536.\n"
    "Pages wired down:                        100000.\n"
)


def write_crew(tmp_path: Path, monkeypatch, tag: str, **limits):
    monkeypatch.setenv("PATH", bin_with_fake_codex(tmp_path))
    h = unit_id(tag)
    main, settings, places = fixture_main(tmp_path, h)
    dirs = dataclasses.replace(places.dirs, ledger=tmp_path / "ledger", trace=tmp_path / "trace")
    places = dataclasses.replace(places, dirs=dirs)
    settings["crew"] |= {"room_wait_minutes": 0, "max_width": 3} | limits
    return h, main, settings, places


def plan_for(h: str) -> str:
    tasks = "".join(
        f"\n## Task: {name}\noutputs: `kgme/toy_{name}.py`\nacceptance: `true`\n"
        f"harness: claude\nmodel: claude-toy\nafter:\nModule {name}.\n"
        for name in ("a", "b")
    )
    return f"# Plan: {h}\n{tasks}"


def run_toy(made, run_task) -> int:
    h, main, settings, places = made
    return crew_io.run_crew(
        h, main, settings, places, [], None, planner=lambda request, cycle: plan_for(h),
        run_task=run_task, merge_gate=stub_gate(), stall=timedelta(seconds=5),
    )  # fmt: skip


def read_keys(made, suffix: str) -> list[str]:
    h, _, _, places = made
    rows = ledger.read(places.dirs, stream="ledger")
    return [e["key"] for e in rows if e["job"] == f"crew:{h}" and e["key"].endswith(suffix)]


def write_gate_note(made, seconds: int, minutes_ago: float, tail: str = "") -> None:
    event = events.make_event(
        source="kgme", actor="kgme.review", kind="note", job="review:HANDOFF-0900",
        key="gate:HANDOFF-0900:1",
        summary=f"review:HANDOFF-0900 gate green failing=0{tail} seconds={seconds}",
    )  # fmt: skip
    at = datetime.now().astimezone() - timedelta(minutes=minutes_ago)
    ledger.append(event | {"ts": at.isoformat(timespec="milliseconds")}, made[3].dirs)


def count_running(made_task):
    lock, seen = threading.Lock(), {"now": 0, "most": 0}

    def run_task(*args):
        with lock:
            seen["now"] += 1
            seen["most"] = max(seen["most"], seen["now"])
        try:
            return made_task(*args)
        finally:
            with lock:
                seen["now"] -= 1

    return run_task, seen


def test_free_memory_is_read_from_vm_stat() -> None:
    assert crew.parse_free_memory(VM_STAT) == 4.0
    assert crew.parse_free_memory("") is None
    assert crew.parse_free_memory(VM_STAT.replace("Pages inactive", "Pages idle")) is None


def test_the_room_rule_case_by_case() -> None:
    limits = crew.read_crew({"crew": {"min_free_gb": 4, "max_gate_seconds": 600}})
    assert crew.room_refusal(limits, 0, 4.0, 600) == ""
    assert crew.room_refusal(limits, 0, 4.0, None) == ""
    assert "3.9 GB of memory free, under the 4.0 GB" in crew.room_refusal(limits, 0, 3.9, None)
    assert "under the 8.0 GB" in crew.room_refusal(limits, 1, 7.0, None)
    assert "could not be read" in crew.room_refusal(limits, 0, None, None)
    assert "601s, over the 600s" in crew.room_refusal(limits, 0, 9.0, 601)


def test_without_the_keys_nothing_is_read_and_nothing_waits(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(crew_io, "read_free_memory", lambda: pytest.fail("memory was read"))
    monkeypatch.setattr(crew_io, "read_last_gate", lambda room: pytest.fail("a gate was read"))
    made = write_crew(tmp_path, monkeypatch, "W1")
    assert run_toy(made, stub_task({})) == 0
    assert read_keys(made, ":integrated") == ["task:a:integrated", "task:b:integrated"]


def test_with_memory_under_the_limit_no_task_starts_and_the_reason_is_printed(
    tmp_path, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(crew_io, "read_free_memory", lambda: 1.0)
    made = write_crew(tmp_path, monkeypatch, "W2", min_free_gb=4)
    assert run_toy(made, lambda *a: pytest.fail("a task started")) == 1
    out, err = capsys.readouterr()
    assert "task a waits: 1.0 GB of memory free, under the 4.0 GB limit" in out
    assert "stopped before task a" in err and "run it again to continue" in err
    assert read_keys(made, ":start") == []
    rows = ledger.read(made[3].dirs, stream="ledger")
    closing = [e for e in rows if e["job"] == f"crew:{made[0]}" and e["kind"] == "outcome"]
    assert len(closing) == 1 and closing[0]["class"] == "blocking"
    assert "wait exhausted" in closing[0]["summary"]


def test_a_long_gate_leaves_the_window_before_the_wait_ends() -> None:
    limits = crew.read_crew({"crew": {}})
    assert limits["room_wait_minutes"] >= limits["gate_window_minutes"]


def test_a_task_waits_until_there_is_room(tmp_path, monkeypatch, capsys) -> None:
    free = iter([1.0, 1.0])
    monkeypatch.setattr(crew_io, "read_free_memory", lambda: next(free, 64.0))
    monkeypatch.setattr(crew_io, "ROOM_POLL_SECONDS", 0.01)
    made = write_crew(tmp_path, monkeypatch, "W3", min_free_gb=4, room_wait_minutes=5)
    assert run_toy(made, stub_task({})) == 0
    assert capsys.readouterr().out.count("task a waits") == 1


@pytest.mark.parametrize(
    ("minutes_ago", "tail", "starts"), [(1, "", 0), (120, "", 2), (1, " scope=documents", 2)]
)
def test_a_long_last_gate_holds_a_task_while_it_is_recent_and_whole(
    tmp_path, monkeypatch, minutes_ago: float, tail: str, starts: int
) -> None:
    made = write_crew(tmp_path, monkeypatch, f"W4{starts}{len(tail)}", max_gate_seconds=600)
    write_gate_note(made, 900, minutes_ago, tail)
    run_toy(made, stub_task({}))
    assert len(read_keys(made, ":start")) == starts


def test_two_tasks_build_at_the_same_time_under_a_ceiling_of_two(tmp_path, monkeypatch) -> None:
    made = write_crew(tmp_path, monkeypatch, "W5", parallel=2)
    both, build = threading.Barrier(2, timeout=60), stub_task({})

    def run_task(*args):
        both.wait()
        return build(*args)

    assert run_toy(made, run_task) == 0
    assert read_keys(made, ":integrated") == ["task:a:integrated", "task:b:integrated"]


def test_room_for_one_task_holds_the_second_under_a_ceiling_of_two(
    tmp_path, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(crew_io, "read_free_memory", lambda: 5.0)
    made = write_crew(tmp_path, monkeypatch, "W6", parallel=2, min_free_gb=4)
    run_task, seen = count_running(stub_task({}))
    assert run_toy(made, run_task) == 0
    assert seen["most"] == 1
    assert "task b waits: 5.0 GB of memory free, under the 8.0 GB limit" in capsys.readouterr().out
    assert read_keys(made, ":integrated") == ["task:a:integrated", "task:b:integrated"]


def test_a_halted_task_beside_a_green_one_is_quarantined_alone(tmp_path, monkeypatch) -> None:
    made = write_crew(tmp_path, monkeypatch, "W7", parallel=2)
    run_toy(made, stub_task({"a": "halted"}))
    assert read_keys(made, ":integrated") == ["task:b:integrated"]


def test_an_error_in_one_build_is_raised_after_the_others_end() -> None:
    ended = []

    def bad() -> dict:
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        crew_io.run_builds([bad, lambda: ended.append(1) or {}], lambda threads: None)
    assert ended == [1]


def test_an_interrupt_stops_every_build(monkeypatch) -> None:
    released, stopped = threading.Event(), []

    def interrupts() -> dict:
        signal.raise_signal(signal.SIGINT)
        released.wait(60)
        return {}

    def stop(threads) -> None:
        stopped.append(len(threads))
        released.set()

    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        with pytest.raises(KeyboardInterrupt):
            crew_io.run_builds([interrupts, lambda: released.wait(60) and {}], stop)
    finally:
        signal.signal(signal.SIGINT, previous)
    assert stopped == [2]


def test_an_interrupt_while_a_build_starts_stops_every_build(monkeypatch) -> None:
    def interrupted(thread: threading.Thread) -> None:
        lock = threading.Lock()
        with lock:
            lock.release()
            raise KeyboardInterrupt

    monkeypatch.setattr(threading.Thread, "start", interrupted)
    stopped = []
    with pytest.raises(KeyboardInterrupt):
        crew_io.run_builds([dict, dict], lambda threads: stopped.append(len(threads)))
    assert stopped == [2]


def test_a_build_that_cannot_start_is_no_interrupt(monkeypatch) -> None:
    def refused(thread: threading.Thread) -> None:
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(threading.Thread, "start", refused)
    with pytest.raises(RuntimeError, match="can't start new thread"):
        crew_io.run_builds([dict, dict], lambda threads: pytest.fail("no one interrupted"))


def test_a_codex_task_gets_no_supervisor_turn_once_the_crew_stops(tmp_path, monkeypatch) -> None:
    made = write_crew(tmp_path, monkeypatch, "W8")
    h, main, settings, places = made
    task = crew.Task(h, "a", ("kgme/toy_a.py",), "true", "codex", "toy")
    said = []
    monkeypatch.setattr(crew_io, "run_codex_cycle", lambda *a: said.append("ran") or ("done", ""))
    monkeypatch.setattr(
        crew_io.loop, "run_loop", lambda *a, **more: said.append(more["after_exit"](None))
    )
    stopping = threading.Event()
    args = (main, settings, places, task, tmp_path, "R", None, [], None, timedelta(seconds=5))
    crew_io.run_task_in_loop(*args, stopping=stopping)
    stopping.set()
    crew_io.run_task_in_loop(*args, stopping=stopping)
    assert said == ["ran", ("done", ""), ("halted", "the crew was stopped")]
