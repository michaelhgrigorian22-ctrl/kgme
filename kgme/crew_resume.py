import dataclasses
import hashlib
import os
import re
import signal
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from kgme import conductor, crew, events, ledger, review, review_io, workspace
from kgme.crew import Task
from kgme.sync_git import run_git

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


def read_blob(places: review_io.Places, handoff: str) -> str:
    path = review_io.read_handoff_path(places.handoff_dir, handoff)
    return blob_hash(path.read_bytes())[:16] if path is not None and path.is_file() else ""


def read_plan_pass_summary(
    handoff: str, cycle: int, sha: str, places: review_io.Places, folder: Path
) -> str:
    plan = (folder / PLAN_FILE).relative_to(places.scratch).as_posix()
    blob = read_blob(places, handoff)
    return f"crew {handoff} plan {cycle} PASS sha={sha} blob={blob} plan={plan}"


def _event(progress: Progress, kind: str, key: str, summary: str, **more) -> dict:
    return events.make_event(
        source="kgme",
        actor="kgme.crew",
        kind=kind,
        job=f"crew:{progress.handoff}",
        key=key,
        run_id=progress.run or None,
        parent=progress.intent,
        summary=conductor.tag(events.clip(summary)),
        **more,
    )


def read_crew_events(handoff: str, dirs: ledger.Dirs) -> list[dict]:
    return [e for e in ledger.read(dirs, stream="ledger") if e["job"] == f"crew:{handoff}"]


def run_reused_plan(
    progress: Progress, places: review_io.Places, folder: Path, fresh: bool
) -> str | None:
    if fresh:
        return None
    blob = read_blob(places, progress.handoff)
    for event in reversed(read_crew_events(progress.handoff, places.dirs)):
        found = PLAN_PASS.search(event["summary"] or "")
        if event["kind"] != "note" or not found or found["blob"] != blob:
            continue
        path = places.scratch / found["plan"]
        if not path.is_file():
            return None
        text = path.read_text(encoding="utf-8")
        if crew.plan_sha(text) != found["sha"]:
            return None
        if not read_standing_pass(f"{progress.handoff}:plan", text, places):
            return None
        review_io.write_text(folder / PLAN_FILE, text)
        line = f"plan reused from run {event['run_id']}"
        ledger.append(
            _event(
                progress,
                "note",
                "plan:reused",
                f"crew {progress.handoff} {line} sha={found['sha']}",
            ),
            places.dirs,
        )
        print(f"kgme crew {progress.handoff}: {line}")
        return text
    return None


def read_carried(unit_name: str, places: review_io.Places, run: str, rulings: str) -> Carried:
    state = review.loop_state(review_io.read_handoff_events(unit_name, places.dirs))
    if not state.cycles:
        return Carried()
    findings = ""
    if state.open_ids and state.last_audit:
        findings = review_io.read_audit_table(places.audit_dir, state.last_audit)
    if findings:
        said = f"the findings of {state.last_audit} were given to the planner with the handoff"
    else:
        said = f"the last review of this unit, {state.last_audit or 'unrecorded'}, blocked nothing"
    return Carried(
        read_last_plan(unit_name, places) if findings else "",
        findings,
        rulings,
        f"(crew run {run} plans again from the handoff, review cycle {state.cycles + 1}; {said})",
    )


def read_last_plan(unit_name: str, places: review_io.Places) -> str:
    handoff = unit_name.rsplit(":", 1)[0]
    for event in reversed(read_crew_events(handoff, places.dirs)):
        path = places.scratch / "crew" / str(event["run_id"]) / PLAN_FILE
        if event["kind"] == "intent" and path.is_file():
            return path.read_text(encoding="utf-8")
    return ""


def read_new_run_dispositions(unit_name: str, places: review_io.Places, head: str) -> str:
    state = review.loop_state(review_io.read_handoff_events(unit_name, places.dirs))
    if not state.cycles:
        return ""
    return (
        f"(a later crew run reviews this unit again, cycle {state.cycles + 1}; the diff is the "
        f"integration head {head[:12]}; the last review was {state.last_audit or 'unrecorded'})"
    )


def is_verdict(event: dict) -> bool:
    cycle = event["kind"] == "outcome" and event["status"] == "ok"
    return cycle and not (event["key"] or "").startswith("loop:")


def read_standing_pass(unit_name: str, patch: str, places: review_io.Places) -> bool:
    history = review_io.read_handoff_events(unit_name, places.dirs)
    state = review.loop_state(history)
    if state.active_halt or state.halt:
        return False
    verdicts = [e["summary"] or "" for e in history if is_verdict(e)]
    if not verdicts:
        return False
    found = review.SHA_TOKEN.search(verdicts[-1])
    sha = review_io.sha256_text(patch)[:16]
    return " PASS " in verdicts[-1] and found is not None and found["sha"] == sha


def run_standing_plan(handoff: str, plan: str, places: review_io.Places) -> bool:
    if not read_standing_pass(f"{handoff}:plan", plan, places):
        return False
    blob, sha = read_blob(places, handoff), crew.plan_sha(plan)
    for event in read_crew_events(handoff, places.dirs):
        found = PLAN_PASS.search(event["summary"] or "")
        if found and found["blob"] == blob and found["sha"] == sha:
            print(f"kgme crew {handoff}: plan PASS reused, the same plan for the same handoff")
            return True
    return False


def read_fork_point(main: Path, base: str, head: str) -> str:
    found = run_git(["merge-base", base, head], main, check=False)
    return found.stdout.strip() if found.returncode == 0 and found.stdout.strip() else base


def read_plan_runs(crew_events: list[dict], sha: str) -> set[str]:
    found = set()
    for event in crew_events:
        summary = event["summary"] or ""
        named = PLAN_PASS.search(summary) or PLAN_REUSED.search(summary)
        if event["kind"] == "note" and named and named["sha"] == sha:
            found.add(str(event["run_id"]))
    return found


def read_ref(main: Path, ref: str) -> str:
    found = run_git(["rev-parse", "--verify", "--quiet", ref], main, check=False)
    return found.stdout.strip() if found.returncode == 0 else ""


def read_done(
    handoff: str, main: Path, places: review_io.Places, tasks: list[Task], sha: str
) -> dict[str, str]:
    head = read_ref(main, f"refs/heads/{workspace.integration_branch(handoff)}")
    if not head:
        return {}
    crew_events = read_crew_events(handoff, places.dirs)
    plan_runs = read_plan_runs(crew_events, sha)
    names = {t.name for t in tasks}
    done: dict[str, str] = {}
    for event in crew_events:
        key = event["key"] or ""
        found = INTEGRATED_AT.search(event["summary"] or "")
        name = key.removeprefix("task:").removesuffix(":integrated")
        if (
            event["kind"] == "note"
            and key.endswith(":integrated")
            and name in names
            and str(event["run_id"]) in plan_runs
            and found
        ):
            ancestor = run_git(
                ["merge-base", "--is-ancestor", found["sha"], head], main, check=False
            )
            if ancestor.returncode == 0:
                done[name] = found["sha"]
    return done


def read_built_by(handoff: str, places: review_io.Places, names: set[str]) -> dict[str, str]:
    built_by: dict[str, str] = {}
    for event in read_crew_events(handoff, places.dirs):
        key = event["key"] or ""
        name = key.removeprefix("task:").removesuffix(":start")
        found = STARTED_AS.search(event["summary"] or "")
        if event["kind"] == "note" and key.endswith(":start") and name in names and found:
            built_by[name] = found["harness"]
    return built_by


def done_builders(tasks: list[Task], start: Start) -> list[str]:
    return [start.built_by.get(t.name, t.harness) for t in tasks if t.name in start.done]


def write_held_task(settings: dict, main: Path, task: Task, record: dict, start: Start) -> dict:
    if task.name not in start.resume or not task.model:
        return record
    if (record.get("harness"), record.get("model")) == (task.harness, task.model):
        return record
    record = record | {"harness": task.harness, "model": task.model}
    name = workspace.workspace_name(task.handoff, task.name)
    workspace.write_record(settings, main, name, record)
    return record


def with_record(task: Task, start: Start) -> Task:
    held = start.gate.get(task.name) or start.resume.get(task.name)
    if held is None:
        return task
    record = held[1]
    harness = str(record.get("harness") or task.harness)
    return dataclasses.replace(task, harness=harness, model=str(record.get("model") or ""))


def read_task_passed(main: Path, places: review_io.Places, task: Task, record: dict) -> bool:
    head = read_ref(main, f"refs/heads/{record.get('branch', '')}")
    base = str(record.get("base") or "")
    if not head or not base or head == base:
        return False
    patch = subprocess.run(
        ["git", "diff", base, head], capture_output=True, text=True, cwd=main, check=True
    ).stdout
    return read_standing_pass(workspace.unit(task.handoff, task.name), patch, places)


def read_leftover(settings: dict, main: Path, task: Task, record: dict | None, run: str) -> str:
    name = workspace.workspace_name(task.handoff, task.name)
    where = workspace.read_root(settings, main) / name
    clear = f"clear it with `kgme workspace remove {name}`"
    if record is None and where.exists():
        return f"kgme crew: {where} is left with no record; {clear}"
    if record is not None:
        return (
            f"kgme crew: workspace {name} ({record.get('state', '?')}, run "
            f"{record.get('run') or '?'}) blocks task {task.name}; {clear}"
        )
    branch = workspace.branch_name(task.handoff, task.name)
    head = read_ref(main, f"refs/heads/{branch}")
    if head:
        return (
            f"kgme crew: branch {branch} is left from an earlier run with no workspace; clear "
            f"it with `git branch -m {branch} {branch}-{head[:8]}`"
        )
    return ""


def read_start(
    settings: dict,
    main: Path,
    places: review_io.Places,
    tasks: list[Task],
    run: str,
    folder: Path,
    fresh: bool,
) -> Start:
    start = Start()
    if not tasks:
        return start
    plan = folder / PLAN_FILE
    sha = crew.plan_sha(plan.read_text(encoding="utf-8")) if plan.is_file() else ""
    handoff = tasks[0].handoff
    if not fresh and sha:
        start.done = read_done(handoff, main, places, tasks, sha)
        start.built_by = read_built_by(handoff, places, set(start.done))
    root = workspace.read_root(settings, main)
    for task in tasks:
        if task.name in start.done:
            continue
        name = workspace.workspace_name(handoff, task.name)
        record = workspace.read_record(settings, main, name)
        state = (record or {}).get("state")
        if not fresh and state == "quarantined":
            start.waiting.append(task.name)
            continue
        where = root / name
        fits = record is not None and list(record.get("outputs", [])) == list(task.outputs)
        if not fresh and fits and state in RESUMABLE and where.is_dir():
            if read_task_passed(main, places, task, record):
                start.gate[task.name] = (where, record)
            else:
                start.resume[task.name] = (where, record)
            continue
        line = read_leftover(settings, main, task, record, run)
        if line:
            start.leftover = line
            return start
        start.build.append(task.name)
    settle_waiting(tasks, start)
    return start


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


def write_closing(progress: Progress, places: review_io.Places, summary: str, **more) -> None:
    if progress.intent is None:
        return
    ledger.append(
        _event(
            progress,
            "outcome",
            f"crew:{progress.handoff}:{progress.run}",
            summary,
            ref=progress.intent,
            **more,
        ),
        places.dirs,
    )


def run_leftover(progress: Progress, places: review_io.Places, line: str) -> int:
    print(line, file=sys.stderr)
    write_closing(
        progress,
        places,
        f"crew {progress.handoff}: a leftover blocks the start: {line.removeprefix('kgme crew: ')}",
        status="refused",
        class_="blocking",
    )
    return LEFTOVER


def read_left_open(progress: Progress, everything: list[dict]) -> list[dict]:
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


def write_children_closed(progress: Progress, places: review_io.Places) -> None:
    for intent in read_left_open(progress, ledger.read(places.dirs)):
        ledger.append(
            events.make_event(
                source="kgme",
                actor="kgme.crew",
                kind="outcome",
                job=intent["job"],
                key=intent["key"],
                run_id=intent["run_id"],
                parent=intent["parent"],
                ref=intent["id"],
                status="error",
                class_="transient",
                summary=events.clip(f"ended by the stop of crew run {progress.run}"),
            ),
            places.dirs,
        )


def run_group_ended(record: dict) -> None:
    try:
        workspace.kill_recorded_group(record)
        return
    except (OSError, subprocess.SubprocessError):
        pass
    pgid = record.get("pgid")
    if isinstance(pgid, int) and pgid > 1:
        try:
            os.killpg(pgid, signal.SIGTERM)
        except OSError:
            pass


def write_interrupted(
    settings: dict, main: Path, places: review_io.Places, progress: Progress
) -> int:
    where = f"task {progress.task}" if progress.task else "no task"
    left = ""
    if progress.task:
        name = workspace.workspace_name(progress.handoff, progress.task)
        record = workspace.read_record(settings, main, name)
        if record is not None:
            run_group_ended(record)
            left = f"; workspace {name} left open"
    line = f"interrupted in {where} at {progress.step}{left}"
    write_children_closed(progress, places)
    write_closing(
        progress,
        places,
        f"crew {progress.handoff} run {progress.run} {line}",
        status="error",
        class_="transient",
    )
    print(f"kgme crew: {line}; start it again to continue", file=sys.stderr)
    return INTERRUPTED


def run_stoppable(
    steps: Callable[[], int],
    settings: dict,
    main: Path,
    places: review_io.Places,
    progress: Progress,
) -> int:
    try:
        return steps()
    except KeyboardInterrupt:
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            return write_interrupted(settings, main, places, progress)
        finally:
            signal.signal(signal.SIGINT, previous)


def removed_line(name: str, record: dict | None) -> str:
    branch = str((record or {}).get("branch") or "")
    if not branch:
        return f"{name}: removed"
    return f"{name}: removed; branch {branch} stays, `git branch -D {branch}` deletes it"
