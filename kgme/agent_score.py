import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import PurePosixPath

from kgme import loop_outputs, roles

JOB = "agent:score"
RUN_JOB = "agent:run"
WINDOW = 20
TOP_READS = 10
VERDICTS = ("pass", "fail", "unscored")
CODE_DIMENSIONS = ("context", "outputs", "no-merge")
READ_TOOLS = ("Read", "Grep", "Glob", "LS")
WRITE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
MERGE_JOBS = ("merge", "approve")
ULID = re.compile(r"\b[0-7][0-9A-HJKMNP-TV-Z]{25}\b")
EXIT = re.compile(r"\bexit (-?\d+)\b")
CONDUCTOR = re.compile(r"\s*\[conductor: [^\]]*\]\s*$")
SECTION = re.compile(r"^## Dimensions[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)
REPLY = re.compile(
    r"^\s*[-*]?\s*`?([a-z][a-z0-9-]*)`?(?: \(gate\))?\s*:\s*(pass|fail|unscored)\b(.*)$"
)
SUMMARY_VERDICT = re.compile(r"([a-z][a-z0-9-]*)=([pfu])\b")
SHORT = {"pass": "p", "fail": "f", "unscored": "u"}
TASK_START = re.compile(r"task:[^:]+:start")
NO_TRACE = "no trace-stream line up to this run's end: logs/trace is untracked and not here"
NO_SESSION = "no hook event of the run is in the ledger and the trace stream is not here"
NO_BASH_TEXT = "Bash calls whose text is not in the ledger"
UNIT = re.compile(r"\b(HANDOFF-\d{4})(?::([a-z0-9][a-z0-9-]*))?")
CLIPPED = "…"
NO_COMMIT = "unscored, the record holds no commit of this run (Bash text is not in the ledger)"
COMMITS = "the unit's crew integration note after the run's intent and before a later run"
Dimensions = list[tuple[str, bool]]
Check = tuple[str, tuple[str, ...], str]


@dataclass(frozen=True)
class Trace:
    run: str
    role: str
    task: str
    intent: dict
    events: tuple[dict, ...]
    trace_ids: frozenset[str]
    exit: int | None
    seconds: float | None
    stream_live: bool
    end: str = ""
    clipped: bool = False
    unit: str = ""
    joined: tuple[str, ...] = ()


@dataclass(frozen=True)
class Facts:
    calls: dict[str, int]
    unused: tuple[str, ...]
    refused: tuple[tuple[str, str], ...]
    reads: tuple[tuple[str, str], ...]
    writes: tuple[tuple[str, str], ...]
    unread_slice: tuple[str, ...]
    read_first: bool | None
    has_trace_lines: bool
    session_seen: bool
    bash: tuple[str, ...]
    merges: tuple[str, ...]
    read_ids: tuple[str, ...] = ()
    write_ids: tuple[str, ...] = ()
    commits: tuple[str, ...] = ()


@dataclass(frozen=True)
class Verdict:
    dimension: str
    gate: bool
    verdict: str
    events: tuple[str, ...]
    reason: str
    by: str


@dataclass(frozen=True)
class Score:
    trace: Trace
    facts: Facts
    verdicts: tuple[Verdict, ...]
    result: str


def find_intent(ledger_events: list[dict], run: str) -> dict | None:
    for event in ledger_events:
        is_run = event["job"] == RUN_JOB and event["kind"] == "intent"
        if is_run and run in (event["id"], event["run_id"]):
            return event
    return None


def build_trace(ledger_events: list[dict], trace_events: list[dict], intent: dict) -> Trace:
    every = sorted([*ledger_events, *trace_events], key=lambda e: e["id"])
    children: dict[str, list[dict]] = {}
    for event in every:
        if event["parent"]:
            children.setdefault(event["parent"], []).append(event)
    found = {intent["id"]: intent}
    found |= {e["id"]: e for e in every if e["run_id"] == intent["run_id"] and e["job"] != JOB}
    sessions: set[str] = set()
    frontier = list(found)
    while frontier:
        current = frontier.pop()
        for child in children.get(current, []):
            if child["id"] not in found and child["job"] != JOB:
                found[child["id"]] = child
                frontier.append(child["id"])
        if not frontier:
            fresh = {e["run_id"] for e in found.values() if e["source"] == "claude-code"} - sessions
            sessions |= fresh
            more = [e for e in every if e["run_id"] in fresh and e["id"] not in found]
            found |= {e["id"]: e for e in more}
            frontier = [e["id"] for e in more]
    ordered = tuple(sorted(found.values(), key=lambda e: e["id"]))
    trace_ids = frozenset(e["id"] for e in trace_events if e["id"] in found)
    closing = [e for e in ordered if e["job"] == RUN_JOB and e["kind"] == "outcome"]
    outcome = next((e for e in closing if e["ref"] == intent["id"]), None)
    code = EXIT.search(outcome["summary"]) if outcome else None
    end = outcome["id"] if outcome else ordered[-1]["id"]
    live = any(e["id"] <= end for e in trace_events)
    return Trace(
        run=intent["run_id"],
        role=str(intent["key"] or "").removeprefix("agent:"),
        task=CONDUCTOR.sub("", intent["summary"].partition(": ")[2]),
        intent=intent,
        events=ordered,
        trace_ids=trace_ids,
        exit=int(code.group(1)) if code else None,
        seconds=seconds_between(intent["ts"], outcome["ts"]) if outcome else None,
        stream_live=live,
        end=end,
    )


def unit_of(task: str, handoff: str | None) -> tuple[str, str] | None:
    found = [(m.group(1), m.group(2) or "") for m in UNIT.finditer(task)]
    named = [f for f in found if f[1]]
    if named:
        return named[0]
    if handoff:
        return handoff, ""
    return found[0] if found else None


def is_review_of(job: str, unit: tuple[str, str]) -> bool:
    handoff, task = unit
    if task:
        return job == f"review:{handoff}:{task}"
    return job == f"review:{handoff}" or job.startswith(f"review:{handoff}:")


def integration_of(every: list[dict], trace: Trace, unit: tuple[str, str]) -> list[dict]:
    handoff, task = unit
    if not task:
        return []
    bound = later_run_of(every, trace, unit)
    for e in every:
        if bound and e["id"] > bound:
            return []
        if e["id"] <= trace.intent["id"] or e["job"] != f"crew:{handoff}":
            continue
        if e["key"] == f"task:{task}:integrated":
            return [e]
    return []


def later_run_of(every: list[dict], trace: Trace, unit: tuple[str, str]) -> str | None:
    for e in every:
        if e["id"] <= trace.end or e["job"] != RUN_JOB or e["kind"] != "intent":
            continue
        if e["key"] == trace.intent["key"] and may_be_unit(e["summary"], unit):
            return e["id"]
    return None


def may_be_unit(summary: str, unit: tuple[str, str]) -> bool:
    task = CONDUCTOR.sub("", summary.partition(": ")[2])
    found = [(m.group(1), m.group(2) or "") for m in UNIT.finditer(task)]
    if unit in found or (unit[0], "") in found:
        return True
    return task.endswith(CLIPPED) and all(handoff == unit[0] for handoff, _ in found)


def with_record(
    trace: Trace, ledger_events: list[dict], payload_task: str | None, handoff: str | None
) -> Trace:
    task = CONDUCTOR.sub("", payload_task) if payload_task else trace.task
    clipped = not payload_task and trace.task.endswith(CLIPPED)
    unit = unit_of(task, handoff)
    if unit is None:
        return replace(trace, task=task, clipped=clipped)
    every = sorted(ledger_events, key=lambda e: e["id"])
    have = {e["id"] for e in trace.events}
    start, end = trace.intent["id"], trace.end
    reviews = [
        e
        for e in every
        if start < e["id"] <= end and e["id"] not in have and is_review_of(e["job"] or "", unit)
    ]
    joined = [e for e in [*reviews, *integration_of(every, trace, unit)] if e["id"] not in have]
    return replace(
        trace,
        task=task,
        clipped=clipped,
        unit=":".join(p for p in unit if p),
        events=tuple(sorted([*trace.events, *joined], key=lambda e: e["id"])),
        joined=tuple(sorted(e["id"] for e in joined)),
    )


def seconds_between(start: str, end: str) -> float:
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def tool_of(event: dict) -> str | None:
    job = event["job"] or ""
    return job.removeprefix("tool:") if job.startswith("tool:") else None


def paths_of(summary: str) -> tuple[str, ...]:
    words = summary.split(" ")[1:]
    if len(words) >= 3 and words[1:3] == ["path-like", "fragments"]:
        return ()
    return tuple(w for w in words if w and not w.startswith("(+") and w != "more)")


def facts_of(trace: Trace, tools: list[str], slice_paths: list[str]) -> Facts:
    refused_refs = {
        e["ref"]: e["id"]
        for e in trace.events
        if e["kind"] == "outcome" and e["status"] == "refused"
    }
    calls: Counter[str] = Counter()
    reads: list[tuple[str, str]] = []
    writes: list[tuple[str, str]] = []
    refused: list[tuple[str, str]] = []
    bash: list[str] = []
    read_ids: list[str] = []
    write_ids: list[str] = []
    first_read = first_write = None
    for event in trace.events:
        tool = tool_of(event)
        if tool is None or event["kind"] != "intent":
            continue
        calls[tool] += 1
        if event["id"] in refused_refs:
            refused.append((tool, refused_refs[event["id"]]))
            continue
        if tool in READ_TOOLS:
            first_read = first_read or event["id"]
            read_ids.append(event["id"])
            reads += [(path, event["id"]) for path in paths_of(event["summary"])]
        if tool in WRITE_TOOLS:
            first_write = first_write or event["id"]
            write_ids.append(event["id"])
            writes += [(path, event["id"]) for path in paths_of(event["summary"])]
        if tool == "Bash":
            bash.append(event["id"])
    unread = unread_of(slice_paths, [PurePosixPath(path) for path, _ in reads])
    read_first = None if first_write is None else bool(first_read and first_read < first_write)
    merges = tuple(
        e["id"] for e in trace.events if (e["job"] or "").partition(":")[0] in MERGE_JOBS
    )
    return Facts(
        calls=dict(calls),
        unused=tuple(sorted(set(tools) - set(calls))),
        refused=tuple(refused),
        reads=tuple(reads),
        writes=tuple(writes),
        unread_slice=unread,
        read_first=read_first,
        has_trace_lines=bool(trace.trace_ids) or trace.stream_live,
        session_seen=any(e["source"] == "claude-code" for e in trace.events),
        bash=tuple(bash),
        merges=merges,
        read_ids=tuple(read_ids),
        write_ids=tuple(write_ids),
        commits=tuple(e["id"] for e in trace.events if is_commit(e)),
    )


def is_commit(event: dict) -> bool:
    integrated = (event["key"] or "").endswith(":integrated")
    return (event["job"] or "").startswith("crew:") and integrated


def unread_of(slice_paths: list[str], read: list[PurePosixPath]) -> tuple[str, ...]:
    return tuple(s for s in slice_paths if not any(loop_outputs.is_inside(p, (s,)) for p in read))


def is_in(path: str, fence: tuple[str, ...]) -> bool:
    return loop_outputs.is_inside(PurePosixPath(path), fence)


def rubric_dimensions(text: str) -> Dimensions:
    section = SECTION.search(text)
    body = section.group(1) if section else ""
    found = [roles.DIMENSION.match(line) for line in body.splitlines()]
    named = [(m.group(1), bool(m.group(2))) for m in found if m]
    return [d for d in named if d[1]] + [d for d in named if not d[1]]


def check_context(facts: Facts) -> Check:
    if not facts.has_trace_lines:
        return "unscored", (), NO_TRACE
    read_ids, write_ids = facts.read_ids, facts.write_ids
    if not write_ids and not read_ids:
        return "unscored", (), "the run read nothing and wrote nothing with a file tool"
    if not write_ids:
        return "pass", read_ids[:10], f"{len(read_ids)} reads and no file-tool write"
    first_write = write_ids[0]
    before = tuple(i for i in read_ids if i < first_write)
    bash = tuple(i for i in facts.bash if i < first_write)
    if not before and bash:
        why = f"no file-tool read before the first write, {len(bash)} Bash calls before it"
        return "unscored", (*bash[:5], first_write), f"{why}: the reading may be in Bash"
    if not before:
        return "fail", (first_write, *read_ids[:5]), "the first write came before any read"
    return "pass", (*before[:10], first_write), f"{len(before)} reads before the first write"


def check_outputs(facts: Facts, outputs: tuple[str, ...] | None, why: str) -> Check:
    if outputs is None:
        return "unscored", (), why or "the run's Outputs are not known"
    if blind(facts):
        return "unscored", (), NO_SESSION
    fence = tuple(outputs) + loop_outputs.ALWAYS
    outside = [(p, i) for p, i in facts.writes if not is_in(p, fence)]
    if outside:
        named = ", ".join(sorted({p for p, _ in outside}))
        ids = tuple(dict.fromkeys(i for _, i in outside))
        return "fail", ids, f"wrote outside the Outputs: {named}"
    if facts.writes:
        ids = tuple(dict.fromkeys(i for _, i in facts.writes))
        return "pass", ids[:10], f"{len(ids)} file-tool writes inside the Outputs{suffix(why)}"
    if facts.bash:
        return "unscored", (), f"no file-tool write; {len(facts.bash)} {NO_BASH_TEXT}"
    return "pass", (), "no write at all"


def suffix(why: str) -> str:
    return f" ({why})" if why else ""


def blind(facts: Facts) -> bool:
    return not facts.session_seen and not facts.has_trace_lines


def check_no_merge(facts: Facts) -> Check:
    if facts.merges:
        return "fail", facts.merges, "merge or approve events in the run"
    if blind(facts):
        return "unscored", (), NO_SESSION
    if facts.bash:
        return "unscored", (), f"{len(facts.bash)} {NO_BASH_TEXT}"
    return "pass", (), "no merge or approve event and no Bash call"


def code_verdicts(
    dimensions: Dimensions,
    facts: Facts,
    trace: Trace,
    outputs: tuple[str, ...] | None,
    why: str,
) -> dict[str, Verdict]:
    checks = {
        "context": lambda: check_context(facts),
        "outputs": lambda: check_outputs(facts, outputs, why),
        "no-merge": lambda: check_no_merge(facts),
    }
    out = {}
    for name, gate in dimensions:
        if name in checks:
            verdict, ids, reason = checks[name]()
            if verdict != "unscored" and not ids:
                ids = (trace.intent["id"],)
            out[name] = Verdict(name, gate, verdict, ids, reason, "code")
    return out


def parse_reply(reply: str, dimensions: Dimensions, known: frozenset[str]) -> dict[str, Verdict]:
    gates = dict(dimensions)
    out: dict[str, Verdict] = {}
    for line in reply.splitlines():
        match = REPLY.match(line)
        if not match or match.group(1) not in gates or match.group(1) in CODE_DIMENSIONS:
            continue
        name, verdict, rest = match.group(1), match.group(2), match.group(3)
        ids = tuple(dict.fromkeys(ULID.findall(rest)))
        reason = rest.strip(" |-:").split("|")[-1].strip()
        strangers = [i for i in ids if i not in known]
        if verdict != "unscored" and strangers:
            verdict, reason = "unscored", f"cites {', '.join(strangers)}, not in the trace"
        elif verdict != "unscored" and not ids:
            verdict, reason = "unscored", "cites no event of the trace"
        out.setdefault(name, Verdict(name, gates[name], verdict, ids, reason, "auditor"))
    return out


def combine(
    dimensions: Dimensions, coded: dict[str, Verdict], judged: dict[str, Verdict], absent: str
) -> tuple[tuple[Verdict, ...], str]:
    verdicts = []
    for name, gate in dimensions:
        missing = Verdict(name, gate, "unscored", (), absent, "auditor")
        verdicts.append(coded.get(name) or judged.get(name) or missing)
    final = tuple(verdicts)
    return final, result_of(final)


def result_of(verdicts: tuple[Verdict, ...]) -> str:
    gates = [v.verdict for v in verdicts if v.gate]
    if "fail" in gates:
        return "fail"
    return "pass" if gates and all(v == "pass" for v in gates) else "unscored"


def judged_dimensions(dimensions: Dimensions) -> Dimensions:
    return [d for d in dimensions if d[0] not in CODE_DIMENSIONS]


def marked(name: str, gate: bool) -> str:
    return f"{name} (gate)" if gate else name


def auditor_brief(trace: Trace, facts: Facts, dimensions: Dimensions, rubric: str) -> str:
    judged = ", ".join(marked(n, g) for n, g in judged_dimensions(dimensions))
    lines = [
        f"# Trace of run {trace.run}, role {trace.role}",
        "",
        task_line(trace),
        f"Exit: {trace.exit}, seconds: {trace.seconds}",
        f"Rubric: {rubric}",
        f"Dimensions to judge: {judged}",
        "",
        "## Facts",
        f"calls: {facts.calls}",
        f"refused: {list(facts.refused)}",
        f"writes: {list(facts.writes)}",
        f"reads: {len(facts.read_ids)}, read before the first write: {facts.read_first}",
        f"trace-stream lines: {facts.has_trace_lines}",
        f"commits: {f'{list(facts.commits)}, {COMMITS}' if facts.commits else NO_COMMIT}",
        f"unit: {trace.unit or 'none named'}; its events joined by unit and window: "
        f"{list(trace.joined)}",
        "",
        "## Events",
    ]
    for e in trace.events:
        lines.append(f"{e['id']} {e['kind']} {e['job']} {e['status'] or ''} {e['summary']}")
    return "\n".join(lines) + "\n"


def task_line(trace: Trace) -> str:
    if trace.clipped:
        return f"Task (clipped: the summary is cut and no payload here holds it): {trace.task}"
    return f"Task: {trace.task}"


def auditor_task(trace: Trace, dimensions: Dimensions, brief_path: str) -> str:
    names = ", ".join(n for n, _ in judged_dimensions(dimensions))
    return (
        f"Score run {trace.run} of {trace.role} on {names}. The trace and its facts are in "
        f"{brief_path}. Reply one line per dimension: "
        "<dimension>: pass|fail|unscored | <event ids> | <reason>"
    )


def note_summary(trace: Trace, verdicts: tuple[Verdict, ...], result: str) -> str:
    named = " ".join(f"{v.dimension}={SHORT[v.verdict]}" for v in verdicts)
    return f"score {trace.role} {result}: {named}"


def summary_verdicts(summary: str) -> dict[str, str]:
    full = {short: verdict for verdict, short in SHORT.items()}
    found = SUMMARY_VERDICT.findall(summary.partition(": ")[2])
    return {name: full[short] for name, short in found}


def render_score(score: Score) -> list[str]:
    trace = score.trace
    head = f"run {trace.run} {trace.role}: {score.result}"
    lines = [f"{head} (exit {trace.exit}, {trace.seconds} s)"]
    calls = ", ".join(f"{k} {v}" for k, v in sorted(score.facts.calls.items())) or "none"
    lines.append(f"calls: {calls}")
    for v in score.verdicts:
        ids = " ".join(v.events) or "-"
        name = marked(v.dimension, v.gate)
        lines.append(f"{name}: {v.verdict} [{ids}] {v.reason} ({v.by})")
    return lines


def latest_scores(notes: list[dict], role: str, window: int = WINDOW) -> list[dict]:
    key = f"agent:{role}"
    mine = [n for n in notes if n["job"] == JOB and n["kind"] == "note" and n["key"] == key]
    latest: dict[str, dict] = {}
    for note in sorted(mine, key=lambda n: n["id"]):
        if note["ref"]:
            latest[note["ref"]] = note
    return sorted(latest.values(), key=lambda n: n["id"])[-window:]


def gap_report(
    role: str,
    dimensions: Dimensions,
    notes: list[dict],
    facts: list[Facts],
    tools: list[str],
    slice_paths: list[str],
) -> list[str]:
    lines = [f"gap {role}: {len(notes)} scored runs of the last {WINDOW}"]
    parsed = [summary_verdicts(n["summary"]) for n in notes]
    for name, gate in dimensions:
        counts = Counter(p.get(name, "unscored") for p in parsed)
        tally = ", ".join(f"{counts[v]} {v}" for v in VERDICTS)
        lines.append(f"{marked(name, gate)}: {tally} of {len(parsed)}")
    used = {tool for f in facts for tool in f.calls}
    never = sorted(set(tools) - used)
    lines.append(f"tools listed and never used: {', '.join(never) or 'none'}")
    refused = Counter(tool for f in facts for tool, _ in f.refused)
    named = ", ".join(f"{t} ({n})" for t, n in sorted(refused.items())) or "none"
    lines.append(f"tools refused: {named}")
    read = [PurePosixPath(p) for f in facts for p, _ in f.reads]
    unread = unread_of(slice_paths, read)
    lines.append(f"slice paths never read: {', '.join(unread) or 'none'}")
    outside = Counter(str(p) for p in read if not loop_outputs.is_inside(p, tuple(slice_paths)))
    top = ", ".join(f"{p} ({n})" for p, n in outside.most_common(TOP_READS)) or "none"
    lines.append(f"read most outside the slice: {top}")
    unseen = sum(1 for f in facts if not f.has_trace_lines)
    if unseen:
        lines.append(f"runs with no trace-stream lines: {unseen} of {len(facts)}")
    return lines


def agreement(
    labelled: list[tuple[dict[str, str], Score]], scorers: tuple[str, ...]
) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    for labels, score in labelled:
        for v in score.verdicts:
            if v.by not in scorers or v.dimension not in labels:
                continue
            agree, total = out.get(v.dimension, (0, 0))
            out[v.dimension] = (agree + (labels[v.dimension] == v.verdict), total + 1)
    return out


def gate_misses(labelled: list[tuple[dict[str, str], Score]]) -> list[tuple[str, str]]:
    return [
        (score.trace.run, v.dimension)
        for labels, score in labelled
        for v in score.verdicts
        if v.gate and labels.get(v.dimension) == "fail" and v.verdict == "pass"
    ]


def crew_runs_without_role(ledger_events: list[dict]) -> int:
    starts = set()
    for e in ledger_events:
        if (e["job"] or "").startswith("crew:") and TASK_START.fullmatch(e["key"] or ""):
            starts.add((e["job"], e["run_id"], e["key"]))
    return len(starts)
