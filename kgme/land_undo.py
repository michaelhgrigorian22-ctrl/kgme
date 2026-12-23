import os
import sys
from pathlib import Path

from kgme import events, land, ledger, merge, merge_rules, paths, sync_io, yes
from kgme.land_io import (
    CHECK,
    FAILED,
    GIT_ERRORS,
    LOCK_WAIT,
    REFUSED,
    make,
    read_changed,
    read_events,
    read_foreign_rules,
    read_local,
    read_merge_of,
    read_reason,
    run_check,
)
from kgme.sync_git import run_git, write_lock

EMPTY = "empty"


def read_landing(main: Path, landing: land.Landing) -> tuple[str, list[str]]:
    head = merge.read_sha(main, landing.head)
    merged = read_merge_of(main, head) if head else ""
    return merged, read_changed(main, f"{merged}^1", merged) if merged else []


def read_later_safety(main: Path, landings: list[land.Landing], landing: land.Landing) -> str:
    for later in reversed(landings):
        if later.id > landing.id and land.protected(read_landing(main, later)[1]):
            return later.handoff
    return ""


def read_refusal(
    main: Path, settings: dict, handoff: str
) -> tuple[str, land.Landing | None, str, list[str]]:
    recorded = read_events(settings, main)
    landings = land.standing(recorded)
    mine = [entry for entry in landings if entry.handoff == handoff]
    if not mine:
        return f"no landing of {handoff} on record stands to be undone", None, "", []
    landing = mine[-1]
    since = land.answered_id(recorded, "undo", handoff)
    if yes.on_record(recorded, "undo", handoff, after=since) is None:
        needs = f"kgme yes undo {handoff} --words <his words>"
        return f"it needs his yes since the last landing or undo: {needs}", None, "", []
    merged, changed = read_landing(main, landing)
    if not merged:
        return f"no merge of {landing.head} on {land.TRUNK}", None, "", []
    if land.protected(changed):
        later = read_later_safety(main, landings, landing)
        if later:
            return f"{later} landed safety code after it; undo {later} first", None, "", []
    clashing = land.clashes(read_local(main), changed)
    if clashing:
        return f"changed locally since: {', '.join(clashing)}", None, "", []
    waiting = merge_rules.is_quiet(merge.read_checkout(main), merge.read_sha(main, "HEAD"))
    return waiting, landing, merged, changed


def write_back(main: Path, before: str) -> str:
    try:
        run_git(["reset", "--quiet", "--merge", before], main)
        clean = run_git(["diff", "--cached", "--quiet"], main, check=False).returncode == 0
        if clean and merge.read_sha(main, "HEAD") == before:
            return "the tree is back as it was"
        return f"the tree is NOT back at {before[:12]}"
    except GIT_ERRORS as error:
        return f"the tree is NOT back at {before[:12]}: {read_reason(error)}"


def write_reports_kept(main: Path, settings: dict, before: str, changed: list[str]) -> None:
    folder = paths.audit_dir(settings, main).relative_to(main).as_posix()
    kept = [
        rel for rel in changed
        if rel.startswith(f"{folder}/")
        and run_git(["cat-file", "-e", f"{before}:{rel}"], main, check=False).returncode == 0
    ]  # fmt: skip
    if kept:
        run_git(["--literal-pathspecs", "checkout", "--quiet", before, "--", *kept], main)


def write_revert(
    main: Path, settings: dict, message: str, merged: str, changed: list[str], check: str
) -> str:
    before = merge.read_sha(main, "HEAD")
    try:
        reverted = ["revert", "--no-commit", "--mainline", "1", merged]
        started = run_git(reverted, main, check=False)
        if started.returncode != 0:
            said = (started.stderr or started.stdout).strip()[:200]
            return f"the revert did not apply: {said}; {write_back(main, before)}"
        write_reports_kept(main, settings, before, changed)
        if run_git(["diff", "--cached", "--quiet"], main, check=False).returncode == 0:
            write_back(main, before)
            return EMPTY
        code, output = run_check(main, check)
        if code != 0:
            print(output, file=sys.stderr)
            return f"`{check}` was red (exit {code}); {write_back(main, before)}"
        run_git(["commit", "--quiet", "--message", message], main)
    except GIT_ERRORS as error:
        return f"the revert failed: {read_reason(error)}; {write_back(main, before)}"
    except BaseException:
        write_back(main, before)
        raise
    return ""


def run_locked(main: Path, settings: dict, handoff: str, check: str) -> tuple[int, str, str, str]:
    try:
        why, landing, merged, changed = read_refusal(main, settings, handoff)
    except GIT_ERRORS as error:
        return FAILED, f"could not read: {read_reason(error)}", "error", ""
    if why or landing is None:
        return REFUSED, f"refused: {why}", "refused", ""
    message = f"land: undo {merged[:12]} ({handoff})"
    failed = write_revert(main, settings, message, merged, changed, check)
    if failed and failed != EMPTY:
        return FAILED, f"not undone: {failed}", "error", ""
    note = land.undone_note(landing.head, merge.read_sha(main, "HEAD"))
    if failed:
        return 0, f"nothing of it was left on {land.TRUNK}; recorded as undone", "ok", note
    return 0, f"undid merge {merged[:12]}; its reports and closed handoff stay", "ok", note


def run_undo(base: Path, settings: dict, handoff: str, check: str = CHECK) -> int:
    main = ledger.read_main_checkout(base)
    dirs = ledger.read_base_dirs(settings, main)
    if not yes.HANDOFF_ID.fullmatch(handoff):
        print(f"kgme land undo: {handoff[:40]} is not a handoff id", file=sys.stderr)
        return REFUSED
    run_id = events.new_ulid()
    intent_id = ledger.append(make("intent", run_id, handoff, f"kgme land undo {handoff}"), dirs)

    def close(code: int, words: str, status: str) -> int:
        cls = None if code == 0 else "blocking"
        said = f"undo {handoff}: {words}"
        ledger.append(
            make("outcome", run_id, handoff, said, status=status, class_=cls, ref=intent_id), dirs
        )
        print(f"kgme land undo: {words}", file=sys.stdout if code == 0 else sys.stderr)
        return code

    foreign = read_foreign_rules(main)
    if foreign:
        return close(REFUSED, f"refused: {foreign}", "refused")
    try:
        held, _ = write_lock(merge_rules.read_merge_lock(main), LOCK_WAIT)
    except GIT_ERRORS as error:
        return close(FAILED, f"could not read: {read_reason(error)}", "error")
    if held is None:
        return close(REFUSED, f"refused: the merge lock was held past {LOCK_WAIT}s", "refused")
    try:
        code, words, status, note = run_locked(main, settings, handoff, check)
        if note:
            ledger.append(make("note", run_id, handoff, note), dirs)
    finally:
        os.close(held)
    close(code, words, status)
    if code == 0 and sync_io.run_sync(main, settings) != 0:
        print("kgme land undo: kgme sync did not push; run it again", file=sys.stderr)
    return code
