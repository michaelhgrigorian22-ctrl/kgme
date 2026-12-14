import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

from kgme import approve, capture, commit, commit_io, conductor, events, ledger, paths, sync_git
from kgme.sync_git import run_git

HANDOFF_ID = re.compile(r"HANDOFF-\d{4,8}")
UNKNOWN = "HANDOFF-unknown"
JOB = "handoff"
ACTOR = "kgme.handoff"
PROPOSED = "proposed"
REFUSED, FAILED = 2, 1
GIT_ERRORS = (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError)
OPENED = {"from": "michou", "status": "open"}
Lint = Callable[[Path], tuple[int, list[str]]]


def opened_summary(handoff: str, words: str) -> str:
    return f"opened {handoff} on his word: {words}"


def builder_marker(environ: Mapping[str, str]) -> str:
    return next((n for n in approve.AGENT_MARKERS if n != conductor.ENV and environ.get(n)), "")


def word_problem(words: str, handoff: str) -> str:
    if not HANDOFF_ID.fullmatch(handoff):
        return f"{handoff[:40]} is not a handoff id"
    try:
        capture.check_words(words)
    except capture.Unreadable as error:
        return str(error).replace("capture one line", "give one line")
    summary = opened_summary(handoff, words)
    kept = events.clip(events.redact(summary)) == summary
    if not kept or not conductor.tag(summary).startswith(summary):
        return "the words would not fit one ledger event unchanged; give them shorter"
    return ""


def first_problem(handoff: str, words: str, environ: Mapping[str, str]) -> str:
    marker = builder_marker(environ)
    if marker:
        return f"{marker} is set: a builder session never opens a handoff"
    return word_problem(words, handoff)


def opened_text(text: str) -> str | None:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    seen: set[str] = set()
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return "\n".join(lines) if seen == set(OPENED) else None
        key = line.partition(":")[0]
        if key in OPENED and line.startswith(f"{key}:"):
            if key in seen:
                return None
            seen.add(key)
            lines[index] = f"{key}: {OPENED[key]}"
    return None


def status_problem(fields: dict) -> str:
    if fields.get("status") != PROPOSED:
        return f"its status is {fields.get('status') or 'missing'}, not {PROPOSED}"
    return ""


def make(kind: str, run_id: str, handoff: str, summary: str, **more: str | None) -> dict:
    named = handoff if HANDOFF_ID.fullmatch(handoff) else UNKNOWN
    return events.make_event(
        source="kgme",
        actor=ACTOR,
        kind=kind,
        job=f"{JOB}:{named}",
        key=f"{JOB}:open:{named}",
        run_id=run_id,
        summary=conductor.tag(events.clip(events.redact(summary))),
        **more,
    )


def read_proposal(folder: Path, handoff: str) -> tuple[Path, dict, bytes] | None:
    listed = sorted((folder / PROPOSED).glob("*.md")) if (folder / PROPOSED).is_dir() else []
    for path in (p for p in listed if p.is_file()):
        raw = path.read_bytes()
        fields = commit_io.frontmatter_of(raw.decode("utf-8", errors="replace"))
        if fields.get("id") == handoff:
            return path, fields, raw
    return None


def read_in_index(repo: Path, rel: str) -> bool:
    return bool(run_git(["--literal-pathspecs", "ls-files", "-z", "--", rel], repo).stdout)


def read_in_head(repo: Path, rel: str) -> bool:
    return run_git(["cat-file", "-e", f"HEAD:{rel}"], repo, check=False).returncode == 0


def read_blob(repo: Path, spec: str) -> bytes | None:
    done = subprocess.run(
        ["git", "cat-file", "blob", spec], cwd=repo, capture_output=True, check=False,
        timeout=sync_git.GIT_TIMEOUT, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )  # fmt: skip
    return done.stdout if done.returncode == 0 else None


def read_file(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() and not path.is_symlink() else None


def killed_states(proposal: bytes) -> set[bytes]:
    try:
        opened = opened_text(proposal.decode("utf-8"))
    except UnicodeDecodeError:
        opened = None
    return {proposal} if opened is None else {proposal, opened.encode("utf-8")}


def read_staged_move(repo: Path, settings: dict, handoff: str) -> tuple[str, str, bool] | None:
    folder = paths.handoff_dir(settings, repo)
    held = f"{(folder / PROPOSED).relative_to(repo).as_posix()}/"
    listed = run_git(["ls-tree", "-z", "--name-only", "HEAD", "--", held], repo).stdout
    for old in (p for p in listed.split("\0") if p.endswith(".md")):
        new = (folder / Path(old).name).relative_to(repo).as_posix()
        if read_in_index(repo, old) or not read_in_index(repo, new) or read_in_head(repo, new):
            continue
        proposal = read_blob(repo, f"HEAD:{old}") or b""
        fields = commit_io.frontmatter_of(proposal.decode("utf-8", errors="replace"))
        if fields.get("id") != handoff:
            continue
        states = killed_states(proposal)
        here = (read_blob(repo, f":{new}"), read_file(repo / new))
        return old, new, all(state in states for state in here)
    return None


def write_restored(repo: Path, settings: dict, handoff: str) -> tuple[str, str]:
    found = read_staged_move(repo, settings, handoff)
    if found is None:
        return "", ""
    old, new, killed = found
    if not killed:
        return "", f"{new} is a staged move of {old} that kgme handoff open did not write"
    run_git(["--literal-pathspecs", "reset", "--quiet", "--", old, new], repo)
    run_git(["--literal-pathspecs", "checkout", "HEAD", "--", old], repo)
    (repo / new).unlink(missing_ok=True)
    return old, ""


def read_unchanged(repo: Path, rel: str) -> bool:
    in_head = run_git(["cat-file", "-e", f"HEAD:{rel}"], repo, check=False).returncode == 0
    return in_head and not commit_io.read_differs(repo, rel)


def read_refusal(repo: Path, settings: dict, handoff: str) -> str | tuple[str, str]:
    folder = paths.handoff_dir(settings, repo)
    found = read_proposal(folder, handoff)
    if found is None:
        return f"no proposal {handoff} under {folder.relative_to(repo).as_posix()}/{PROPOSED}/"
    path, fields, raw = found
    old = path.relative_to(repo).as_posix()
    new = (folder / path.name).relative_to(repo).as_posix()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return f"{old} is not UTF-8"
    problem = status_problem(fields)
    if problem:
        return f"{old}: {problem}"
    if opened_text(text) is None:
        return f"{old}: its frontmatter needs one `from:` and one `status:` line"
    if not read_unchanged(repo, old):
        return f"{old} differs from HEAD; commit the proposal as reviewed first"
    if (repo / new).exists() or (repo / new).is_symlink():
        return f"{new} already exists"
    quiet = commit.check_quiet(
        sync_git.read_branch(repo), commit_io.read_operation(repo), sync_git.read_counts(repo)
    )
    return quiet[0] if quiet else (old, new)


def write_back(repo: Path, old: str, new: str, original: bytes) -> str:
    try:
        run_git(["--literal-pathspecs", "reset", "--quiet", "--", old, new], repo, check=False)
        (repo / old).parent.mkdir(parents=True, exist_ok=True)
        (repo / old).write_bytes(original)
        (repo / new).unlink(missing_ok=True)
    except GIT_ERRORS as error:
        return f"; putting {old} back failed: {error}"
    return f"; {old} is back where it was"


def write_open(repo: Path, handoff: str, old: str, new: str, lint: Lint) -> str:
    original = (repo / old).read_bytes()
    opened = opened_text(original.decode("utf-8")) or ""
    try:
        run_git(["--literal-pathspecs", "mv", "--", old, new], repo)
        (repo / new).write_text(opened, encoding="utf-8")
        run_git(["--literal-pathspecs", "add", "--", new], repo)
        code, lines = lint(repo)
        if code != 0:
            last = lines[-1] if lines else "no output"
            return f"lint was red (exit {code}): {last}" + write_back(repo, old, new, original)
        message = f"handoff: open {handoff} ({handoff})"
        run_git(["--literal-pathspecs", "commit", "--quiet", "--message", message, "--",
                 old, new], repo)  # fmt: skip
    except GIT_ERRORS as error:
        reason = str(getattr(error, "stderr", "") or error).strip()[:200]
        return f"could not open: {reason}" + write_back(repo, old, new, original)
    except Exception as error:
        reason = f"{type(error).__name__}: {error}"[:200]
        return f"could not open: {reason}" + write_back(repo, old, new, original)
    except BaseException:
        write_back(repo, old, new, original)
        raise
    return ""


def run_open(base: Path, settings: dict, handoff: str, words: str, lint: Lint | None = None) -> int:
    repo = commit_io.read_toplevel(base)
    if repo is None or repo != base.resolve():
        print(f"kgme handoff open: {base} is not the top of a git checkout", file=sys.stderr)
        return REFUSED
    dirs = ledger.read_base_dirs(settings, repo)
    run_id = events.new_ulid()
    intent_id = ledger.append(make("intent", run_id, handoff, f"kgme handoff open {handoff}"), dirs)

    def close(code: int, summary: str, status: str) -> int:
        cls = None if code == 0 else "blocking"
        ledger.append(
            make("outcome", run_id, handoff, summary, status=status, class_=cls, ref=intent_id),
            dirs,
        )
        shown = events.clip(events.redact(summary))
        print(f"kgme handoff open: {shown}", file=sys.stdout if code == 0 else sys.stderr)
        return code

    problem = first_problem(handoff, words, os.environ)
    if problem:
        return close(REFUSED, f"refused: {problem}", "refused")
    try:
        restored, kept = write_restored(repo, settings, handoff)
        found = kept or read_refusal(repo, settings, handoff)
    except (*GIT_ERRORS, ValueError) as error:
        return close(FAILED, f"could not read: {str(error)[:200]}", "error")
    if isinstance(found, str):
        again = f"; {restored} was restored from a killed run" if restored else ""
        return close(REFUSED, f"refused: {found}{again}", "refused")
    old, new = found
    failed = write_open(repo, handoff, old, new, lint or commit_io.read_lint)
    if failed:
        return close(FAILED, f"not opened: {failed}", "error")
    return close(0, opened_summary(handoff, words), "ok")
