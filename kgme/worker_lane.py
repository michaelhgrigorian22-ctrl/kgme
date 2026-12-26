import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from kgme import (
    cheap,
    crew,
    diff_lane,
    events,
    land,
    ledger,
    loop_outputs,
    nous_worker,
    paths,
    review,
    session,
    workspace,
)
from kgme.sync_git import run_git

ACTOR = "kgme.worker_lane"
MAX_TRIES = 2
SESSION_TIMEOUT = 3600
LINK_MODES = ("120000", "160000")
NOT_RUN = "sandbox-exec:"
FAILURES = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)
COLUMNS = ("task", "try", "model", "seconds", "tokens", "result", "verdict")
MEASURED = re.compile(
    r"^lane \S+ try=(?P<count>\d+) model=(?P<model>\S+) seconds=(?P<seconds>\d+) "
    r"tokens=(?P<tokens>\S+) (?P<result>green|red|not started)"
)


@dataclass(frozen=True)
class Lane:
    unit: str
    tree: Path
    head: str
    outputs: tuple[str, ...]
    acceptance: str
    closed: tuple[str, ...]
    prompt: str


def top(path: str) -> str:
    return land.fold(path).partition("/")[0]


def closed_paths(acceptance: str) -> tuple[str, ...]:
    words = (w.partition("::")[0].rpartition("=")[2] for w in shlex.split(acceptance))
    found = (posixpath.normpath(w) for w in words)
    return tuple(dict.fromkeys(p for p in found if top(p) == "tests"))


def is_closed(path: str, closed: tuple[str, ...]) -> bool:
    here = land.fold(path)
    under = (land.fold(c) for c in closed)
    named = any(here == c or here.startswith(f"{c}/") for c in under)
    return named or posixpath.basename(here) == "conftest.py"


def safety_outputs(outputs: tuple[str, ...]) -> list[str]:
    held = [land.fold(p) for p in (*land.PROTECTED_FILES, *land.PROTECTED_PREFIXES)]
    found = []
    for output in outputs:
        folder = f"{output.rstrip('/')}/"
        inside = any(h.startswith(land.fold(folder)) for h in held)
        if inside or land.protected([output, folder]):
            found.append(output)
    return found


def refused_paths(
    touched: dict[str, str], outputs: tuple[str, ...], closed: tuple[str, ...]
) -> list[str]:
    return sorted(
        path
        for path, modes in touched.items()
        if not loop_outputs.is_inside(PurePosixPath(path), outputs)
        or is_closed(path, closed)
        or top(path) in cheap.EXCLUDED
        or land.protected([path])
        or any(mode in modes for mode in LINK_MODES)
    )


def parse_raw(raw: str) -> dict[str, str]:
    fields = raw.split("\0")
    return {path: head for head, path in zip(fields[::2], fields[1::2], strict=False)}


def build_prompt(handoff: str, record: dict, closed: tuple[str, ...], text: str) -> str:
    def ticked(names: tuple[str, ...]) -> str:
        return ", ".join(f"`{n}`" for n in names)

    return (
        f"Build one task of {handoff}: make `{record['acceptance']}` exit 0. Work only in this "
        f"directory, and change only these paths: {ticked(tuple(record['outputs']))}. Never edit "
        f"{ticked(closed)} or a conftest.py: one change outside these limits and the whole patch "
        "is refused. Commit nothing. Stop as soon as the command exits 0, or when it needs a file "
        f"outside these limits; then say which.\n\nThe task: {record.get('description') or '-'}"
        f"\n\nThe handoff:\n\n{text}"
    )


def read_names(args: list[str], tree: Path) -> list[str]:
    return [n for n in run_git([*args, "-z"], tree).stdout.split("\0") if n]


def read_unstaged(tree: Path) -> list[str]:
    changed = read_names(["diff", "--name-only"], tree)
    return changed + read_names(["ls-files", "--others", "--exclude-standard"], tree)


def read_uncommitted(tree: Path) -> list[str]:
    return read_names(["diff", "--cached", "--name-only"], tree) + read_unstaged(tree)


def read_touched(tree: Path, patch: Path) -> dict[str, str]:
    with tempfile.TemporaryDirectory() as folder:
        index = {"GIT_INDEX_FILE": str(Path(folder) / "index")}
        run_git(["read-tree", "HEAD"], tree, extra_env=index)
        run_git(["apply", "--cached", str(patch)], tree, extra_env=index)
        shape = ["diff", "--cached", "--raw", "-z", "--no-renames", "HEAD"]
        return parse_raw(run_git(shape, tree, extra_env=index).stdout)


def read_lane(handoff: str, task: str, main: Path, settings: dict) -> Lane:
    name = workspace.workspace_name(handoff, task)
    tree = workspace.read_root(settings, main) / name
    text = session.read_handoff(main, settings, handoff)
    record = session.read_task_record(main, settings, handoff, task, tree)
    outputs, acceptance = tuple(record["outputs"]), str(record.get("acceptance") or "")
    held = safety_outputs(outputs)
    if held:
        raise ValueError(f"{', '.join(held)} needs two PASSes; a strong builder writes it")
    cheap.read_red_argv(acceptance)
    head = run_git(["rev-parse", "HEAD"], tree).stdout.strip()
    closed = closed_paths(acceptance)
    absent = [
        p for p in closed
        if run_git(["cat-file", "-e", f"{head}:{p}"], tree, check=False).returncode != 0
    ]  # fmt: skip
    if absent or not closed:
        raise ValueError(
            f"`{acceptance}` must name committed tests under tests/; "
            f"{'not committed: ' + ', '.join(absent) if absent else 'it names none'}"
        )
    changes = read_uncommitted(tree)
    if changes:
        raise ValueError(f"not committed in {tree}, so the worker would not see it: {changes}")
    prompt = build_prompt(handoff, record, closed, text)
    return Lane(crew.unit(handoff, task), tree, head, outputs, acceptance, closed, prompt)


def lane_runs(found: list[dict], job: str) -> list[tuple[dict, dict | None]]:
    mine = [e for e in found if e.get("job") == job]
    ends = {e["ref"]: e for e in mine if e["kind"] == "outcome"}
    return [(e, ends.get(e["id"])) for e in mine if e["kind"] == "intent"]


def used_no_token(end: dict) -> bool:
    got = MEASURED.match(end["summary"])
    return got is not None and got["tokens"] == "0"


def spent(runs: list[tuple[dict, dict | None]]) -> list[dict]:
    return [
        start for start, end in runs
        if end is None or (end["class"] == "blocking" and not used_no_token(end))
    ]  # fmt: skip


def count_tokens(stdout: str) -> str:
    try:
        usage = json.loads(stdout.strip().splitlines()[-1])["usage"]
        return str(sum(v for k, v in usage.items() if k.endswith("_tokens")))
    except (ValueError, IndexError, KeyError, TypeError, AttributeError):
        return "-"


def unanswered(stdout: str) -> str:
    try:
        result = json.loads(stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return ""
    if not isinstance(result, dict):
        return ""
    tokens, failed = count_tokens(stdout), result.get("is_error") is True
    if tokens == "0" or (failed and tokens == "-"):
        return f"no token was used, api_error_status={result.get('api_error_status')}"
    return ""


def run_home(lane: Lane, patch: Path, run_acceptance: Callable[[], int]) -> str:
    if not patch.stat().st_size:
        return "the worker changed nothing"
    moved = read_uncommitted(lane.tree)
    if moved or run_git(["rev-parse", "HEAD"], lane.tree).stdout.strip() != lane.head:
        return f"the workspace moved during the run: {moved or 'another commit'}"
    refused = refused_paths(read_touched(lane.tree, patch), lane.outputs, lane.closed)
    if refused:
        return f"patch refused, not allowed: {', '.join(refused)}"
    run_git(["apply", "--index", "--check", str(patch)], lane.tree)
    run_git(["apply", "--index", str(patch)], lane.tree)
    reason = "the acceptance run in the workspace did not finish"
    try:
        status = run_acceptance()
        changed = read_unstaged(lane.tree)
        reason = f"red in the workspace, exit {status}" if status else ""
        if changed:
            reason = f"the acceptance run changed files: {', '.join(changed)}"
    finally:
        if reason:
            back = run_git(["apply", "--index", "-R", str(patch)], lane.tree, check=False)
            if back.returncode != 0:
                reason += f"; the patch could not be taken back out of {lane.tree}"
    return reason


def run_worker(
    lane: Lane, launch: session.Launch, export: Path, env: dict, out: Path, run_claude: Callable
) -> tuple[str, str]:
    try:
        done = run_claude(
            launch.argv, cwd=export, env={**os.environ, **env}, capture_output=True, text=True,
            timeout=SESSION_TIMEOUT,
        )  # fmt: skip
    except subprocess.TimeoutExpired:
        return "", ""
    except OSError as error:
        return "", f"{type(error).__name__}: {error}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session.json").write_text(done.stdout or "", encoding="utf-8")
    said = done.stdout or ""
    absent = unanswered(said)
    return said, f"{absent}, exit {done.returncode}" if absent else ""


def read_nous_job(
    key: str, lane: Lane, main: Path, settings: dict, run: str, export: Path, dirs: ledger.Dirs
) -> nous_worker.Job:
    return nous_worker.Job(
        model=review.nous_model(key), unit=lane.unit, prompt=lane.prompt,
        shown=tuple(dict.fromkeys((*lane.outputs, *lane.closed))), export=export, tree=lane.tree,
        out=paths.scratch_dir(settings, main) / "cheap" / run, run=run, dirs=dirs,
        places=nous_worker.read_places(main, lane.tree, settings, dirs),
        excluded=(*cheap.EXCLUDED, *diff_lane.tier1_prefixes(settings, main)),
        refused=lambda path: bool(refused_paths({path: ""}, lane.outputs, lane.closed)),
    )  # fmt: skip


def run_task(
    key: str,
    handoff: str,
    task: str,
    base: Path,
    settings: dict,
    run_claude: Callable = subprocess.run,
) -> int:
    run = events.new_ulid()
    remote = review.route_for(key) == review.NOUS_ROUTE
    try:
        main = ledger.read_main_checkout(base)
        dirs = ledger.read_base_dirs(settings, main)
        folder = paths.scratch_dir(settings, main) / "cheap"
        lane = read_lane(handoff, task, main, settings)
        job = f"lane:{lane.unit}"
        tries = spent(lane_runs(ledger.read(dirs, stream="ledger"), job))
        if len(tries) >= MAX_TRIES:
            kept = [str(folder / t["run_id"] / "fix.patch") for t in tries]
            raise ValueError(
                f"{lane.unit} has had {len(tries)} tries; a strong builder takes it, with the "
                f"last patch and the output beside it: {kept[-1]}"
            )
        if remote:
            places = nous_worker.read_places(main, lane.tree, settings, dirs)
            nous_worker.check_model(review.nous_model(key), places)
        denied = cheap.read_denied_roots(settings, main)
        mains = [main.resolve(), paths.root().resolve()]
        opened = cheap.read_run_places() if remote else ()
        if remote:
            coming = cheap.read_work_dir(settings, main) / f"cheap-{run}"
            cheap.check_places([lane.tree.resolve(), coming.resolve(), *opened], denied)

        def run_acceptance() -> tuple[int, str]:
            return cheap.run_red(lane.tree, mains, settings, lane.acceptance, denied, opened)

        status, output = run_acceptance()
        if status == 0:
            raise ValueError(f"`{lane.acceptance}` is already green; nothing starts")
        if status < 0 or output.startswith(NOT_RUN):
            raise ValueError(f"`{lane.acceptance}` did not run: {output[:200]}")
        export, exported = cheap.write_export(main, settings, run, lane.head)
        model, fenced = key, denied

        def run_export() -> tuple[int, str]:
            return cheap.run_red(export, mains, settings, lane.acceptance, fenced, opened)

        if remote:
            fenced = [*denied, *nous_worker.read_others(export, lane.tree)]
            status, output = run_export()
            if status == 0 or output.startswith(NOT_RUN):
                raise ValueError(f"`{lane.acceptance}` is not red in the export: {output[:200]}")
            work = read_nous_job(key, lane, main, settings, run, export, dirs)
            text = nous_worker.read_text(work, output)
        else:
            launch, record = cheap.read_cheap_launch(
                key, lane.acceptance, base, settings, run, export, lane.prompt
            )
            record |= {"unit": lane.unit, "head": lane.head, "export_tree": exported}
            env = session.write_start(record, launch, base, settings, run, dirs)
            model = record["model"]
    except FAILURES as error:
        print(f"kgme session: {error}", file=sys.stderr)
        return 2
    out, count = folder / run, len(tries) + 1
    intent = ledger.append(events.make_event(
        source="kgme", actor=ACTOR, kind="intent", job=job, key=f"{job}:{run}", run_id=run,
        summary=events.clip(events.redact(f"lane {lane.unit} try={count} model={model}")),
    ), dirs)  # fmt: skip
    began = time.monotonic()
    if remote:
        built = nous_worker.run_rounds(work, text, output, run_export)
        tokens, absent, note = built.tokens(), built.absent, built.note
    else:
        said, absent = run_worker(lane, launch, export, env, out, run_claude)
        tokens, note = count_tokens(said), ""
    reason = absent
    if not absent:
        try:
            fix = cheap.write_fix(export, main, settings, run, lane.acceptance, fenced, opened)

            def run_kept() -> int:
                code, text = run_acceptance()
                (out / "workspace.txt").write_text(f"exit {code}\n\n{text}", encoding="utf-8")
                return code

            if fix["red_status"] != 0:
                reason = f"red in the export, exit {fix['red_status']}{'; ' if note else ''}{note}"
            else:
                reason = run_home(lane, main / fix["patch"], run_kept)
        except FAILURES as error:
            reason = f"{type(error).__name__}: {error} {getattr(error, 'stderr', '') or ''}"
    word = "not started" if absent else "red" if reason else "green"
    summary = (
        f"lane {lane.unit} try={count} model={model} seconds={time.monotonic() - began:.0f} "
        f"tokens={tokens} {word}{': ' if reason else ''}{reason}"
    )
    ledger.append(events.make_event(
        source="kgme", actor=ACTOR, kind="outcome", job=job, key=f"{job}:{run}", run_id=run,
        ref=intent, status="error" if reason else "ok",
        class_=None if not reason else "transient" if absent else "blocking",
        summary=events.clip(events.redact(summary)),
    ), dirs)  # fmt: skip
    if reason:
        print(f"kgme session: {summary}; see {out}", file=sys.stderr)
        return 2 if absent else 1
    print(f"kgme session: {summary}; the patch is staged in {lane.tree}")
    return 0


def verdict_between(history: list[dict], start: str, end: str) -> str:
    said = "-"
    for event in history:
        if not start < event["id"] < end:
            continue
        for word in ("PASS", "BLOCK"):
            if land.is_verdict(event, word):
                audit = review.AUDIT_TOKEN.search(event["summary"] or "")
                said = f"{word} {audit['audit'] if audit else ''}".strip()
    return said


def table_rows(found: list[dict]) -> list[tuple[str, ...]]:
    ordered = sorted(found, key=lambda e: e["id"])
    reviews = land.review_jobs(ordered)
    rows = []
    for job in dict.fromkeys(e["job"] for e in ordered if (e.get("job") or "").startswith("lane:")):
        unit = job.removeprefix("lane:")
        runs = lane_runs(ordered, job)
        after = [start["id"] for start, _ in runs[1:]] + ["~"]
        for (start, end), until in zip(runs, after, strict=True):
            got = MEASURED.match(end["summary"]) if end else None
            if got is None:
                rows.append((unit, "-", "-", "-", "-", "unreadable" if end else "cut off", "-"))
                continue
            verdict = verdict_between(reviews.get(unit, []), start["id"], until)
            measured = got.group("count", "model", "seconds", "tokens", "result")
            rows.append((unit, *measured, verdict))
    return rows


def run_table(base: Path, settings: dict) -> int:
    found = ledger.read(ledger.read_default_dirs(settings, base), stream="ledger")
    for row in (COLUMNS, *table_rows(found)):
        print("\t".join(row))
    return 0
