import os
import subprocess
import sys
from pathlib import Path

from kgme import frontmatter, land, ledger, paths, status
from kgme.sync_git import run_git


def write_stderr(words: str) -> None:
    print(f"kgme status: {' '.join(words.split())}", file=sys.stderr)


def read_open_handoffs(folder: Path) -> list[status.Handoff]:
    found = []
    for path in sorted(folder.glob("*.md")):
        try:
            data, _ = frontmatter.parse_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as error:
            write_stderr(f"skipped {path.name}, it cannot be read: {error}")
            continue
        if data.get("status") == "open" and isinstance(data.get("id"), str):
            found.append(status.Handoff(data["id"]))
    return found


def read_git(base: Path, args: list[str]) -> str | None:
    try:
        done = run_git(args, base, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        write_stderr(f"git {args[0]} failed: {error}")
        return None
    if done.returncode != 0:
        said = (done.stderr or done.stdout or "").strip() or f"exit {done.returncode}"
        write_stderr(f"git {args[0]} failed: {said}")
        return None
    return done.stdout


def read_heads(base: Path) -> dict[str, tuple[str, str]]:
    listing = ["for-each-ref", "--sort=-committerdate", "--format=%(refname:short) %(objectname)"]
    text = read_git(base, [*listing, "refs/heads/crew/"])
    if text is None:
        return {}
    heads: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        branch, _, sha = line.partition(" ")
        parts = branch.split("/")
        if len(parts) != 3 or not sha:
            continue
        if parts[1] not in heads or parts[2] == "integration":
            heads[parts[1]] = (branch, sha)
    return heads


def read_merges(base: Path) -> list[status.Merge]:
    args = ["log", f"refs/heads/{land.TRUNK}", "--merges", "-E", "--grep=HANDOFF-[0-9]+"]
    args += [f"--max-count={status.MERGES_READ}", "--format=%H%x1f%P%x1f%cI%x1f%B%x1e"]
    text = read_git(base, args)
    return [] if text is None else status.parse_merges(text)


def read_status(base: Path, settings: dict) -> str:
    handoffs = read_open_handoffs(paths.handoff_dir(settings, base))
    history = ledger.read(ledger.read_base_dirs(settings, base), stream="ledger")
    return status.render(handoffs, history, read_heads(base), read_merges(base))


def write_status(base: Path, text: str) -> str:
    target = paths.resolve(status.STATUS_PATH, base)
    try:
        current = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return f"{status.STATUS_PATH} cannot be read: {error}"
    parts = frontmatter.split_frontmatter(current)
    if parts is None:
        return f"{status.STATUS_PATH} has no frontmatter to keep"
    head = current[: len(current) - len(parts[1])]
    staged = target.with_name(f".{target.name}.status")
    staged.write_text(head + "\n" + text, encoding="utf-8")
    os.replace(staged, target)
    return ""


def run_status(base: Path, settings: dict, write: bool) -> int:
    text = read_status(base, settings)
    if not write:
        print(text, end="")
        return 0
    refused = write_status(base, text)
    if refused:
        print(f"kgme status: {refused}", file=sys.stderr)
        return 2
    print(f"kgme status: wrote {status.STATUS_PATH}, {len(text.splitlines())} lines")
    return 0
