import os
import re
import shlex
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from kgme import crew, events, land, ledger, merge, merge_rules, paths, workspace, yes
from kgme.review_io import gate_env, read_handoff_path
from kgme.sync_git import run_git, write_lock

LOCK_WAIT = merge_rules.LOCK_POLL_WAIT
INDEX_WAIT, INDEX_POLL = 30.0, 0.25
JOB = "land"
ACTOR = land.ACTOR
SETTINGS_FILE = "kgme.toml"
SHEETS = "land"
CHECK = "make check"
REFUSED, PROTECTED, FAILED = 2, 3, 1
GIT_ERRORS = (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError)
CREATED = re.compile(r"^created:\s*['\"]?(?P<ts>[^'\"\s]+)", re.MULTILINE)


def make(kind: str, run_id: str, handoff: str, summary: str, **more: str | None) -> dict:
    return events.make_event(
        source="kgme",
        actor=ACTOR,
        kind=kind,
        job=f"{JOB}:{handoff}",
        key=f"{JOB}:{handoff}",
        run_id=run_id,
        summary=events.clip(events.redact(summary)),
        **more,
    )


def read_events(settings: dict, main: Path) -> list[dict]:
    return ledger.read(ledger.read_base_dirs(settings, main), stream="ledger")


def read_branch_records(settings: dict, main: Path, branch: str) -> list[dict]:
    found = []
    for path, named in workspace.read_worktrees(main):
        if named.removeprefix("refs/heads/") != branch:
            continue
        record = workspace.read_record(settings, main, path.name)
        if record:
            found.append(record | {"name": path.name})
    return found


def read_dirty(main: Path, branch: str) -> list[str]:
    found = []
    for path, named in workspace.read_worktrees(main):
        if named.removeprefix("refs/heads/") != branch:
            continue
        listed = run_git(["status", "--porcelain=v1", "--untracked-files=no"], path).stdout
        if listed.strip():
            found.append(path.name)
    return found


def read_unit_record(settings: dict, main: Path, unit: str) -> dict | None:
    handoff, task = crew.split_unit(unit)
    try:
        name = crew.workspace_name(handoff, task or "")
    except ValueError:
        return None
    record = workspace.read_record(settings, main, name)
    return record | {"name": name} if record else None


def read_builders(
    settings: dict, main: Path, recorded: list[dict], branch: str
) -> dict[str, tuple[str, ...]]:
    on_branch = {str(r.get("model") or "") for r in read_branch_records(settings, main, branch)}
    fallback = next(iter(on_branch)) if len(on_branch) == 1 else ""
    units = set(land.review_jobs(recorded)) | set(land.started_models(recorded))
    found = {}
    for unit in sorted(units):
        record = read_unit_record(settings, main, unit)
        found[unit] = str((record or {}).get("model") or "") or fallback
    return land.builders(recorded, found)


def read_foreign_rules(main: Path) -> str:
    here = paths.root().resolve()
    if here == main.resolve():
        return ""
    return f"this copy of kgme runs from {here}; the rules on {land.TRUNK} judge, so run it there"


def read_text_at(main: Path, commit: str, rel: str) -> str:
    done = run_git(["show", f"{commit}:{rel}"], main, check=False)
    return done.stdout if done.returncode == 0 else ""


def read_held(main: Path, fork: str, head: str, changed: list[str]) -> list[str]:
    named = [p for p in changed if land.fold(p) == SETTINGS_FILE]
    if named and named != [SETTINGS_FILE]:
        return [f"{', '.join(named)}, a second spelling of {SETTINGS_FILE}"]
    if not named:
        return []
    texts = (read_text_at(main, commit, SETTINGS_FILE) for commit in (fork, head))
    return land.held_keys(*texts)


def read_commits(main: Path, head: str, trunk: str = land.TRUNK) -> list[str]:
    fork = run_git(["merge-base", trunk, head], main).stdout.strip()
    listed = run_git(["rev-list", "--first-parent", "--reverse", f"{fork}..{head}"], main).stdout
    return [fork, *listed.split()]


def read_hashes(main: Path, commits: list[str]) -> Callable[[int, int], tuple[str, ...]]:
    cache: dict[tuple[int, int], tuple[str, ...]] = {}

    def hashes_of(start: int, end: int) -> tuple[str, ...]:
        if (start, end) not in cache:
            found: tuple[str, ...] = ()
            for renames in ("--find-renames", "--no-renames"):
                listed = ["diff", "--full-index", renames, commits[start], commits[end]]
                found += land.patch_shas(run_git(listed, main).stdout)
            cache[start, end] = tuple(dict.fromkeys(found))
        return cache[start, end]

    return hashes_of


def read_changed(main: Path, fork: str, head: str) -> list[str]:
    listed = run_git(["diff", "--name-only", "--no-renames", "-z", fork, head], main).stdout
    return [p for p in listed.split("\0") if p]


def read_local(main: Path) -> list[str]:
    listed = run_git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], main).stdout
    tokens = [t for t in listed.split("\0") if t]
    found, index = [], 0
    while index < len(tokens):
        entry = tokens[index]
        found.append(entry[3:])
        if entry[:1] in ("R", "C") and index + 1 < len(tokens):
            found.append(tokens[index + 1])
            index += 1
        index += 1
    return found


def read_landed(main: Path, head: str) -> bool:
    done = run_git(["merge-base", "--is-ancestor", head, land.TRUNK], main, check=False)
    return done.returncode == 0


def read_refusal(
    main: Path, settings: dict, handoff: str, branch: str, head: str
) -> tuple[int, str, list[land.Pass]]:
    commits = read_commits(main, head)
    recorded = read_events(settings, main)
    found = land.passes(recorded, read_builders(settings, main, recorded, branch))
    every, blocks, met = read_hashes(main, commits), land.standing_blocks(recorded), []
    whole = land.block_on(every(0, len(commits) - 1), blocks)
    if whole:
        return REFUSED, whole, []

    def hashes(start: int, end: int) -> tuple[str, ...]:
        said = land.block_on(every(start, end), blocks)
        if said:
            met.append(said)
        return () if said else every(start, end)

    covered, reached, near = land.cover(len(commits) - 1, hashes, found)
    if covered is None:
        why = land.uncovered(near, commits[reached], head)
        return REFUSED, "; ".join([why, *dict.fromkeys(met)]), []
    if not land.owned(covered, handoff):
        return REFUSED, f"no PASS of {handoff} covers any part of {branch}", []
    changed = read_changed(main, commits[0], head)
    guarded = land.protected(changed)
    if guarded:
        covers = land.full_covers(len(commits) - 1, hashes, found)
        pair = land.two_covers(covers)
        if not pair:
            touched = f"the diff touches {', '.join(guarded)}"
            return PROTECTED, f"{land.missing_cover(covers)}; {touched}", covered
        covered = [*covered, *(p for mine in pair.values() for p in mine if p not in covered)]
        held = read_held(main, commits[0], head, changed)
        since = max(land.answered_id(recorded, "land", handoff), *(p.at for p in covered))
        if held and yes.on_record(recorded, "land", handoff, after=since) is None:
            needs = f"kgme yes land {handoff} --words <his words since the last PASS>"
            return REFUSED, f"his yes is needed ({needs}) for {', '.join(held)}", covered
    clashing = land.clashes(read_local(main), changed)
    if clashing:
        return REFUSED, f"changed both locally and on {branch}: {', '.join(clashing)}", covered
    dirty = read_dirty(main, branch)
    if dirty:
        return REFUSED, f"workspace {', '.join(dirty)} holds uncommitted changes", covered
    waiting = merge_rules.is_quiet(merge.read_checkout(main), merge.read_sha(main, "HEAD"))
    if waiting:
        return REFUSED, waiting, covered
    return 0, "", covered


def run_check(main: Path, check: str) -> tuple[int, str]:
    try:
        done = subprocess.run(
            shlex.split(check), cwd=main, capture_output=True, text=True,
            env=gate_env(dict(os.environ)), timeout=merge_rules.CHECK_TIMEOUT,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    return done.returncode, done.stdout[-1500:] + done.stderr[-1500:]


def read_reason(error: Exception) -> str:
    return str(getattr(error, "stderr", "") or error).strip()[:200]


def write_abort(main: Path) -> str:
    try:
        done = run_git(["merge", "--abort"], main, check=False)
    except GIT_ERRORS as error:
        return f"`git merge --abort` failed, MERGE_HEAD may remain: {read_reason(error)}"
    if done.returncode == 0:
        return "the merge was aborted"
    return f"`git merge --abort` failed, MERGE_HEAD may remain: {done.stderr.strip()[:200]}"


def write_merge(main: Path, handoff: str, branch: str, head: str, check: str) -> str:
    message = f"land: merge {branch} at {head[:12]} ({handoff})"
    try:
        started = run_git(["merge", "--no-ff", "--no-commit", "--quiet", head], main, check=False)
    except GIT_ERRORS as error:
        return f"the merge did not finish: {read_reason(error)}; {write_abort(main)}"
    if started.returncode != 0:
        applied = (started.stderr or started.stdout).strip()[:200]
        return f"the merge did not apply: {applied}; {write_abort(main)}"
    code, output = run_check(main, check)
    if code != 0:
        print(output, file=sys.stderr)
        return f"`{check}` was red (exit {code}); {write_abort(main)}"
    try:
        run_git(["commit", "--quiet", "--no-edit", "--message", message], main)
    except GIT_ERRORS as error:
        return f"the merge commit failed: {read_reason(error)}; {write_abort(main)}"
    return ""


def read_audit_path(main: Path, settings: dict, audit: str) -> str:
    folder = paths.audit_dir(settings, main)
    named = sorted(folder.glob(f"{audit}-*.md")) if folder.is_dir() else []
    return named[0].relative_to(main).as_posix() if named else ""


def read_completed(main: Path, report: str) -> str:
    try:
        text = (main / report).read_text(encoding="utf-8") if report else ""
    except OSError:
        text = ""
    found = CREATED.search(text.split("\n---", 1)[0])
    return found["ts"] if found else events.now_iso()


def run_index_git(args: list[str], main: Path, waits: list[float]) -> subprocess.CompletedProcess:
    started = time.monotonic()
    while True:
        try:
            done = run_git(args, main, extra_env={"LC_ALL": "C"})
        except subprocess.CalledProcessError as error:
            waited = time.monotonic() - started
            if not land.index_held(str(error.stderr or "")) or waited >= INDEX_WAIT:
                raise
            time.sleep(INDEX_POLL)
            continue
        if time.monotonic() - started >= INDEX_POLL:
            waits.append(time.monotonic() - started)
        return done


def read_merge_of(main: Path, head: str) -> str:
    listed = ["rev-list", "--first-parent", "--merges", "--parents", f"{head}..{land.TRUNK}"]
    for line in run_git(listed, main).stdout.splitlines():
        shas = line.split()
        if head in shas[2:]:
            return shas[0]
    return ""


def read_added_reports(main: Path, settings: dict, head: str) -> list[tuple[str, str]]:
    merged = read_merge_of(main, head)
    if not merged:
        return []
    folder = paths.audit_dir(settings, main).relative_to(main).as_posix()
    listed = ["--literal-pathspecs", "diff", "--name-only", "--no-renames", "--diff-filter=A"]
    added = run_git([*listed, "-z", f"{merged}^1", merged, "--", folder], main).stdout
    names = [p for p in added.split("\0") if p.endswith(".md")]
    return [(rel, run_git(["show", f"{merged}:{rel}"], main).stdout) for rel in names]


def read_report(
    main: Path, settings: dict, handoff: str, covered: list[land.Pass], head: str
) -> tuple[str, str]:
    own = land.own_report(handoff, read_added_reports(main, settings, head))
    mine = land.owned(covered, handoff)
    passed = read_audit_path(main, settings, mine[-1].audit) if mine and mine[-1].audit else ""
    return own or passed, passed


class RedClose(Exception):
    pass


def check_close(settings: dict, rel: str, text: str) -> None:
    try:
        red = land.close_findings(rel, text, settings)
    except ValueError as error:
        raise RedClose(str(error)) from error
    if red:
        raise RedClose("; ".join(red))


def write_handoff(
    main: Path,
    settings: dict,
    handoff: str,
    reports: tuple[str, str],
    local: set[str],
    waits: list[float],
) -> list[str]:
    folder = paths.handoff_dir(settings, main)
    found = read_handoff_path(folder, handoff)
    if found is None:
        return []
    moved = folder / "done" / found.name
    old = (folder / found.name).relative_to(main).as_posix()
    new = moved.relative_to(main).as_posix()
    report, passed = reports
    completed = read_completed(main, passed or report)
    if found.parent == folder:
        text = found.read_text(encoding="utf-8")
        closed = land.closed_text(text, completed, report) if report else None
        if closed is None:
            return []
        check_close(settings, new, closed)
        moved.parent.mkdir(parents=True, exist_ok=True)
        run_index_git(["--literal-pathspecs", "mv", "--", old, new], main, waits)
    elif found == moved and new in local:
        text = found.read_text(encoding="utf-8")
        closed = land.closed_text(text, completed, report) if report else None
        check_close(settings, new, text if closed is None else closed)
    else:
        return []
    if closed is not None:
        moved.write_text(closed, encoding="utf-8")
    run_index_git(["--literal-pathspecs", "add", "--", new], main, waits)
    return [old, new]


def write_close(
    main: Path, settings: dict, handoff: str, covered: list[land.Pass], head: str
) -> str:
    units = {p.unit for p in covered}
    named = land.audits_of(read_events(settings, main), units)
    local = set(read_local(main))
    audits = [a for a in (read_audit_path(main, settings, i) for i in named) if a in local]
    reports = read_report(main, settings, handoff, covered, head)
    waits: list[float] = []
    moved = write_handoff(main, settings, handoff, reports, local, waits)
    if audits:
        run_index_git(["--literal-pathspecs", "add", "--", *audits], main, waits)
    staged = [*audits, *moved]
    closed = bool(moved)
    folder = paths.handoff_dir(settings, main)
    found = read_handoff_path(folder, handoff)
    still = found is not None and found.parent == folder
    kept = f", {handoff} stays open: no PASS of its own names a report" if still else ""
    if not staged:
        return f"nothing to file{kept}"
    message = f"land: close {handoff} with its review audits ({handoff})"
    commit = ["--literal-pathspecs", "commit", "--quiet", "--message", message, "--", *staged]
    run_index_git(commit, main, waits)
    waited = f", after {sum(waits):.1f}s waiting for the index lock" if waits else ""
    return f"filed {len(audits)} audit(s)" + (", the handoff in done/" if closed else kept) + waited


def read_limits(main: Path, before: str, after: str, changed: list[str]) -> list[str]:
    return [
        line
        for rel in land.protected(changed)
        for line in land.limit_lines(
            rel, read_text_at(main, before, rel), read_text_at(main, after, rel)
        )
    ]


def write_sheet(
    main: Path, settings: dict, handoff: str, branch: str, head: str, noted: Callable[[str], None]
) -> str:
    merged = read_merge_of(main, head)
    recorded = read_events(settings, main)
    token = land.sheet_token(head)
    if not merged or any((e["summary"] or "").startswith(f"{token} ") for e in recorded):
        return ""
    before = f"{merged}^1"
    changed = read_changed(main, before, merged)
    if not land.protected(changed):
        return ""
    commits = read_commits(main, head, before)
    found = land.passes(recorded, read_builders(settings, main, recorded, branch))
    covers = land.full_covers(len(commits) - 1, read_hashes(main, commits), found)
    limits = read_limits(main, before, merged, changed)
    shown = land.two_covers(covers) or covers
    text = land.sheet_text(handoff, branch, merged, changed, limits, shown)
    sheet = paths.scratch_dir(settings, main) / SHEETS / f"{handoff.lower()}-{head[:12]}.md"
    sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.write_text(text, encoding="utf-8")
    rel = sheet.relative_to(main).as_posix()
    noted(f"{token} {rel}")
    return f"; the diff sheet for Michou is {rel}"


def run_sheet(
    main: Path, settings: dict, handoff: str, branch: str, head: str, noted: Callable[[str], None]
) -> str:
    try:
        return write_sheet(main, settings, handoff, branch, head, noted)
    except (*GIT_ERRORS, ValueError) as error:
        return f"; the diff sheet was not written: {read_reason(error)}"


def write_workspaces(
    main: Path, settings: dict, branch: str, covered: list[land.Pass]
) -> list[str]:
    names = {r["name"] for r in read_branch_records(settings, main, branch)}
    for unit in {p.unit for p in covered}:
        record = read_unit_record(settings, main, unit)
        if record and record.get("branch") == branch:
            names.add(record["name"])
    held = set(read_dirty(main, branch))
    removed = []
    for name in sorted(names):
        if name in held:
            kept = f"kgme land: workspace {name} kept: it holds uncommitted changes"
            print(kept, file=sys.stderr)
            continue
        try:
            workspace.run_remove(settings, main, name)
            removed.append(name)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as error:
            print(f"kgme land: workspace {name} not removed: {error}", file=sys.stderr)
    return removed


def run_land(base: Path, settings: dict, handoff: str, branch: str = "", check: str = CHECK) -> int:
    from kgme import sync_io

    main = ledger.read_main_checkout(base)
    branch = branch or crew.integration_branch(handoff)
    dirs = ledger.read_base_dirs(settings, main)
    run_id = events.new_ulid()
    intent = make("intent", run_id, handoff, f"kgme land {handoff} {branch}")
    intent_id = ledger.append(intent, dirs)

    def close(code: int, words: str, status: str) -> int:
        cls = None if code == 0 else "blocking"
        outcome = make("outcome", run_id, handoff, words, status=status, class_=cls, ref=intent_id)
        ledger.append(outcome, dirs)
        print(f"kgme land: {words}", file=sys.stdout if code == 0 else sys.stderr)
        return code

    foreign = read_foreign_rules(main)
    if foreign:
        return close(REFUSED, f"refused: {foreign}", "refused")
    head = merge.read_sha(main, f"refs/heads/{branch}")
    if not head:
        return close(REFUSED, f"refused: no branch {branch}", "refused")

    def noted(words: str) -> None:
        ledger.append(make("note", run_id, handoff, words), dirs)

    try:
        lock = merge_rules.read_merge_lock(main)
        held, _ = write_lock(lock, 0)
        if held is None:
            print(f"kgme land: waiting for the merge lock, up to {LOCK_WAIT}s", file=sys.stderr)
            held, _ = write_lock(lock, LOCK_WAIT)
    except GIT_ERRORS as error:
        return close(FAILED, f"could not read: {read_reason(error)}", "error")
    if held is None:
        waited = f"refused: the merge lock was held past {LOCK_WAIT}s; run kgme land again"
        return close(REFUSED, waited, "refused")
    try:
        code, words, status, covered = run_locked(
            main, settings, handoff, branch, head, check, noted
        )
    finally:
        os.close(held)
    if code or not covered:
        return close(code, words, status)
    removed = write_workspaces(main, settings, branch, covered)
    close(0, f"{words}; removed {len(removed)} workspace(s)", "ok")
    if sync_io.run_sync(main, settings) != 0:
        print("kgme land: kgme sync did not push; run it again", file=sys.stderr)
    return 0


def run_after(
    base: Path, settings: dict, handoff: str, branch: str = "", check: str = CHECK
) -> None:
    try:
        code = run_land(base, settings, handoff, branch, check)
    except Exception as error:
        reason = f"{type(error).__name__}: {read_reason(error)}"
        print(f"kgme land: {handoff} not landed: {reason}", file=sys.stderr)
        return
    if code:
        said = f"kgme land: {handoff} not landed (exit {code}); the run before it stays finished"
        print(said, file=sys.stderr)


def run_locked(
    main: Path,
    settings: dict,
    handoff: str,
    branch: str,
    head: str,
    check: str,
    noted: Callable[[str], None],
) -> tuple[int, str, str, list[land.Pass]]:
    token = land.proven_token(head)
    landed = f"{branch} at {head[:12]} on {land.TRUNK}"
    code, why = 0, ""
    try:
        already = read_landed(main, head)
        if already and land.is_undone(read_events(settings, main), handoff, head):
            return REFUSED, f"refused: {landed} was undone. {land.RELAND}", "refused", []
        if already:
            covered = read_finish(main, settings, handoff, branch, head)
            landed = f"already landed: {landed}"
        else:
            code, why, covered = read_refusal(main, settings, handoff, branch, head)
    except GIT_ERRORS as error:
        return FAILED, f"could not read: {read_reason(error)}", "error", []
    if not already:
        if code == PROTECTED:
            print(land.approve_line(head))
            return PROTECTED, f"{token} waits for a second PASS: {why}", "refused", []
        if code:
            return code, f"refused: {why}", "refused", []
        failed = write_merge(main, handoff, branch, head, check)
        if failed:
            return FAILED, f"not landed: {failed}", "error", []
        noted(land.merged_note(head, branch))
        landed = f"landed {landed}"
    sheet = run_sheet(main, settings, handoff, branch, head, noted) if covered else ""
    landed += sheet
    if not covered:
        return 0, f"{landed}; nothing of {handoff} left to file", "ok", []
    try:
        filed = write_close(main, settings, handoff, covered, head)
    except RedClose as red:
        words = f"{token} {landed}; the close is not filed, lint is red: {red}"
        return FAILED, f"{words}; fix it and run kgme land again to close", "error", []
    except GIT_ERRORS as error:
        again = "run kgme land again to finish"
        reason = read_reason(error)
        return FAILED, f"{token} {landed}; filing failed: {reason}; {again}", "error", []
    return 0, f"{landed}; {filed}", "ok", covered


def read_finish(
    main: Path, settings: dict, handoff: str, branch: str, head: str
) -> list[land.Pass]:
    found = read_events(settings, main)
    if not land.proven(found, handoff, head):
        return []
    builders = read_builders(settings, main, found, branch)
    return land.owned([p for p in land.passes(found, builders) if not p.reason], handoff)
