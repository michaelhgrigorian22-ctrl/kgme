import stat
import subprocess
from pathlib import Path

FILE = "AGENTS.md"
LINK = "CLAUDE.md"
NAMES = (FILE, LINK)
LINK_MODE = "120000"
REGULAR_MODES = ("100644", "100755")
GIT_SECONDS = 30


def pick(texts: dict[str, bytes], where: str) -> tuple[str, str]:
    held = [name for name in NAMES if name in texts]
    if not held:
        raise ValueError(f"{where}: neither {FILE} nor {LINK} is a regular file")
    if len({texts[name] for name in held}) > 1:
        raise ValueError(f"{where}: both {FILE} and {LINK} are regular files, and they differ")
    return held[0], texts[held[0]].decode("utf-8")


def run_git(base: Path, *argv: str) -> bytes:
    try:
        done = subprocess.run(
            ["git", *argv], cwd=base, capture_output=True, check=False, timeout=GIT_SECONDS
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"git {argv[0]} took over {GIT_SECONDS} s in {base}") from error
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"git {argv[0]} failed in {base}: {said}")
    return done.stdout


def read_from_commit(main: Path) -> tuple[str, str]:
    texts = {}
    for row in run_git(main, "ls-tree", "-z", "--full-tree", "HEAD", "--", *NAMES).split(b"\0"):
        if row:
            fields, name = row.decode("utf-8").split("\t", 1)
            mode, _, blob = fields.split()
            if mode in REGULAR_MODES:
                texts[name] = run_git(main, "cat-file", "blob", blob)
    return pick(texts, f"{main} at HEAD")


def read_from_disk(base: Path) -> tuple[str, str]:
    texts = {}
    for name in NAMES:
        path = base / name
        try:
            regular = stat.S_ISREG(path.lstat().st_mode)
        except FileNotFoundError:
            continue
        if regular:
            texts[name] = path.read_bytes()
    return pick(texts, str(base))


def read_tracked(base: Path) -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    specs = (FILE, f":(glob)**/{LINK}")
    for row in run_git(base, "ls-files", "-s", "-z", "--", *specs).split(b"\0"):
        if row:
            fields, name = row.decode("utf-8", "surrogateescape").split("\t", 1)
            mode, blob, _ = fields.split()
            if mode in REGULAR_MODES:
                found[name] = None
            elif mode == LINK_MODE:
                found[name] = run_git(base, "cat-file", "blob", blob).decode("utf-8", "replace")
    return found
