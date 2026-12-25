import contextlib
import hashlib
import io
import os
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

from kgme import (
    commit,
    conductor,
    events,
    frontmatter,
    land,
    ledger,
    paths,
    review_io,
    sync_git,
    yes,
)
from kgme.sync_git import run_git
from kgme.ulid import new_ulid

JOB = "commit"
ACTOR = "kgme.commit"
OPERATIONS = (
    ("MERGE_HEAD", "merge"),
    ("rebase-merge", "rebase"),
    ("rebase-apply", "rebase"),
    ("CHERRY_PICK_HEAD", "cherry-pick"),
    ("REVERT_HEAD", "revert"),
)
PUSH_WAIT = sync_git.GIT_TIMEOUT
LINT_LINES = 20
FAILURES = (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError, ValueError)


def read_toplevel(base: Path) -> Path | None:
    try:
        done = run_git(["rev-parse", "--show-toplevel"], base, check=False)
    except OSError:
        return None
    top = done.stdout.strip()
    return Path(top).resolve() if done.returncode == 0 and top else None


def read_rel(repo: Path, raw: str) -> str:
    target = (repo / raw).resolve()
    try:
        return target.relative_to(repo).as_posix()
    except ValueError:
        return str(target)


def frontmatter_of(text: str) -> dict:
    try:
        return frontmatter.parse_frontmatter(text)[0]
    except ValueError:
        return {}


def read_disk_spelling(repo: Path, rel: str) -> str:
    current, spelled = repo, []
    for part in rel.split("/"):
        here = os.listdir(current) if current.is_dir() else []
        folded = (n for n in here if commit.fold(n) == commit.fold(part))
        match = part if part in here else next(folded, part)
        spelled.append(match)
        current = current / match
    return "/".join(spelled)


def read_names(repo: Path, rel: str, exists: bool) -> set[str]:
    listed = run_git(["ls-files", "-z", "--cached"], repo, check=False).stdout
    tree = run_git(["ls-tree", "-r", "-z", "--name-only", "HEAD"], repo, check=False).stdout
    names = {n for n in f"{listed}\0{tree}".split("\0") if n}
    return names | {read_disk_spelling(repo, rel)} if exists else names


def read_entry(repo: Path, rel: str) -> commit.Entry:
    if not commit.allowed(rel):
        return commit.Entry(rel, False, False, False, False, {}, {}, None)
    target = repo / rel
    exists = target.exists() or target.is_symlink()
    respelled = commit.respelled(rel, read_names(repo, rel, exists))
    if respelled:
        return commit.Entry(rel, False, exists, False, False, {}, {}, None, respelled)
    in_head = run_git(["cat-file", "-e", f"HEAD:{rel}"], repo, check=False).returncode == 0
    is_dir = target.is_dir()
    data = target.read_bytes() if exists and not is_dir else None
    head_text = read_committed_text(repo, rel) if in_head else ""
    committed = frontmatter_of(head_text) if in_head else {}
    text = data.decode("utf-8", "replace") if data is not None else ""
    working = frontmatter_of(text) if data is not None else {}
    changed = not is_dir and (not in_head or data is None or read_differs(repo, rel))
    digest = hashlib.sha256(data).hexdigest() if data is not None else None
    return commit.Entry(
        rel, in_head, exists, is_dir, changed, committed, working, digest,
        breaks=commit.line_breaks(text), committed_breaks=commit.line_breaks(head_text),
        status_only=in_head and text == commit.accepted_text(head_text),
    )  # fmt: skip


def read_committed_text(repo: Path, rel: str) -> str:
    args = ["git", "--literal-pathspecs", "cat-file", "blob", f"HEAD:{rel}"]
    done = subprocess.run(args, cwd=repo, capture_output=True, check=True,
                          timeout=sync_git.GIT_TIMEOUT)  # fmt: skip
    return done.stdout.decode("utf-8", "replace")


def read_differs(repo: Path, rel: str) -> bool:
    working = run_git(["hash-object", "--", rel], repo).stdout.strip()
    return working != run_git(["rev-parse", f"HEAD:{rel}"], repo).stdout.strip()


def read_diff(repo: Path, entries: tuple[commit.Entry, ...]) -> str:
    named = [e for e in entries if commit.allowed(e.path) and not e.is_dir]
    tracked = [e.path for e in named if e.in_head]
    diff = ""
    if tracked:
        args = ["--literal-pathspecs", "diff", "HEAD", "--no-color", "--unified=0", "--text",
                "--no-ext-diff", "--no-textconv", "--"]  # fmt: skip
        diff = run_git([*args, *tracked], repo).stdout
    for e in named:
        if not e.in_head and e.exists:
            text = (repo / e.path).read_bytes().decode("utf-8", "replace")
            diff += commit.untracked_diff(e.path, text)
    return diff


def read_lint(repo: Path) -> tuple[int, list[str]]:
    from kgme import cli

    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = cli.main(["lint", "--all", "--base", str(repo)])
        except (OSError, ValueError, KeyError) as error:
            print(f"kgme lint: {error}")
            code = 2
    return code, out.getvalue().splitlines()


def read_operation(repo: Path) -> str:
    for name, label in OPERATIONS:
        if (repo / run_git(["rev-parse", "--git-path", name], repo).stdout.strip()).exists():
            return label
    return ""


def read_done_text(repo: Path, settings: dict, handoff: str) -> str:
    folder = paths.handoff_dir(settings, repo)
    found = review_io.read_handoff_path(folder, handoff)
    if found is None or found.parent != folder / "done":
        return ""
    rel = found.relative_to(repo).as_posix()
    if run_git(["cat-file", "-e", f"HEAD:{rel}"], repo, check=False).returncode != 0:
        return ""
    return read_committed_text(repo, rel)


def read_answered(repo: Path, rel: str, event: dict | None) -> bool:
    said = yes.said_at(event) if event else None
    log = ["--literal-pathspecs", "log", "-1", "--first-parent", "--format=%ct", "--", rel]
    touched = yes.instant_of(run_git(log, repo).stdout.strip())
    return said is not None and touched is not None and said > touched


def read_acceptable(repo: Path, settings: dict, entry: commit.Entry) -> commit.Entry:
    adr = commit.accepting(entry) if entry.path.startswith(commit.ADR_DIR) else ""
    if not adr:
        return entry
    recorded = ledger.read(ledger.read_base_dirs(settings, repo), stream="ledger")
    clear = read_answered(repo, entry.path, yes.on_record(recorded, "accept", adr)) or any(
        commit.applies(read_done_text(repo, settings, handoff), adr)
        for handoff in {landing.handoff for landing in land.standing(recorded)}
    )
    return replace(entry, acceptable=clear)


def read_facts(
    repo: Path, settings: dict, rels: list[str], message: str | None
) -> tuple[commit.Facts, list[str]]:
    entries = tuple(read_acceptable(repo, settings, read_entry(repo, rel)) for rel in rels)
    code, lines = read_lint(repo)
    facts = commit.Facts(
        entries=entries,
        lint_code=code,
        lint_summary=lines[-1] if lines else "no output",
        diff=read_diff(repo, entries),
        branch=sync_git.read_branch(repo),
        operation=read_operation(repo),
        counts=sync_git.read_counts(repo),
        message=message,
    )
    return facts, lines


def write_commit(repo: Path, rels: list[str], message: str) -> None:
    run_git(["--literal-pathspecs", "add", "--", *rels], repo)
    args = ["--literal-pathspecs", "commit", "--quiet", "--message", message, "--", *rels]
    run_git(args, repo)


def reason_of(error: Exception) -> str:
    return str(getattr(error, "stderr", "") or error).strip()


def read_landed(repo: Path, push_wait: float) -> dict:
    landed = {"commit": None, "pushed": None}
    try:
        landed["commit"] = sync_git.read_head(repo)
    except FAILURES as error:
        landed["commit_error"] = reason_of(error)
    try:
        landed["pushed"] = read_pushed(repo, push_wait)
    except FAILURES as error:
        landed["push_error"] = reason_of(error)
    return landed


def read_pushed(repo: Path, wait: float) -> bool:
    deadline = time.monotonic() + wait
    while True:
        counts = sync_git.read_counts(repo)
        if counts is not None and counts[1] == 0:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(sync_git.POLL_SECONDS)


def make(kind: str, run_id: str, summary: str, **more) -> dict:
    return events.make_event(
        source="kgme",
        actor=ACTOR,
        kind=kind,
        job=JOB,
        key=f"{JOB}:{run_id}",
        run_id=run_id,
        summary=conductor.tag(events.clip(summary)),
        **more,
    )


def write_outcome(
    repo: Path, settings: dict, dirs: ledger.Dirs, run_id: str, intent_id: str, outcome: dict
) -> bool:
    fields = {"status": outcome["status"], "class_": outcome["class"], "ref": intent_id,
              "parent": intent_id}  # fmt: skip
    try:
        record = ledger.read_record_root(repo)
        ref, digest = review_io.write_payload(
            paths.payloads_dir(settings, record), f"commit-{run_id}.json", outcome["text"], record
        )
        event = make("outcome", run_id, outcome["summary"], payload_ref=ref,
                     payload_sha256=digest, **fields)  # fmt: skip
        ledger.append(event, dirs)
        return True
    except (OSError, ValueError):
        pass
    try:
        ledger.append(make("outcome", run_id, outcome["short"], **fields), dirs)
        return True
    except (OSError, ValueError):
        return False


def run_commit(
    base: Path, settings: dict, raw: list[str], message: str | None, push_wait: float = PUSH_WAIT
) -> int:
    repo = read_toplevel(base)
    if repo is None or repo != base.resolve():
        print(f"kgme commit: {base} is not the top of a git checkout", file=sys.stderr)
        return 2
    rels = list(dict.fromkeys(read_rel(repo, p) for p in raw))
    mode = "check" if message is None else "commit"
    dirs = ledger.read_base_dirs(settings, repo)
    run_id = new_ulid()
    intent = make("intent", run_id, f"kgme commit {mode}: {len(rels)} path(s)")
    intent_id = ledger.append(intent, dirs)
    landed = None
    try:
        facts, lines = read_facts(repo, settings, rels, message)
        failed = commit.check(facts)
        if not failed and message is not None:
            write_commit(repo, rels, message)
            landed = read_landed(repo, push_wait)
    except FAILURES as error:
        reason = reason_of(error)
        text = commit.error_payload(rels, reason, conductor.record())
        outcome = {"summary": f"kgme commit {mode}: could not run: {reason}", "status": "error",
                   "class": events.classify_failure(reason), "text": text,
                   "short": commit.short_summary(mode, None)}  # fmt: skip
        if not write_outcome(repo, settings, dirs, run_id, intent_id, outcome):
            print("kgme commit: the outcome could not be written", file=sys.stderr)
        print(f"kgme commit: could not run: {reason}", file=sys.stderr)
        return 2
    sha = landed["commit"] if landed else None
    shown = commit.landing(landed)
    outcome = {
        "summary": f"kgme commit {mode}: {commit.verdict(failed)}{shown}"
        + (f"; {failed[0]}" if failed else ""),
        "status": "refused" if failed else "ok",
        "class": "blocking" if failed else None,
        "text": commit.payload(
            facts.entries, failed, sha, landed["pushed"] if landed else None, lines[-LINT_LINES:],
            {**conductor.record(), **commit.landing_errors(landed)},
        ),
        "short": commit.short_summary(mode, sha),
    }  # fmt: skip
    written = write_outcome(repo, settings, dirs, run_id, intent_id, outcome)
    print(commit.render(failed))
    if landed:
        print(commit.committed_line(landed))
    if not written:
        print(f"kgme commit: the outcome could not be written; landed {sha}", file=sys.stderr)
        return 2
    return 1 if failed else 0
