import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from kgme import capture, commit, commit_io, events, ledger, paths, sync_git
from kgme.sync_git import run_git

JOB = "handoff"
ACTOR = "kgme.handoff"
PROPOSED = "proposed"
REFUSED, FAILED = 2, 1
GIT_ERRORS = (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError)
OPENED = {"from": "michou", "status": "open"}
Lint = Callable[[Path], tuple[int, list[str]]]


def opened_summary(handoff: str, words: str) -> str:
    return f"opened {handoff} on his word: {words}"


def word_problem(words: str, handoff: str) -> str:
    try:
        capture.check_words(words)
    except capture.Unreadable as error:
        return str(error).replace("capture one line", "give one line")
    summary = opened_summary(handoff, words)
    if events.clip(events.redact(summary)) != summary:
        return "the words would not fit one ledger event unchanged; give them shorter"
    return ""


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
    return events.make_event(
        source="kgme",
        actor=ACTOR,
        kind=kind,
        job=f"{JOB}:{handoff}",
        key=f"{JOB}:open:{handoff}",
        run_id=run_id,
        summary=summary,
        **more,
    )


def read_proposal(folder: Path, handoff: str) -> tuple[Path, dict] | None:
    listed = sorted((folder / PROPOSED).glob("*.md")) if (folder / PROPOSED).is_dir() else []
    for path in listed:
        fields = commit_io.frontmatter_of(path.read_text(encoding="utf-8"))
        if fields.get("id") == handoff:
            return path, fields
    return None


def read_unchanged(repo: Path, rel: str) -> bool:
    in_head = run_git(["cat-file", "-e", f"HEAD:{rel}"], repo, check=False).returncode == 0
    return in_head and not commit_io.read_differs(repo, rel)


def read_refusal(repo: Path, settings: dict, handoff: str, words: str) -> str | tuple[str, str]:
    problem = word_problem(words, handoff)
    if problem:
        return problem
    folder = paths.handoff_dir(settings, repo)
    found = read_proposal(folder, handoff)
    if found is None:
        return f"no proposal {handoff} under {folder.relative_to(repo).as_posix()}/{PROPOSED}/"
    path, fields = found
    old = path.relative_to(repo).as_posix()
    new = (folder / path.name).relative_to(repo).as_posix()
    problem = status_problem(fields)
    if problem:
        return f"{old}: {problem}"
    if opened_text(path.read_text(encoding="utf-8")) is None:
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
    except OSError as error:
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
        print(f"kgme handoff open: {summary}", file=sys.stdout if code == 0 else sys.stderr)
        return code

    try:
        found = read_refusal(repo, settings, handoff, words)
    except GIT_ERRORS as error:
        return close(FAILED, f"could not read: {str(error)[:200]}", "error")
    if isinstance(found, str):
        return close(REFUSED, events.clip(events.redact(f"refused: {found}")), "refused")
    old, new = found
    failed = write_open(repo, handoff, old, new, lint or commit_io.read_lint)
    if failed:
        return close(FAILED, events.clip(events.redact(f"not opened: {failed}")), "error")
    return close(0, opened_summary(handoff, words), "ok")
