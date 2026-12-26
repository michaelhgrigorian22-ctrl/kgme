import argparse
import dataclasses
import os
import signal
import subprocess
import time

import pytest

from kgme import approve, crew_io, crew_resume, events, ledger, review, review_io, workspace
from kgme.crew import Task
from tests.test_crew_run import GIT, HANDOFF, bin_with_fake_codex, fixture_main, unit_id

pytestmark = pytest.mark.blocking

FIELDS = "acceptance: `true`\nharness: claude\nmodel: claude-toy\nafter:\n"
PLAN = (
    f"# Plan: {HANDOFF}\n\n"
    f"## Task: a\noutputs: `kgme/toy_a.py`\n{FIELDS}Module a.\n\n"
    f"## Task: b\noutputs: `kgme/toy_b.py`\n{FIELDS}Module b.\n"
)


def write_toy(tmp_path, monkeypatch, tag):
    monkeypatch.setenv("PATH", bin_with_fake_codex(tmp_path))
    h = unit_id(tag)
    main, settings, places = fixture_main(tmp_path, h)
    dirs = dataclasses.replace(places.dirs, ledger=tmp_path / "ledger", trace=tmp_path / "trace")
    return h, main, settings, dataclasses.replace(places, dirs=dirs)


def write_pass(places, task, patch):
    name = f"{task.handoff}:{task.name}"
    sha = review_io.sha256_text(patch)
    ledger.append(
        events.make_event(
            source="kgme",
            actor="kgme.review",
            kind="outcome",
            status="ok",
            job=f"review:{name}",
            key=f"review:{name}:{sha[:16]}",
            summary=review.summary_line(name, 1, "PASS", sha, [], "AUDIT-0001"),
        ),
        places.dirs,
    )


def interrupt():
    os.kill(os.getpid(), signal.SIGINT)
    time.sleep(5)


def stub_builder(built, stop=()):
    def run_task(main, settings, places, task, ws, run, parent, arbiters, template, stall):
        built.append(task.name)
        if task.name in stop:
            interrupt()
        for path in task.outputs:
            (ws / path).write_text(f'BUILT = "{task.name} {run}"\n')
        subprocess.run([*GIT, "add", "--", *task.outputs], cwd=ws, check=True)
        write_pass(places, task, review_io.read_staged_patch(ws))
        subprocess.run(
            [*GIT, "commit", "-q", "-m", f"crew: {task.name}", "--", *task.outputs],
            cwd=ws,
            check=True,
        )
        return {"status": "closed", "reason": "PASS (stub)", "audits": ["AUDIT-0001"], "cycles": 1}

    return run_task


def stub_gate(gated, stop=(), refuse=()):
    def merge_gate(main, settings, task, record, scratch):
        gated.append(task.name)
        if task.name in stop:
            interrupt()
        if task.name in refuse:
            return ["make check is red on the merge result (stub)"], "", []
        return crew_io.run_merge_gate(main, settings, task, record, scratch)

    return merge_gate


def start(h, main, settings, places, planned, built, gated, plan=PLAN, **more):
    def planner(request, cycle):
        planned.append(cycle)
        return plan.replace(HANDOFF, h)

    return crew_io.run_crew(
        h,
        main,
        settings,
        places,
        [],
        None,
        planner=planner,
        run_task=stub_builder(built, more.pop("build_stop", ())),
        merge_gate=stub_gate(gated, more.pop("gate_stop", ()), more.pop("refuse", ())),
        **more,
    )


def crew_events(places, h):
    return [e for e in ledger.read(places.dirs, stream="ledger") if e["job"] == f"crew:{h}"]


def runs(places, h):
    return [e["run_id"] for e in crew_events(places, h) if e["kind"] == "intent"]


def integrated(places, h, run):
    return [
        e["key"]
        for e in crew_events(places, h)
        if e["run_id"] == run and e["key"].endswith(":integrated")
    ]


def test_a_second_start_on_an_unchanged_handoff_reuses_the_plan(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R1")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated) == 0, capsys.readouterr()
    first = runs(places, h)[0]
    capsys.readouterr()
    planned.clear()
    built.clear()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert planned == []
    assert f"plan reused from run {first}" in out
    assert built == []
    assert code == 0, out


def test_a_start_stopped_in_task_b_builds_only_b_the_next_time(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R2")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated, build_stop=("b",)) == 130
    first = runs(places, h)[0]
    assert integrated(places, h, first) == ["task:a:integrated"]
    capsys.readouterr()
    built.clear()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 0, out
    assert built == ["b"]
    assert integrated(places, h, runs(places, h)[1]) == ["task:b:integrated"]
    assert "done: a" in out and "to build: b" in out


def test_a_workspace_with_a_commit_and_a_pass_goes_to_the_merge_gate(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R3")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated, gate_stop=("b",)) == 130
    assert built == ["a", "b"]
    capsys.readouterr()
    built.clear()
    gated.clear()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 0, out
    assert built == []
    assert gated == ["b"]
    assert integrated(places, h, runs(places, h)[1]) == ["task:b:integrated"]


def test_a_released_workspace_after_a_red_trial_goes_to_the_merge_gate(
    tmp_path, monkeypatch, capsys
):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R4")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated, refuse=("b",)) == 0
    name = workspace.workspace_name(h, "b")
    assert workspace.read_record(settings, main, name)["state"] == "quarantined"
    workspace.run_release(settings, main, name)
    capsys.readouterr()
    built.clear()
    gated.clear()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 0, out
    assert built == []
    assert gated == ["b"]
    assert integrated(places, h, runs(places, h)[1]) == ["task:b:integrated"]


def test_sigint_during_a_task_is_one_interrupted_outcome_and_exit_130(
    tmp_path, monkeypatch, capsys
):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R5")
    planned, built, gated = [], [], []
    code = start(h, main, settings, places, planned, built, gated, build_stop=("a",))
    err = capsys.readouterr().err
    assert code == 130
    assert "Traceback" not in err
    assert len(err.strip().splitlines()) == 1 and "interrupted" in err
    outcomes = [e for e in crew_events(places, h) if e["kind"] == "outcome"]
    stopped = [e for e in outcomes if "interrupted" in e["summary"]]
    assert len(stopped) == 1
    assert "task a" in stopped[0]["summary"] and "build" in stopped[0]["summary"]
    assert ledger.open_intents(f"crew:{h}", places.dirs) == []
    name = workspace.workspace_name(h, "a")
    assert workspace.read_record(settings, main, name)["state"] == "open"
    assert (tmp_path / "work" / name).is_dir()


def test_a_leftover_branch_with_no_workspace_is_named_and_exits_2(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R6")
    branch = workspace.branch_name(h, "a")
    subprocess.run([*GIT, "branch", branch, "main"], cwd=main, check=True)
    planned, built, gated = [], [], []
    code = start(h, main, settings, places, planned, built, gated)
    err = capsys.readouterr().err
    assert code == 2
    assert "Traceback" not in err
    lines = err.strip().splitlines()
    assert len(lines) == 1 and branch in lines[0] and "git branch" in lines[0]
    assert built == []
    assert ledger.open_intents(f"crew:{h}", places.dirs) == []


def test_fresh_plans_again_and_builds_every_task(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R7")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated) == 0
    for task in ("a", "b"):
        workspace.run_remove(settings, main, workspace.workspace_name(h, task))
        subprocess.run([*GIT, "branch", "-D", workspace.branch_name(h, task)], cwd=main, check=True)
    capsys.readouterr()
    planned.clear()
    built.clear()
    again = PLAN.replace("Module a.", "Module a, again.")
    code = start(h, main, settings, places, planned, built, gated, plan=again, fresh=True)
    out = capsys.readouterr().out
    assert code == 0, out
    assert planned == [1]
    assert built == ["a", "b"]
    assert "needs --dispositions" not in out


def write_halt(places, unit_name):
    ledger.append(
        events.make_event(
            source="kgme",
            actor="kgme.review",
            kind="note",
            job=f"review:{unit_name}",
            key=f"halt:{unit_name}",
            summary=f"review:{unit_name} halted (test)",
        ),
        places.dirs,
    )


def read_open_intents(places):
    everything = ledger.read(places.dirs)
    closed = {e["ref"] for e in everything if e["kind"] == "outcome" and e["ref"]}
    return [e["key"] for e in everything if e["kind"] == "intent" and e["id"] not in closed]


def test_a_stop_ends_the_builders_group_and_closes_its_tool_intents(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R9")
    procs = []

    def run_task(main_, settings_, places_, task, ws, run, parent, arbiters, template, stall):
        proc = subprocess.Popen(["sleep", "60"], start_new_session=True)
        procs.append(proc)
        name = workspace.workspace_name(task.handoff, task.name)
        crew_io.write_process(settings_, main_, name, proc)
        unit_name = f"{task.handoff}:{task.name}"
        opened = ledger.append(
            events.make_event(
                source="kgme",
                actor="kgme.loop",
                kind="intent",
                job=f"review:{unit_name}",
                key=f"loop:{unit_name}:stub",
                parent=parent,
                summary="loop started (stub)",
            ),
            places_.dirs,
        )
        ledger.append(
            events.make_event(
                source="codex",
                actor="codex.exec",
                kind="intent",
                job="tool:shell",
                key="call-1",
                parent=opened,
                summary="shell 0 path-like fragments examined",
            ),
            places_.dirs,
        )
        interrupt()

    code = crew_io.run_crew(
        h,
        main,
        settings,
        places,
        [],
        None,
        planner=lambda r, c: PLAN.replace(HANDOFF, h),
        run_task=run_task,
        merge_gate=stub_gate([]),
    )
    assert code == 130
    assert procs[0].wait(timeout=20) is not None
    assert read_open_intents(places) == []


def write_hook_call(places, parent, key):
    return ledger.append(
        events.make_event(
            source="claude-code",
            actor="claude-code.hook",
            kind="intent",
            job="tool:Bash",
            key=key,
            parent=parent,
            summary="Bash 0 path-like fragments examined",
        ),
        places.dirs,
    )


def test_a_stop_closes_a_hook_call_under_a_closed_first_call(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RF")

    def run_task(main_, settings_, places_, task, ws, run, parent, arbiters, template, stall):
        unit_name = f"{task.handoff}:{task.name}"
        opened = ledger.append(
            events.make_event(
                source="kgme",
                actor="kgme.loop",
                kind="intent",
                job=f"review:{unit_name}",
                key=f"loop:{unit_name}:stub",
                parent=parent,
                summary="loop started (stub)",
            ),
            places_.dirs,
        )
        first = write_hook_call(places_, opened, "call-1")
        ledger.append(
            events.make_event(
                source="claude-code",
                actor="claude-code.hook",
                kind="outcome",
                job="tool:Bash",
                key="call-1",
                parent=opened,
                ref=first,
                status="ok",
                summary="Bash ok",
            ),
            places_.dirs,
        )
        write_hook_call(places_, first, "call-2")
        interrupt()

    code = crew_io.run_crew(
        h,
        main,
        settings,
        places,
        [],
        None,
        planner=lambda r, c: PLAN.replace(HANDOFF, h),
        run_task=run_task,
        merge_gate=stub_gate([]),
    )
    assert code == 130
    assert read_open_intents(places) == []


def test_a_restart_reviews_integration_by_the_other_vendor_of_the_real_builders(
    tmp_path, monkeypatch, capsys
):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RG")
    codex = "harness: codex\nmodel: gpt-toy\n"
    plan = (
        f"# Plan: {HANDOFF}\n\n"
        f"## Task: a\noutputs: `kgme/toy_a.py`\nacceptance: `true`\n{codex}after:\nModule a.\n\n"
        f"## Task: b\noutputs: `kgme/toy_b.py`\nacceptance: `true`\n{codex}after:\nModule b.\n\n"
        f"## Task: c\noutputs: `kgme/toy_c.py`\n{FIELDS}Module c.\n"
    )
    reviewers = []

    def spy(main_, head, unit_name, reviewer, patch, places_):
        reviewers.append(reviewer)
        return 0

    monkeypatch.setattr(crew_io, "run_integration_review", spy)
    planned, built, gated = [], [], []
    code = start(h, main, settings, places, planned, built, gated, plan=plan, build_stop=("c",))
    assert code == 130
    built.clear()
    code = start(h, main, settings, places, planned, built, gated, plan=plan)
    assert code == 0, capsys.readouterr().out
    assert built == ["c"]
    assert reviewers == [settings["models"]["reviewer"]]


def test_a_fallback_in_a_resumed_codex_workspace_is_recorded(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RH")
    plan = (
        f"# Plan: {HANDOFF}\n\n"
        f"## Task: a\noutputs: `kgme/toy_a.py`\nacceptance: `true`\nharness: codex\n"
        f"model: gpt-toy\nafter:\nModule a.\n\n"
        f"## Task: c\noutputs: `kgme/toy_c.py`\n{FIELDS}Module c.\n"
    )
    ready = [True]
    monkeypatch.setattr(crew_io, "read_codex_ready", lambda m, s: ready[0])
    reviewers, given = [], []

    def spy(main_, head, unit_name, reviewer, patch, places_):
        reviewers.append(reviewer)
        return 0

    monkeypatch.setattr(crew_io, "run_integration_review", spy)
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated, plan=plan, build_stop=("a",))
    name = workspace.workspace_name(h, "a")
    assert workspace.read_record(settings, main, name)["harness"] == "codex"
    ready[0] = False
    builder = stub_builder(built)

    def watching(main_, settings_, places_, task, ws, run, parent, arbiters, template, stall):
        given.append((task.name, task.harness, task.model))
        return builder(main_, settings_, places_, task, ws, run, parent, arbiters, template, stall)

    def again(**more):
        return crew_io.run_crew(
            h, main, settings, places, [], None, planner=lambda r, c: plan.replace(HANDOFF, h),
            run_task=watching, merge_gate=stub_gate(gated, more.get("gate_stop", ())),
        )  # fmt: skip

    assert again(gate_stop=("a",)) == 130
    assert given == [("a", "claude", "claude-toy")]
    record = workspace.read_record(settings, main, name)
    assert (record["harness"], record["model"]) == ("claude", "claude-toy")
    given.clear()
    assert again() == 0, capsys.readouterr().out
    assert given == [("c", "claude", "claude-toy")]
    starts = [e["summary"] for e in crew_events(places, h) if e["key"] == "task:a:start"]
    assert "started: claude/claude-toy" in starts[-1]
    assert reviewers == [settings["models"]["reviewer"]]


def test_fresh_with_the_same_plan_again_dispatches(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RA")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated) == 0
    for task in ("a", "b"):
        workspace.run_remove(settings, main, workspace.workspace_name(h, task))
        subprocess.run([*GIT, "branch", "-D", workspace.branch_name(h, task)], cwd=main, check=True)
    capsys.readouterr()
    planned.clear()
    built.clear()
    code = start(h, main, settings, places, planned, built, gated, fresh=True)
    out = capsys.readouterr().out
    assert code == 0, out
    assert planned == [1]
    assert built == ["a", "b"]


def test_a_released_task_integrates_after_another_task_moved_the_head(
    tmp_path, monkeypatch, capsys
):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RB")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated, refuse=("a",)) == 0
    workspace.run_release(settings, main, workspace.workspace_name(h, "a"))
    capsys.readouterr()
    built.clear()
    gated.clear()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 0, out
    assert built == []
    assert gated == ["a"]
    assert integrated(places, h, runs(places, h)[1]) == ["task:a:integrated"]


def test_a_halted_integration_is_not_passed_by_an_earlier_pass(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RC")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated) == 0
    write_halt(places, f"{h}:integration")
    capsys.readouterr()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 1
    assert "awaiting approval" not in out


def test_a_halted_plan_is_not_reused(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "RD")
    planned, built, gated = [], [], []
    assert start(h, main, settings, places, planned, built, gated) == 0
    write_halt(places, f"{h}:plan")
    capsys.readouterr()
    code = start(h, main, settings, places, planned, built, gated)
    out = capsys.readouterr().out
    assert code == 1
    assert "plan reused" not in out


def test_waiting_reaches_every_dependent_in_any_order(tmp_path):
    h = unit_id("RE")
    tasks = [
        Task(h, "c", ("kgme/toy_c.py",), "true", after=("b",)),
        Task(h, "b", ("kgme/toy_b.py",), "true", after=("a",)),
        Task(h, "a", ("kgme/toy_a.py",), "true"),
    ]
    start = crew_resume.Start(waiting=["a"], gate={"b": (tmp_path, {})}, build=["c"])
    crew_resume.settle_waiting(tasks, start)
    line = crew_resume.start_line(h, tasks, start)
    assert "to build: none" in line
    assert "merge gate" not in line
    assert "waiting on a quarantined one: c, b, a" in line
    assert start.gate == {}


def test_workspace_remove_says_the_branch_stays(tmp_path, monkeypatch, capsys):
    h, main, settings, places = write_toy(tmp_path, monkeypatch, "R8")
    for marker in approve.AGENT_MARKERS:
        monkeypatch.delenv(marker, raising=False)
    task = workspace.Task(h, "a", ("kgme/toy_a.py",), "true", "claude", "claude-toy")
    workspace.run_create(settings, main, task)
    name = workspace.workspace_name(h, "a")
    args = argparse.Namespace(action="remove", name=name)
    assert workspace.run_workspace(args, main, settings) == 0
    out = capsys.readouterr().out
    assert workspace.branch_name(h, "a") in out and "stays" in out
