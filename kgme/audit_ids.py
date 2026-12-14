import fcntl
import os
import re
import subprocess
from collections.abc import Iterable
from pathlib import Path

from kgme import events, ledger, review_io
from kgme.workspace import read_worktrees

JOB = "audit"
KEY = "audit-id:"
LOCK_NAME = "audit-id.lock"
AUDIT_FOLDER = Path("docs") / "audit"
RESERVED = re.compile(r"^audit-id:AUDIT-(\d{4,})$")


def next_number(*sources: Iterable[int]) -> int:
    return 1 + max((number for source in sources for number in source), default=0)


def reserved_numbers(found: Iterable[dict]) -> list[int]:
    numbers = []
    for event in found:
        if event.get("kind") != "note" or event.get("job") != JOB:
            continue
        match = RESERVED.match(event.get("key") or "")
        if match:
            numbers.append(int(match.group(1)))
    return numbers


def audit_id(number: int) -> str:
    return f"AUDIT-{number:04d}"


def read_folder_highest(folders: Iterable[Path]) -> list[int]:
    return [review_io.read_next_audit_number(folder) - 1 for folder in folders]


def read_audit_folders(audit_dir: Path, main: Path) -> list[Path]:
    folders = [audit_dir]
    try:
        worktrees = read_worktrees(main)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return folders
    seen = {audit_dir.resolve()}
    for path, _ in worktrees:
        folder = path / AUDIT_FOLDER
        if folder.resolve() not in seen:
            seen.add(folder.resolve())
            folders.append(folder)
    return folders


def write_reservation(dirs: ledger.Dirs, folders: list[Path], lock_path: Path) -> str:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        try:
            reserved = reserved_numbers(ledger.read(dirs, stream="ledger"))
            reserved_id = audit_id(next_number(reserved, read_folder_highest(folders)))
            ledger.append(
                events.make_event(
                    source="kgme",
                    actor="kgme.audit_ids",
                    kind="note",
                    job=JOB,
                    key=KEY + reserved_id,
                    summary=f"reserved {reserved_id}",
                ),
                dirs,
            )
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
    finally:
        os.close(descriptor)
    return reserved_id


def run_reserve(places: review_io.Places) -> str:
    folders = read_audit_folders(places.audit_dir, places.root)
    return write_reservation(places.dirs, folders, places.scratch / LOCK_NAME)
