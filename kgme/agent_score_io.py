import hashlib
import json
import re
import subprocess
import sys
import tomllib
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from kgme import (
    agent_score,
    clean_fs,
    conductor,
    events,
    ledger,
    loop_outputs,
    paths,
    review_io,
    roles_io,
)

Auditor = Callable[[str, Path], str]
Launch = Callable[..., int]
AUDITOR = "audit.auditor"
HANDOFF = re.compile(r"\bHANDOFF-\d{4}\b")
AUDITOR_EXIT = re.compile(r"the auditor exited -?\d+")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_streams(dirs: ledger.Dirs) -> tuple[list[dict], list[dict]]:
    return ledger.read(dirs, stream="ledger"), ledger.read(dirs, stream="trace")


def read_role(base: Path, role_id: str) -> tuple[dict | None, list[tuple[str, bool]], str]:
    every = roles_io.read_role_files(base)
    if role_id not in every:
        return None, [], ""
    data = every[role_id][1]
    rubric = str(data.get("rubric") or "")
    try:
        text = (base / rubric).read_text(encoding="utf-8") if rubric else ""
    except OSError:
        text = ""
    return data, agent_score.rubric_dimensions(text), rubric


def read_record(record_root: Path, intent: dict) -> dict:
    data, _ = ledger.read_payload(record_root, intent)
    if data is None:
        return {}
    try:
        record = json.loads(data)
    except ValueError:
        return {}
    return record if isinstance(record, dict) else {}


def read_outputs(
    base: Path, settings: dict, intent: dict, record_root: Path
) -> tuple[tuple[str, ...] | None, str]:
    data, why = ledger.read_payload(record_root, intent)
    handoff, source = None, ""
    if data is not None:
        try:
            record = json.loads(data)
        except ValueError:
            record = {}
        if record.get("task_outputs"):
            return tuple(record["task_outputs"]), ""
        handoff = record.get("handoff")
    if not handoff:
        match = HANDOFF.search(intent["summary"])
        if match is None:
            return None, why or "no payload here and the summary names no handoff"
        handoff, source = match.group(0), f"inferred from the intent's summary: {match.group(0)}"
    path = review_io.read_handoff_path(paths.handoff_dir(settings, base), handoff)
    if path is None:
        return None, f"{handoff} is not an adopted handoff here"
    found = loop_outputs.parse_outputs(path.read_text(encoding="utf-8"))
    return (tuple(found), source) if found else (None, f"{handoff} names no Outputs")


def run_scoring(
    base: Path,
    settings: dict,
    run: str,
    dirs: ledger.Dirs,
    auditor: Auditor | None,
    record_root: Path | None = None,
) -> agent_score.Score | str:
    root = record_root or ledger.read_record_root(base)
    ledger_events, trace_events = read_streams(dirs)
    intent = agent_score.find_intent(ledger_events, run)
    if intent is None:
        return f"no agent:run intent for {run}"
    trace = agent_score.build_trace(ledger_events, trace_events, intent)
    record = read_record(root, intent)
    task = record.get("task")
    handoff = record.get("handoff")
    trace = agent_score.with_record(
        trace,
        ledger_events,
        task if isinstance(task, str) and task else None,
        handoff if isinstance(handoff, str) and handoff else None,
    )
    data, dimensions, rubric = read_role(base, trace.role)
    if data is None or not dimensions:
        return f"role `{trace.role}` or its rubric is not here"
    tools = [str(t) for t in data.get("tools") or []]
    facts = agent_score.facts_of(trace, tools, [str(s) for s in data.get("slice") or []])
    outputs, why = read_outputs(base, settings, intent, root)
    coded = agent_score.code_verdicts(dimensions, facts, trace, outputs, why)
    judged: dict[str, agent_score.Verdict] = {}
    absent = "the auditor was not run"
    if auditor is not None and agent_score.judged_dimensions(dimensions):
        name = f"{trace.run}-{events.new_ulid()}.md"
        brief = paths.scratch_dir(settings, root) / "agent-score" / name
        text = agent_score.auditor_brief(trace, facts, dimensions, rubric)
        clean_fs.write_payload(root, brief, text)
        task = agent_score.auditor_task(trace, dimensions, str(brief))
        known = frozenset(e["id"] for e in trace.events)
        reply = auditor(task, brief)
        judged = agent_score.parse_reply(reply, dimensions, known)
        exited = AUDITOR_EXIT.search(reply)
        absent = "the auditor gave no verdict" + (f" ({exited.group(0)})" if exited else "")
    verdicts, result = agent_score.combine(dimensions, coded, judged, absent)
    return agent_score.Score(trace, facts, verdicts, result)


def write_note(dirs: ledger.Dirs, settings: dict, root: Path, score: agent_score.Score) -> str:
    trace = score.trace
    body = {
        "run": trace.run,
        "role": trace.role,
        "intent": trace.intent["id"],
        "result": score.result,
        "verdicts": [
            {"dimension": v.dimension, "gate": v.gate, "verdict": v.verdict,
             "events": list(v.events), "reason": v.reason, "by": v.by}
            for v in score.verdicts
        ],
        "calls": score.facts.calls,
    }  # fmt: skip
    text = json.dumps(body, indent=2, sort_keys=True) + "\n"
    payload = paths.payloads_dir(settings, root) / f"score-{trace.run}-{events.new_ulid()}.json"
    clean_fs.write_payload(root, payload, text)
    summary = agent_score.note_summary(trace, score.verdicts, score.result)
    event = events.make_event(
        source="kgme", actor="kgme.oversight", kind="note", job=agent_score.JOB,
        key=f"agent:{trace.role}", ref=trace.intent["id"],
        summary=conductor.tag(events.clip(summary)),
        payload_ref=payload.relative_to(root).as_posix(), payload_sha256=sha256_text(text),
    )  # fmt: skip
    return ledger.append(event, dirs)


def run_score(
    base: Path,
    settings: dict,
    run: str,
    dirs: ledger.Dirs | None = None,
    auditor: Auditor | None = None,
) -> int:
    dirs = dirs or ledger.read_default_dirs(settings, base)
    root = ledger.read_record_root(base)
    score = run_scoring(base, settings, run, dirs, auditor, root)
    if isinstance(score, str):
        print(f"kgme agent score: {score}", file=sys.stderr)
        return 2
    for line in agent_score.render_score(score):
        print(line)
    print(f"recorded {write_note(dirs, settings, root, score)}")
    return 0


def run_auditor_session(base: Path, settings: dict, launch: Launch | None = None) -> Auditor:
    def run_judge(task: str, brief: Path) -> str:
        from kgme import roles_run

        replies: list[str] = []

        def run_child(argv: list[str], env: dict) -> int:
            done = subprocess.run(argv, env=env, capture_output=True, text=True, check=False)
            replies.append(done.stdout)
            return done.returncode

        start = launch or roles_run.run_agent
        code = start(base, settings, AUDITOR, task, run_child=run_child, headless=True)
        tail = f"\nthe auditor exited {code}\n" if code else ""
        return "".join(replies) + tail

    return run_judge


def run_gap(base: Path, settings: dict, role_id: str, dirs: ledger.Dirs | None = None) -> int:
    dirs = dirs or ledger.read_default_dirs(settings, base)
    data, dimensions, _ = read_role(base, role_id)
    if data is None:
        print(f"kgme agent gap: no role `{role_id}`", file=sys.stderr)
        return 2
    tools = [str(t) for t in data.get("tools") or []]
    slice_paths = [str(s) for s in data.get("slice") or []]
    ledger_events, trace_events = read_streams(dirs)
    notes = agent_score.latest_scores(ledger_events, role_id)
    by_id = {e["id"]: e for e in ledger_events}
    traces = [
        agent_score.build_trace(ledger_events, trace_events, by_id[n["ref"]])
        for n in notes
        if n["ref"] in by_id
    ]
    facts = [agent_score.facts_of(t, tools, slice_paths) for t in traces]
    for line in agent_score.gap_report(role_id, dimensions, notes, facts, tools, slice_paths):
        print(line)
    return 0


def read_eval(path: Path) -> list[dict]:
    with open(path, "rb") as handle:
        return list(tomllib.load(handle).get("run", []))


def run_eval(
    base: Path,
    settings: dict,
    eval_path: Path,
    dirs: ledger.Dirs | None = None,
    record_root: Path | None = None,
    auditor: Auditor | None = None,
) -> int:
    dirs = dirs or ledger.read_default_dirs(settings, base)
    items = read_eval(eval_path)
    labelled: list[tuple[dict[str, str], agent_score.Score]] = []
    missing: list[str] = []
    for item in items:
        score = run_scoring(base, settings, str(item["run"]), dirs, auditor, record_root)
        if isinstance(score, str):
            missing.append(score)
            continue
        labelled.append(({str(k): str(v) for k, v in item.get("labels", {}).items()}, score))
    scorers = ("code",) if auditor is None else ("code", "auditor")
    print(f"eval: {len(labelled)} runs scored of {len(items)} labelled")
    for dimension, (agree, total) in agent_score.agreement(labelled, scorers).items():
        print(f"{dimension}: {agree} of {total} agree")
    for labels, score in labelled:
        for v in score.verdicts:
            if v.by in scorers and labels.get(v.dimension, v.verdict) != v.verdict:
                said = f"labelled {labels[v.dimension]}, scored {v.verdict}"
                print(f"  {score.trace.run} {v.dimension}: {said}: {v.reason}")
    judged = dict.fromkeys(
        d for labels, _ in labelled for d in labels if d not in agent_score.CODE_DIMENSIONS
    )
    if auditor is None:
        for dimension in judged:
            print(f"{dimension}: pending the auditor")
    unscored = Counter(
        v.reason
        for _, s in labelled
        for v in s.verdicts
        if v.by == "code" and v.verdict == "unscored"
    )
    print(f"code verdicts unscored: {sum(unscored.values())}")
    for reason, count in unscored.most_common():
        print(f"  {count}: {reason}")
    misses = agent_score.gate_misses(labelled)
    print(f"gates labelled fail scored pass: {len(misses)}")
    for run, dimension in misses:
        print(f"  {run} {dimension}")
    ledger_events = ledger.read(dirs, stream="ledger")
    print(f"crew task runs with no role key: {agent_score.crew_runs_without_role(ledger_events)}")
    for reason in missing:
        print(f"not scored: {reason}")
    return 1 if misses or missing else 0
