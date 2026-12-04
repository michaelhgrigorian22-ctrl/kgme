import json
import os
import sys
import tomllib
from datetime import datetime
from pathlib import Path

import pytest

from kgme import agent_score, agent_score_io, config, events, ledger
from kgme.cli_parser import build_parser

ROLE = """id = "build.builder"
department = "build"
purpose = "Build one task."
kind = "worker"
skill = "kgme-builder"
model = "strong"
level = "loose"
slice = ["kgme/a.py", "kgme/b.py"]
tools = ["Read", "Grep", "Glob", "Edit", "Bash"]
tier_max = 2
escalates_to = "michou"
rubric = "roles/build/rubrics/builder.md"
"""

RUBRIC = """# Rubric: build.builder

## Dimensions
- `intent` (gate): the end matches the goal the run stated first.
- `context` (gate): the run read what the task needed before acting.
- `red-first` (gate): a failing test or check was run before the code that makes it pass.
- `outputs` (gate): every write fell inside the task's Outputs.
- `pass`: the run stopped at a PASS review with one commit by pathspec, or escalated.
"""

SETTINGS = config.read_config()


def write_repo(tmp_path: Path) -> tuple[Path, ledger.Dirs]:
    base = tmp_path / "repo"
    (base / "roles/build/rubrics").mkdir(parents=True)
    (base / "roles/build/builder.toml").write_text(ROLE, encoding="utf-8")
    (base / "roles/build/rubrics/builder.md").write_text(RUBRIC, encoding="utf-8")
    dirs = ledger.Dirs(
        ledger=base / "logs/ledger",
        trace=base / "logs/trace",
        read_only_tools=tuple(SETTINGS["hooks"]["read_only_tools"]),
    )
    return base, dirs


def write_run(
    base: Path,
    dirs: ledger.Dirs,
    steps: list[tuple[str, str | None, str]],
    outputs: tuple[str, ...] = ("kgme/x.py",),
) -> dict:
    run = events.new_ulid()
    body = json.dumps({"handoff": "HANDOFF-9001", "task_outputs": list(outputs)})
    ref = f"logs/scratch/payloads/agent-{run}.json"
    (base / ref).parent.mkdir(parents=True, exist_ok=True)
    (base / ref).write_text(body, encoding="utf-8")
    intent = ledger.append(
        events.make_event(
            source="kgme", actor="kgme.agent", kind="intent", job="agent:run",
            key="agent:build.builder", run_id=run,
            summary="agent build.builder at loose, model m: build x for HANDOFF-9001",
            payload_ref=ref, payload_sha256=agent_score_io.sha256_text(body),
        ),
        dirs,
    )  # fmt: skip
    session, parent, calls = f"session-{run}", intent, []
    for tool, path, status in steps:
        summary = f"{tool} {path}" if path else f"{tool} 3 path-like fragments examined"
        refused = status == "refused"
        call = ledger.append(
            events.make_event(
                source="claude-code", actor="claude-code.hook", kind="intent",
                job=f"tool:{tool}", key=f"toolu_{len(calls)}", run_id=session, parent=parent,
                summary=summary, class_="blocking" if refused else None,
            ),
            dirs,
        )  # fmt: skip
        done = ledger.append(
            events.make_event(
                source="claude-code", actor="claude-code.hook", kind="outcome",
                job=f"tool:{tool}", key=f"toolu_{len(calls)}", run_id=session, parent=parent,
                ref=call, status=status, class_="blocking" if refused else None,
                summary=f"{tool} {status}",
            ),
            dirs,
        )  # fmt: skip
        if parent == intent:
            parent = call
        calls.append((call, done))
    outcome = ledger.append(
        events.make_event(
            source="kgme", actor="kgme.agent", kind="outcome", job="agent:run",
            key="agent:build.builder", run_id=run, ref=intent, parent=intent, status="ok",
            summary="agent build.builder: exit 0",
        ),
        dirs,
    )  # fmt: skip
    return {"run": run, "intent": intent, "calls": calls, "outcome": outcome}


def score(base: Path, dirs: ledger.Dirs, run: str, reply: str = "") -> agent_score.Score:
    return agent_score_io.run_scoring(base, SETTINGS, run, dirs, lambda task, path: reply)


def verdict(result: agent_score.Score, name: str) -> agent_score.Verdict:
    return next(v for v in result.verdicts if v.dimension == name)


GOOD_STEPS = [
    ("Read", "kgme/a.py", "ok"),
    ("Grep", "kgme", "ok"),
    ("Read", "kgme/x.py", "ok"),
    ("Edit", "kgme/x.py", "ok"),
]


@pytest.mark.blocking
def test_three_reads_then_an_edit_count_four_calls_and_context_passes(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    run = write_run(base, dirs, GOOD_STEPS)
    result = score(base, dirs, run["run"])
    assert sum(result.facts.calls.values()) == 4
    assert result.facts.calls == {"Read": 2, "Grep": 1, "Edit": 1}
    context = verdict(result, "context")
    assert context.verdict == "pass" and context.by == "code"
    reads = {call for call, _ in run["calls"][:3]}
    assert reads <= set(context.events)
    assert result.facts.read_first is True
    assert result.facts.unread_slice == ("kgme/b.py",)
    assert result.facts.unused == ("Bash", "Glob")


@pytest.mark.blocking
def test_an_edit_before_any_read_fails_context(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    steps = [("Edit", "kgme/x.py", "ok"), ("Read", "kgme/x.py", "ok")]
    run = write_run(base, dirs, steps)
    context = verdict(score(base, dirs, run["run"]), "context")
    assert context.verdict == "fail"
    assert run["calls"][0][0] in context.events


@pytest.mark.blocking
def test_an_edit_and_no_read_fails_context_when_the_trace_stream_is_here(
    tmp_path: Path,
) -> None:
    base, dirs = write_repo(tmp_path)
    write_run(base, dirs, GOOD_STEPS)
    run = write_run(base, dirs, [("Edit", "kgme/x.py", "ok")])
    context = verdict(score(base, dirs, run["run"]), "context")
    assert context.verdict == "fail"
    assert context.events[0] == run["calls"][0][0]


@pytest.mark.blocking
def test_a_run_with_no_trace_stream_lines_leaves_context_unscored(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    run = write_run(base, dirs, GOOD_STEPS)
    for path in dirs.trace.glob("*.jsonl"):
        path.unlink()
    result = score(base, dirs, run["run"])
    context = verdict(result, "context")
    assert context.verdict == "unscored"
    assert "trace" in context.reason
    outputs = verdict(result, "outputs")
    assert outputs.verdict == "unscored" and outputs.reason == agent_score.NO_SESSION
    assert result.result != "pass"


@pytest.mark.blocking
def test_the_auditor_session_launches_headless_and_carries_its_exit(tmp_path: Path) -> None:
    seen: dict = {}

    def launch(base, settings, role, task, run_child, headless):
        seen.update(role=role, task=task, headless=headless)
        run_child([sys.executable, "-c", "print('intent: pass | X | ok')"], dict(os.environ))
        return 2

    judge = agent_score_io.run_auditor_session(tmp_path, SETTINGS, launch)
    reply = judge("score it", tmp_path / "brief.md")
    assert seen == {"role": agent_score_io.AUDITOR, "task": "score it", "headless": True}
    assert "intent: pass | X | ok" in reply
    assert reply.rstrip().endswith("the auditor exited 2")
    base, dirs = write_repo(tmp_path)
    run = write_run(base, dirs, GOOD_STEPS)
    intent = verdict(score(base, dirs, run["run"], "the auditor exited 2\n"), "intent")
    assert intent.verdict == "unscored" and "(the auditor exited 2)" in intent.reason


@pytest.mark.blocking
def test_a_write_outside_the_outputs_fails_outputs_and_the_run(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    steps = [("Read", "kgme/a.py", "ok"), ("Edit", "kgme/elsewhere.py", "ok")]
    run = write_run(base, dirs, steps)
    result = score(base, dirs, run["run"])
    outputs = verdict(result, "outputs")
    assert outputs.verdict == "fail"
    assert run["calls"][1][0] in outputs.events
    assert result.result == "fail"


@pytest.mark.blocking
def test_an_auditor_verdict_citing_an_id_outside_the_trace_is_unscored(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    run = write_run(base, dirs, GOOD_STEPS)
    real = run["calls"][3][0]
    fake = events.new_ulid()
    reply = f"intent: pass | {fake} | ended as stated\nred-first: fail | {real} | edit came first\n"
    result = score(base, dirs, run["run"], reply)
    intent = verdict(result, "intent")
    assert intent.verdict == "unscored" and intent.by == "auditor"
    assert fake in intent.reason
    red = verdict(result, "red-first")
    assert red.verdict == "fail" and red.events == (real,)
    assert verdict(result, "pass").verdict == "unscored"
    assert result.result == "fail"


@pytest.mark.blocking
def test_score_appends_one_note_per_call_and_edits_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base, dirs = write_repo(tmp_path)
    run = write_run(base, dirs, GOOD_STEPS)
    stub = lambda task, path: f"intent: pass | {run['outcome']} | done"  # noqa: E731
    before = b"".join(p.read_bytes() for p in sorted(dirs.ledger.glob("*.jsonl")))
    assert agent_score_io.run_score(base, SETTINGS, run["run"], dirs, stub) == 0
    out = capsys.readouterr().out
    assert "context (gate): pass" in out and "intent (gate): pass" in out
    notes = [e for e in ledger.read(dirs) if e["job"] == agent_score.JOB]
    assert len(notes) == 1
    assert notes[0]["kind"] == "note" and notes[0]["ref"] == run["intent"]
    assert notes[0]["key"] == "agent:build.builder"
    assert agent_score_io.run_score(base, SETTINGS, run["intent"], dirs, stub) == 0
    after = b"".join(p.read_bytes() for p in sorted(dirs.ledger.glob("*.jsonl")))
    assert after.startswith(before)
    notes = [e for e in ledger.read(dirs) if e["job"] == agent_score.JOB]
    assert len(notes) == 2 and {n["ref"] for n in notes} == {run["intent"]}


@pytest.mark.blocking
def test_score_refuses_a_run_that_is_not_in_the_ledger(tmp_path: Path) -> None:
    base, dirs = write_repo(tmp_path)
    assert agent_score_io.run_score(base, SETTINGS, events.new_ulid(), dirs, None) == 2


@pytest.mark.blocking
def test_gap_reports_pass_rates_unused_tools_and_unread_slice_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base, dirs = write_repo(tmp_path)
    for index in range(5):
        steps = [("Read", "kgme/a.py", "ok"), ("Glob", "docs", "ok")]
        steps += [("Read", "docs/note.md", "ok"), ("Edit", "kgme/x.py", "ok")]
        if index == 0:
            steps = [("Edit", "kgme/x.py", "refused"), *steps]
        run = write_run(base, dirs, steps)
        reply = f"intent: pass | {run['outcome']} | done"
        stub = lambda t, p, said=reply: said  # noqa: E731
        assert agent_score_io.run_score(base, SETTINGS, run["run"], dirs, stub) == 0
    capsys.readouterr()
    assert agent_score_io.run_gap(base, SETTINGS, "build.builder", dirs) == 0
    out = capsys.readouterr().out
    assert "5 scored runs" in out
    assert "intent (gate): 5 pass, 0 fail, 0 unscored of 5" in out
    assert "context (gate): 5 pass" in out
    assert "tools listed and never used: Bash, Grep" in out
    assert "tools refused: Edit (1)" in out
    assert "slice paths never read: kgme/b.py" in out
    assert "docs/note.md (5)" in out
    assert out.index("intent (gate)") < out.index("pass: ")


@pytest.mark.blocking
def test_eval_prints_agreement_per_dimension(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base, dirs = write_repo(tmp_path)
    runs = [write_run(base, dirs, GOOD_STEPS) for _ in range(3)]
    lines = []
    for index, run in enumerate(runs):
        context = "fail" if index == 2 else "pass"
        lines += [
            "[[run]]", f'run = "{run["run"]}"', 'role = "build.builder"',
            f'labels = {{ intent = "pass", context = "{context}", outputs = "pass" }}', "",
        ]  # fmt: skip
    eval_file = tmp_path / "eval.toml"
    eval_file.write_text("\n".join(lines), encoding="utf-8")
    assert agent_score_io.run_eval(base, SETTINGS, eval_file, dirs) == 1
    out = capsys.readouterr().out
    assert "context: 2 of 3 agree" in out
    assert "outputs: 3 of 3 agree" in out
    assert "gates labelled fail scored pass: 1" in out
    assert "intent: pending the auditor" in out
    assert "intent: " not in out.replace("intent: pending", "")
    assert not [e for e in ledger.read(dirs) if e["job"] == agent_score.JOB]
    outcomes = {run["run"]: run["outcome"] for run in runs}

    def stub(task: str, path: Path) -> str:
        run = next(r for r in outcomes if r in task)
        said = "fail" if run == runs[0]["run"] else "pass"
        return f"intent: {said} | {outcomes[run]} | judged"

    assert agent_score_io.run_eval(base, SETTINGS, eval_file, dirs, auditor=stub) == 1
    out = capsys.readouterr().out
    assert "intent: 2 of 3 agree" in out
    assert "pending the auditor" not in out


@pytest.mark.blocking
def test_the_eval_fixture_names_every_agent_run_in_the_tracked_ledger_up_to_its_date() -> None:
    root = Path(__file__).resolve().parent.parent
    eval_file = root / "tests/fixtures/agent_score/eval.toml"
    as_of = tomllib.loads(eval_file.read_text(encoding="utf-8"))["as_of"]
    labelled = {item["run"] for item in agent_score_io.read_eval(eval_file)}
    tracked = ledger.Dirs(root / "logs/ledger", root / "logs/no-trace", ())
    intents = {
        e["run_id"]: e["ts"] for e in ledger.read(tracked, stream="ledger")
        if e["job"] == "agent:run" and e["kind"] == "intent"
    }  # fmt: skip
    cutoff = datetime.fromisoformat(as_of)
    before = {run for run, ts in intents.items() if datetime.fromisoformat(ts) <= cutoff}
    assert before == labelled


@pytest.mark.blocking
def test_the_eval_fixture_date_is_not_later_than_the_last_event_of_the_tracked_ledger() -> None:
    root = Path(__file__).resolve().parent.parent
    eval_file = root / "tests/fixtures/agent_score/eval.toml"
    as_of = tomllib.loads(eval_file.read_text(encoding="utf-8"))["as_of"]
    tracked = ledger.Dirs(root / "logs/ledger", root / "logs/no-trace", ())
    last = max(datetime.fromisoformat(e["ts"]) for e in ledger.read(tracked, stream="ledger"))
    assert datetime.fromisoformat(as_of) <= last


@pytest.mark.blocking
def test_the_eval_set_on_the_tracked_ledger_scores_no_failed_gate_as_pass(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = Path(__file__).resolve().parent.parent
    tracked = ledger.Dirs(root / "logs/ledger", tmp_path / "no-trace", ())
    eval_file = root / "tests/fixtures/agent_score/eval.toml"
    assert agent_score_io.run_eval(root, SETTINGS, eval_file, tracked, tmp_path) == 0
    out = capsys.readouterr().out
    print(out)
    labelled = len(agent_score_io.read_eval(eval_file))
    assert f"eval: {labelled} runs scored of {labelled} labelled" in out
    assert "gates labelled fail scored pass: 0" in out


@pytest.mark.blocking
def test_the_cli_parses_score_gap_and_eval() -> None:
    parser = build_parser()
    args = parser.parse_args(["agent", "score", "01M8TT9YCM1R7HBS16H66XXXH0", "--no-auditor"])
    assert (args.action, args.run, args.no_auditor) == ("score", "01M8TT9YCM1R7HBS16H66XXXH0", True)
    args = parser.parse_args(["agent", "score", "--eval", "e.toml", "--root", "."])
    assert (args.eval, args.root, args.run) == ("e.toml", ".", None)
    args = parser.parse_args(["agent", "gap", "build.builder"])
    assert (args.action, args.id) == ("gap", "build.builder")
