import dataclasses
import hashlib
import re
from pathlib import Path

from kgme import workspace
from kgme.crew import Task

PLAN_FILE = "plan.md"
PLAN_PASS = re.compile(
    r" PASS sha=(?P<sha>[0-9a-f]+) blob=(?P<blob>[0-9a-f]{16}) plan=(?P<plan>\S+)"
)
PLAN_REUSED = re.compile(r" plan reused from run (?P<run>\S+) sha=(?P<sha>[0-9a-f]+)")
INTEGRATED_AT = re.compile(r" integrated at (?P<sha>[0-9a-f]+):")
STARTED_AS = re.compile(r" started: (?P<harness>[a-z]+)/(?P<model>\S*) in ")
RESUMABLE = ("open", "released")
INTERRUPTED = 130
LEFTOVER = 2


@dataclasses.dataclass
class Progress:
    handoff: str
    run: str = ""
    intent: str | None = None
    task: str = ""
    step: str = "start"


@dataclasses.dataclass
class Carried:
    prior: str = ""
    findings: str = ""
    rulings: str = ""
    dispositions: str = ""


@dataclasses.dataclass
class Start:
    done: dict[str, str] = dataclasses.field(default_factory=dict)
    waiting: list[str] = dataclasses.field(default_factory=list)
    gate: dict[str, tuple[Path, dict]] = dataclasses.field(default_factory=dict)
    resume: dict[str, tuple[Path, dict]] = dataclasses.field(default_factory=dict)
    build: list[str] = dataclasses.field(default_factory=list)
    leftover: str = ""
    built_by: dict[str, str] = dataclasses.field(default_factory=dict)


def blob_hash(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def is_verdict(event: dict) -> bool:
    cycle = event["kind"] == "outcome" and event["status"] == "ok"
    return cycle and not (event["key"] or "").startswith("loop:")


def plan_runs(crew_events: list[dict], sha: str) -> set[str]:
    found = set()
    for event in crew_events:
        summary = event["summary"] or ""
        named = PLAN_PASS.search(summary) or PLAN_REUSED.search(summary)
        if event["kind"] == "note" and named and named["sha"] == sha:
            found.add(str(event["run_id"]))
    return found


def done_builders(tasks: list[Task], start: Start) -> list[str]:
    return [start.built_by.get(t.name, t.harness) for t in tasks if t.name in start.done]


def with_record(task: Task, start: Start) -> Task:
    held = start.gate.get(task.name) or start.resume.get(task.name)
    if held is None:
        return task
    record = held[1]
    harness = str(record.get("harness") or task.harness)
    return dataclasses.replace(task, harness=harness, model=str(record.get("model") or ""))


def settle_waiting(tasks: list[Task], start: Start) -> None:
    grew = True
    while grew:
        grew = False
        for task in tasks:
            if task.name not in start.waiting and any(a in start.waiting for a in task.after):
                start.waiting.append(task.name)
                grew = True
    start.build = [n for n in start.build if n not in start.waiting]
    start.gate = {k: v for k, v in start.gate.items() if k not in start.waiting}
    start.resume = {k: v for k, v in start.resume.items() if k not in start.waiting}


def start_line(handoff: str, tasks: list[Task], start: Start) -> str:
    order = [t.name for t in tasks]

    def named(names) -> str:
        return ", ".join(n for n in order if n in names) or "none"

    building = [n for n in [*start.build, *start.resume] if n not in start.waiting]
    line = f"kgme crew {handoff}: done: {named(start.done)}; to build: {named(building)}"
    if start.gate:
        line += f"; to the merge gate: {named(start.gate)}"
    return line + f"; waiting on a quarantined one: {named(start.waiting)}"


def done_rows(tasks: list[Task], start: Start) -> list[dict]:
    return [
        {
            "name": t.name,
            "status": f"integrated earlier at {start.done[t.name]}",
            "harness": start.built_by.get(t.name, t.harness),
            "model": t.model,
        }
        for t in tasks
        if t.name in start.done
    ]


def passed_result(start: Start, task: Task) -> dict | None:
    if task.name not in start.gate:
        return None
    return {"status": "closed", "reason": "passed review in an earlier run", "audits": []}


def left_open(progress: Progress, everything: list[dict]) -> list[dict]:
    if progress.intent is None:
        return []
    handoff = progress.handoff
    units = {f"review:{handoff}:plan", f"review:{handoff}:integration"}
    if progress.task:
        units.add(f"review:{workspace.unit(handoff, progress.task)}")
    ordered = sorted(everything, key=lambda e: e["id"])
    intents = [e for e in ordered if e["kind"] == "intent"]
    roots = {progress.intent}
    for name in units:
        first = [e["id"] for e in intents if e["job"] == name]
        roots.update(first[:1])
    closed = {e["ref"] for e in ordered if e["kind"] == "outcome" and e["ref"]}
    found = []
    for event in ordered:
        if event["id"] <= progress.intent:
            continue
        if event["job"] in units or event["parent"] in roots:
            roots.add(event["id"])
            if event["kind"] == "intent" and event["id"] not in closed:
                found.append(event)
    return found


def removed_line(name: str, record: dict | None) -> str:
    branch = str((record or {}).get("branch") or "")
    if not branch:
        return f"{name}: removed"
    return f"{name}: removed; branch {branch} stays, `git branch -D {branch}` deletes it"
