import contextlib
import errno
import hashlib
import os
import re
import stat
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from kgme import (
    cheap,
    classes,
    config,
    diff_lane,
    events,
    ledger,
    nous_review,
    nous_send,
    paths,
)
from kgme.review_io import Places
from kgme.sync_git import run_git

ACTOR = "kgme.nous_worker"
JOB = "nous-worker"
REPORTS = "docs/audit/"
MAX_ROUNDS = 4
MAX_TEXT = 300_000
FIRST_CHARS, LAST_CHARS = 4_000, 12_000
START, MIDDLE, END = "<<<<<<< OLD", "=======", ">>>>>>> NEW"
MARKS = (START, MIDDLE, END)
FOLDER = os.O_RDONLY | os.O_DIRECTORY
SAFE = os.O_NOFOLLOW | os.O_NONBLOCK
FILE_LINE = re.compile(r"[\s*#>`-]*FILE:[\s*`\"']*(?P<path>.*?)[\s*`\"']*")
BUILDS = (classes.CODE, classes.TIER2)
EXAMPLE = f"""FILE: pkg/greet.py
{START}
def greet(name):
    return "Hello" + name
{MIDDLE}
def greet(name):
    return "Hello, " + name
{END}

FILE: pkg/new_file.py
{START}
{MIDDLE}
LIMIT = 3
{END}
"""
RULES = f"""You build one small task by answering with edits. You have no tools: a program applies
your edits, runs the command, and sends you the output if it is still red.

# The form of your answer

Each edit is a line `FILE: path`, a line `{START}`, the old lines, a line `{MIDDLE}`, the new
lines, and a line `{END}`. An example with two edits:

{EXAMPLE}
- Copy the old lines exactly from the file below, whole lines with their spaces. They must stand
  exactly once in the file: add lines around them until they do.
- For a new file, leave the old lines empty. An existing file always needs old lines.
- Give as many edits as you need. If one is wrong, none is applied.
- Change only the paths the task allows.
- Write no comments and no docstrings in code.

# The task

"""


@dataclass(frozen=True)
class Edit:
    path: str
    old: tuple[str, ...]
    new: tuple[str, ...]


@dataclass(frozen=True)
class Job:
    model: str
    unit: str
    prompt: str
    shown: tuple[str, ...]
    export: Path
    tree: Path
    out: Path
    run: str
    dirs: ledger.Dirs
    places: Places
    excluded: tuple[str, ...]
    refused: Callable[[str], bool]


@dataclass(frozen=True)
class Built:
    used: list[int | None] = field(default_factory=list)
    absent: str = ""
    note: str = ""

    def tokens(self) -> str:
        known = [count for count in self.used if count is not None]
        return str(sum(known)) if sum(known) and len(known) == len(self.used) else "-"


def parse_edits(reply: str) -> list[Edit]:
    found: list[Edit] = []
    path, old, new = "", None, None
    for line in reply.replace("\r\n", "\n").split("\n"):
        mark = line.rstrip()
        if mark not in MARKS:
            named = FILE_LINE.fullmatch(line) if old is None else None
            if new is not None:
                new.append(line)
            elif old is not None:
                old.append(line)
            elif named:
                path = named["path"]
        elif mark == START and old is None and path:
            old = []
        elif mark == MIDDLE and old is not None and new is None:
            new = []
        elif mark == END and new is not None:
            found.append(Edit(path, tuple(old), tuple(new)))
            old = new = None
        else:
            raise ValueError(f"a line `{mark}` stands where the form has none")
    if old is not None:
        raise ValueError("the last edit is cut off")
    if not found:
        raise ValueError("no edit in the form was found")
    return found


def clean_path(name: str) -> str:
    pure = PurePosixPath(name)
    plain = name.isprintable() and "\\" not in name and not name.startswith("~")
    if not pure.parts or not plain or pure.is_absolute() or ".." in pure.parts:
        raise ValueError(f"{name!r} is not a plain path inside the repository")
    if any(part.casefold() == ".git" for part in pure.parts):
        raise ValueError(f"{name} is inside .git")
    return pure.as_posix()


@contextlib.contextmanager
def open_folder(export: Path, path: str, make: bool = False) -> Iterator[int]:
    held = os.open(export, FOLDER)
    try:
        for part in PurePosixPath(path).parts[:-1]:
            if make:
                with contextlib.suppress(FileExistsError):
                    os.mkdir(part, dir_fd=held)
            try:
                inner = os.open(part, FOLDER | os.O_NOFOLLOW, dir_fd=held)
            except OSError as error:
                if error.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise ValueError(f"{path} goes through a link or a file") from None
                raise
            os.close(held)
            held = inner
        yield held
    finally:
        os.close(held)


@contextlib.contextmanager
def open_plain(folder: int, path: str, flags: int) -> Iterator[int]:
    name = PurePosixPath(path).name
    try:
        found = os.open(name, flags | SAFE, 0o644, dir_fd=folder)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError(f"{path} is a link") from None
        raise
    try:
        opened = os.fstat(found)
        try:
            named = os.stat(name, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            raise ValueError(f"{path} was a link that is gone") from None
        same = os.path.samestat(opened, named)
        if not same or not stat.S_ISREG(named.st_mode) or named.st_nlink != 1:
            raise ValueError(f"{path} is not a plain file, or has a second link")
        yield found
    finally:
        os.close(found)


def read_file(export: Path, path: str) -> str | None:
    most = 4 * MAX_TEXT
    try:
        with open_folder(export, path) as folder, open_plain(folder, path, os.O_RDONLY) as found:
            with os.fdopen(found, "rb", closefd=False) as handle:
                body = handle.read(most + 1)
    except FileNotFoundError:
        return None
    if len(body) > most:
        raise ValueError(f"{path} is too large; nothing is sent")
    return body.decode("utf-8")


def write_file(export: Path, path: str, body: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT
    with open_folder(export, path, make=True) as folder, open_plain(folder, path, flags) as found:
        os.ftruncate(found, 0)
        with os.fdopen(found, "wb", closefd=False) as handle:
            handle.write(body)


def unlink_file(export: Path, path: str) -> None:
    with open_folder(export, path) as folder:
        os.unlink(PurePosixPath(path).name, dir_fd=folder)


def apply_edit(path: str, current: str | None, edit: Edit) -> str:
    blank = not any(line.strip() for line in edit.old)
    if not current:
        if not blank:
            raise ValueError(f"{path} is new or empty, so its OLD lines must be empty")
        return "".join(f"{line}\n" for line in edit.new)
    if blank:
        raise ValueError(f"{path} exists, so its OLD lines must not be empty")
    lines, size = current.split("\n"), len(edit.old)
    found = [n for n in range(len(lines)) if tuple(lines[n : n + size]) == edit.old]
    if len(found) != 1:
        raise ValueError(
            f"the OLD lines that start with {edit.old[0]!r} stand {len(found)} times in {path}, "
            "not once"
        )
    return "\n".join([*lines[: found[0]], *edit.new, *lines[found[0] + size :]])


def write_back(export: Path, before: dict[str, str | None], paths_written: list[str]) -> None:
    for path in paths_written:
        text = before[path]
        if text is None:
            with contextlib.suppress(OSError, ValueError):
                unlink_file(export, path)
        else:
            write_file(export, path, text.encode("utf-8"))


def write_edits(export: Path, edits: list[Edit], refused: Callable[[str], bool]) -> None:
    before: dict[str, str | None] = {}
    after: dict[str, str] = {}
    for edit in edits:
        path = clean_path(edit.path)
        if refused(path):
            raise ValueError(f"{path} is not a path you may change")
        if path not in before:
            before[path] = read_file(export, path)
        after[path] = apply_edit(path, after.get(path, before[path]), edit)
    bodies = {path: text.encode("utf-8") for path, text in after.items()}
    written: list[str] = []
    try:
        for path, body in bodies.items():
            written.append(path)
            write_file(export, path, body)
    except (OSError, ValueError):
        write_back(export, before, written)
        raise


def trim_output(text: str, folders: list[Path]) -> str:
    inside = {str(form) for folder in folders for form in (folder, folder.resolve())}
    for name in sorted(inside, key=len, reverse=True):
        text = text.replace(name, ".")
    text = text.replace(str(Path.home()), "~")
    left = len(text) - FIRST_CHARS - LAST_CHARS
    if left <= 0:
        return text
    return f"{text[:FIRST_CHARS]}\n[{left} characters left out]\n{text[-LAST_CHARS:]}"


def read_places(main: Path, tree: Path, settings: dict, dirs: ledger.Dirs) -> Places:
    return Places(
        dirs=dirs, audit_dir=paths.audit_dir(settings, main),
        scratch=paths.scratch_dir(settings, main), payloads=paths.payloads_dir(settings, main),
        handoff_dir=paths.handoff_dir(settings, main),
        prompt_path=paths.review_prompt(settings, main), root=main, workspace=tree,
    )  # fmt: skip


def check_model(model: str, places: Places) -> None:
    nous_review.check_model(model, places)
    rows = cheap.read_registry_rows(places.root)
    found = classes.read_class(config.read_config(), classes.NOUS, model, rows)
    if found not in BUILDS:
        raise ValueError(f"{model} on {classes.NOUS} is of class {found}; it may not build")


def read_others(export: Path, tree: Path) -> list[Path]:
    beside = {found.resolve() for root in (export, tree) for found in root.parent.iterdir()}
    return sorted(beside - {export.resolve()})


def read_names(job: Job) -> list[str]:
    asked = ["--literal-pathspecs", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = run_git([*asked, "--", *job.shown], job.export).stdout.split("\0")
    wanted = [n for n in dict.fromkeys(listed) if n in job.shown or not n.startswith(REPORTS)]
    return [n for n in wanted if n and os.path.lexists(job.export / n)]


def read_text(job: Job, output: str, refusal: str = "") -> str:
    parts = [RULES, job.prompt, "\n\n# The files as they stand now\n"]
    for name in read_names(job):
        problem = diff_lane.path_problem(name, list(job.excluded))
        if problem:
            raise ValueError(f"{problem}; nothing is sent")
        body = read_file(job.export, name) or ""
        about = "read only" if job.refused(name) else "you may change it"
        parts.append(f"\n===== {name} ({about}) =====\n{body}\n===== end of {name} =====\n")
    folders = [job.export, job.tree]
    parts.append(f"\n# The output of the command\n\n{trim_output(output, folders)}\n")
    if refusal:
        parts.append(
            "\n# Your last answer was refused\n\n"
            f"{trim_output(refusal, folders)}. So nothing was applied, and the files above are "
            "as they were before it. Send all your edits again, corrected.\n"
        )
    text = "".join(parts)
    if len(text) > MAX_TEXT:
        raise ValueError(f"the text is too large, {len(text)} characters; nothing is sent")
    kept = nous_review.read_kept_name(text, job.places)
    if kept:
        raise ValueError(f"{kept}, and memory/ and logs/ are never sent; nothing is sent")
    return text


def run_send(job: Job, number: int, text: str) -> tuple[str, int | None]:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    about = f"round={number} input sha256 {digest[:16]} {job.unit} {job.model}"
    shared = {
        "source": "kgme", "actor": ACTOR, "job": JOB, "run_id": job.run,
        "key": f"nous:{job.unit}:{job.run}:{number}", "payload_sha256": digest,
    }  # fmt: skip
    intent = ledger.append(events.make_event(
        kind="intent", summary=events.clip(events.redact(f"nous worker sends: {about}")), **shared
    ), job.dirs)  # fmt: skip
    try:
        reply, tokens = nous_send.send_counted(job.model, text)
    except Exception as error:
        failed = f"nous worker failed: {type(error).__name__} {about}"
        ledger.append(events.make_event(
            kind="outcome", status="error", ref=intent,
            class_=events.classify_failure(f"{type(error).__name__}: {error}"),
            summary=events.clip(events.redact(failed)), **shared,
        ), job.dirs)  # fmt: skip
        raise
    answered = f"nous worker answered: tokens={'-' if tokens is None else tokens} {about}"
    ledger.append(events.make_event(
        kind="outcome", status="ok", ref=intent,
        summary=events.clip(events.redact(answered)), **shared,
    ), job.dirs)  # fmt: skip
    return reply, tokens


def write_round(job: Job, number: int, name: str, text: str) -> None:
    job.out.mkdir(parents=True, exist_ok=True)
    (job.out / f"round-{number}-{name}").write_bytes(text.encode("utf-8", "backslashreplace"))


def run_rounds(
    job: Job, text: str, output: str, run_acceptance: Callable[[], tuple[int, str]]
) -> Built:
    used: list[int | None] = []
    refusal = ""
    for number in range(1, MAX_ROUNDS + 1):
        try:
            if number > 1:
                text = read_text(job, output, refusal)
            write_round(job, number, "sent.md", text)
            reply, tokens = run_send(job, number, text)
        except Exception as error:
            why = f"round {number}: {type(error).__name__}: {error}"
            return Built(used, note=why) if used else Built(absent=why)
        used.append(tokens)
        try:
            write_round(job, number, "reply.md", reply)
            write_edits(job.export, parse_edits(reply), job.refused)
        except (OSError, ValueError) as error:
            refusal = str(error)
            continue
        refusal = ""
        try:
            status, output = run_acceptance()
        except (OSError, ValueError) as error:
            return Built(used, note=f"round {number}: {type(error).__name__}: {error}")
        if status == 0:
            return Built(used)
    return Built(used, note="the last answer was refused" if refusal else "")
