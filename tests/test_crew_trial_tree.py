import dataclasses
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest

from kgme import crew_io, ledger, review_io, review_run, workspace
from kgme.crew import Task
from tests.test_crew_run import GIT, bin_with_fake_codex, fixture_main, unit_id

pytestmark = pytest.mark.blocking

OUTPUT = "kgme/toy_a.py"


def run_git_in(where: Path, *args: str) -> str:
    return subprocess.run(
        [*GIT, *args], cwd=where, check=True, capture_output=True, text=True
    ).stdout.strip()


def write_toy(tmp_path: Path, tag: str, makefile: str):
    h = unit_id(tag)
    main, settings, places = fixture_main(tmp_path, h)
    dirs = dataclasses.replace(places.dirs, ledger=tmp_path / "ledger", trace=tmp_path / "trace")
    places = dataclasses.replace(places, dirs=dirs)
    (main / "Makefile").write_text(makefile)
    run_git_in(main, "commit", "-q", "-am", "toy: the check")
    base = workspace.read_integration_head(main, h)
    branch = f"crew/{h}/t"
    ws = tmp_path / "ws"
    run_git_in(main, "worktree", "add", "-q", "-b", branch, str(ws), base)
    task = Task(h, "t", (OUTPUT,), f"touch {tmp_path / 'accepted'}")
    record = {"branch": branch, "workspace": str(ws), "base": base}
    return main, settings, places, ws, task, record


def run_gate(places, ws: Path, name: str) -> int:
    code, output, tree = review_io.run_make_check(ws)
    in_ws = dataclasses.replace(places, workspace=ws)
    review_run.write_gate(name, code, output, in_ws, "pair", tree)
    return code


def run_gate_and_commit(places, ws: Path, task: Task, edit_after: bool = False) -> str:
    (ws / OUTPUT).write_text("x = 1\n")
    run_git_in(ws, "add", "--", OUTPUT)
    run_gate(places, ws, f"{task.handoff}:{task.name}")
    if edit_after:
        (ws / OUTPUT).write_text("x = 2\n")
    run_git_in(ws, "add", "--", OUTPUT)
    run_git_in(ws, "commit", "-q", "-m", "crew: t")
    return run_git_in(ws, "rev-parse", "HEAD^{tree}")


def read_gate_notes(places, task: Task) -> list[str]:
    events = review_io.read_handoff_events(f"{task.handoff}:{task.name}", places.dirs)
    return [e["summary"] for e in events if (e["key"] or "").startswith("gate:")]


def ran_check(tmp_path: Path) -> str:
    return f"check:\n\t@echo ran >> {tmp_path / 'checks.log'}\n"


def read_checks(tmp_path: Path) -> int:
    log = tmp_path / "checks.log"
    return len(log.read_text().splitlines()) if log.is_file() else 0


def test_a_gate_writes_the_tree_its_commit_carries(tmp_path: Path) -> None:
    _, _, places, ws, task, _ = write_toy(tmp_path, "T1", ran_check(tmp_path))
    tree = run_gate_and_commit(places, ws, task)
    notes = read_gate_notes(places, task)
    assert len(notes) == 1
    assert f"tree={tree[:32]} " in f"{notes[0]} "


def test_equal_trees_and_checks_skip_make_check_and_run_acceptance(tmp_path: Path) -> None:
    main, settings, places, ws, task, record = write_toy(tmp_path, "T2", ran_check(tmp_path))
    tree = run_gate_and_commit(places, ws, task)
    refusals, sha, changed = crew_io.run_merge_gate(
        main, settings, task, record, tmp_path / "scratch", places
    )
    assert refusals == []
    assert sha
    assert read_checks(tmp_path) == 1
    assert (tmp_path / "accepted").exists()
    line = next(c for c in changed if "make check not repeated" in c)
    assert f"tree {tree[:12]} green at gate 1, make check not repeated" in line


def test_a_file_edited_after_the_gate_runs_make_check(tmp_path: Path) -> None:
    main, settings, places, ws, task, record = write_toy(tmp_path, "T3", ran_check(tmp_path))
    run_gate_and_commit(places, ws, task, edit_after=True)
    refusals, sha, changed = crew_io.run_merge_gate(
        main, settings, task, record, tmp_path / "scratch", places
    )
    assert refusals == []
    assert read_checks(tmp_path) == 2
    assert not any("make check not repeated" in c for c in changed)


def test_a_check_that_changes_a_tracked_file_records_no_tree(tmp_path: Path) -> None:
    writes = ran_check(tmp_path) + f"\t@echo 'y = 2' >> {OUTPUT}\n"
    main, settings, places, ws, task, record = write_toy(tmp_path, "T6", writes)
    run_gate_and_commit(places, ws, task)
    assert all(" tree=" not in note for note in read_gate_notes(places, task))
    refusals, _, changed = crew_io.run_merge_gate(
        main, settings, task, record, tmp_path / "scratch", places
    )
    assert refusals == []
    assert read_checks(tmp_path) == 2
    assert not any("make check not repeated" in c for c in changed)


def test_a_gate_with_a_narrower_check_runs_make_check(tmp_path: Path) -> None:
    main, settings, places, ws, task, record = write_toy(tmp_path, "T4", ran_check(tmp_path))
    (ws / OUTPUT).write_text("x = 1\n")
    run_git_in(ws, "add", "--", OUTPUT)
    run_git_in(ws, "commit", "-q", "-m", "crew: t")
    tree = run_git_in(ws, "rev-parse", "HEAD^{tree}")
    name = f"{task.handoff}:{task.name}"
    ledger.append(
        review_run._event(
            "note",
            name,
            f"gate:{name}:1",
            None,
            f"review:{name} gate green failing=0 tree={tree[:32]} check=task",
        ),
        places.dirs,
    )
    refusals, _, changed = crew_io.run_merge_gate(
        main, settings, task, record, tmp_path / "scratch", places
    )
    assert refusals == []
    assert read_checks(tmp_path) == 1
    assert not any("make check not repeated" in c for c in changed)


def test_a_crew_records_the_skip_and_its_integration_gate_runs_make_check(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("PATH", bin_with_fake_codex(tmp_path))
    monkeypatch.setenv("KGME_CONDUCTOR", "hermes")
    h = unit_id("T7")
    main, settings, places = fixture_main(tmp_path, h)
    dirs = dataclasses.replace(places.dirs, ledger=tmp_path / "ledger", trace=tmp_path / "trace")
    places = dataclasses.replace(places, dirs=dirs)
    (main / "Makefile").write_text(ran_check(tmp_path))
    run_git_in(main, "commit", "-q", "-am", "toy: the check")
    (main / "logs" / "scratch" / "vendor").mkdir(parents=True)
    name = "record-gated-tree-and-skip-merge-trial"
    outputs = ("kgme/toy_a.py", "kgme/toy_b.py", "kgme/toy_c.py")
    plan = (
        f"# Plan: {h}\n\n## Task: {name}\n"
        f"outputs: {', '.join(f'`{p}`' for p in outputs)}\n"
        "acceptance: `true`\nharness: claude\nmodel: claude-toy\nafter:\nThe three modules.\n"
    )

    def run_task(main, settings, places, task, ws, run, parent, arbiters, template, stall):
        for path in task.outputs:
            (ws / path).write_text("x = 1\n")
        run_git_in(ws, "add", "--", *task.outputs)
        run_gate(places, ws, f"{task.handoff}:{task.name}")
        run_git_in(ws, "commit", "-q", "-m", f"crew: {task.name}", "--", *task.outputs)
        return {"status": "closed", "reason": "PASS (stub)", "audits": [], "cycles": 1}

    crew_io.run_crew(
        h,
        main,
        settings,
        places,
        [],
        None,
        planner=lambda request, cycle: plan,
        run_task=run_task,
        stall=timedelta(seconds=5),
    )
    crew = [e for e in ledger.read(places.dirs, stream="ledger") if e["job"] == f"crew:{h}"]
    assert [e["key"] for e in crew if e["key"].endswith(":integrated")] == [
        f"task:{name}:integrated"
    ]
    trial = [e["summary"] for e in crew if e["key"] == f"task:{name}:trial"]
    assert len(trial) == 1
    assert trial[0].startswith("vendor linked; trial ")
    assert "green at gate 1, make check not repeated; " in trial[0]
    assert read_checks(tmp_path) == 2


@pytest.mark.blocking
def test_two_gates_in_one_process_each_write_their_own_tree(tmp_path: Path) -> None:
    main, _, places, ws, task, record = write_toy(tmp_path, "T8", ran_check(tmp_path))
    other = tmp_path / "ws2"
    branch = f"crew/{task.handoff}/u"
    run_git_in(main, "worktree", "add", "-q", "-b", branch, str(other), record["base"])
    trees = {}
    for where, name, text in ((ws, "t", "x = 1\n"), (other, "u", "x = 2\n")):
        (where / OUTPUT).write_text(text)
        run_git_in(where, "add", "--", OUTPUT)
        trees[name] = run_git_in(where, "write-tree")
    gated = {name: review_io.run_make_check(where) for where, name in ((ws, "t"), (other, "u"))}
    for where, name in ((ws, "t"), (other, "u")):
        code, output, tree = gated[name]
        assert tree == trees[name]
        in_ws = dataclasses.replace(places, workspace=where)
        review_run.write_gate(f"{task.handoff}:{name}", code, output, in_ws, "pair", tree)
    assert trees["t"] != trees["u"]
    for name in ("t", "u"):
        notes = read_gate_notes(places, dataclasses.replace(task, name=name))
        assert len(notes) == 1
        assert f"tree={trees[name][:32]} " in f"{notes[0]} "


@pytest.mark.blocking
def test_review_io_holds_no_module_level_mutable_mapping() -> None:
    held = {
        name: type(value).__name__
        for name, value in vars(review_io).items()
        if isinstance(value, (dict, list, set, bytearray)) and not name.startswith("__")
    }
    assert held == {}
    assert not hasattr(review_io, "take_gate_tree")


def test_a_red_trial_keeps_its_output_and_names_the_failing_test(tmp_path: Path) -> None:
    red = "check:\n\t@echo 'FAILED tests/test_toy.py::test_x - boom'; exit 1\n"
    main, settings, places, ws, task, record = write_toy(tmp_path, "T5", red)
    run_gate_and_commit(places, ws, task, edit_after=True)
    scratch = tmp_path / "scratch"
    refusals, sha, _ = crew_io.run_merge_gate(main, settings, task, record, scratch, places)
    assert sha == ""
    kept = scratch / "trial-t.txt"
    assert kept.is_file()
    assert "FAILED tests/test_toy.py::test_x" in kept.read_text()
    assert any("tests/test_toy.py::test_x" in r and str(kept) in r for r in refusals)
