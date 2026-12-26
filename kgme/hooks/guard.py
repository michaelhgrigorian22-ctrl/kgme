"""The pure half of the pre-tool guard: which paths a call touches, and whether any is forbidden.

Purpose: decide, from the hook payload and the configuration alone, whether a tool call may
proceed. Everything that checks a file exists, reads a script, or writes an event lives in
`pre_tool_guard`.
Inputs: the hook payload dict; the `[hooks]` and `[paths]` sections of `kgme.toml`; the repo
root; for Bash, the fragments of any script the line would execute, read by the entry point
only after the line itself has been allowed.
Outputs: a `Decision` with the resolved candidate paths and, if refused, the reason.
Side effects: none that change anything. `Path.resolve()` consults the filesystem to follow
symlinks; it creates, reads, and writes nothing. Nothing here tests whether a file exists.

What this guard is and is not (HANDOFF-0028, ADR-013 §2, the F2 arbitration of 2026-09-15):
it is the enforcement layer that sees resolved paths, beside the settings deny list. For Bash
it scans every fragment of the command line, heredoc bodies and inline code included, and the
text of any script file the line executes, so that `python -c "open('.env')"` and
`uv run script.py` are caught when they name a forbidden file directly. A script the line only
copies, greps, or lists is not executed and is not scanned; a script that follows a runner word
anywhere in its command segment is. A `cd` inside the line, a glob the shell expands later, or
a name built at runtime are the recorded residual; the canary tests (HANDOFF-0032) measure it
and the OS-level boundary (HANDOFF-0038) closes it.
"""

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from kgme import loop_outputs

PATH_KEYS = ("file_path", "path", "notebook_path", "directory")
FILE_TOOLS = ("Read", "Edit", "Write", "NotebookEdit", "MultiEdit", "Glob", "Grep", "LS")
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
SCRIPT_SUFFIXES = (".py", ".sh", ".zsh", ".bash")
RUNNERS = ("python", "python3", "sh", "bash", "zsh", "source", ".", "run", "exec", "nohup")
FRAGMENT_SPLIT = re.compile(r"[\s;|&()<>`'\"{}\[\],=:]+")
SEGMENT_SPLIT = re.compile(r"(?:\|\||&&|[;|\n])")
REDIRECTION_PREFIX = re.compile(r"^[0-9]*[<>&|]+")
TRACE_FRAME = re.compile(r'^\s*File "(?P<path>[^"]+)", line \d+', re.M)
TRACEBACK = "Traceback (most recent call last):"


@dataclass(frozen=True)
class Decision:
    """`allowed` with the candidate paths examined, or refused with a one-line `reason`."""

    allowed: bool
    paths: tuple[Path, ...]
    reason: str


def fragments(text: str) -> list[str]:
    """Every path-like fragment of a command line or script text.

    Splitting on whitespace, shell operators, quotes, brackets, `=` and `:` isolates a filename
    wherever it sits: `cat .env;`, `--file=.env`, `open('.env')`, `<<EOF … .env … EOF`. A
    fragment that is empty, a flag, or a redirection prefix is dropped. `$HOME` and `~` expand.
    """
    found: list[str] = []
    for raw in FRAGMENT_SPLIT.split(text):
        fragment = REDIRECTION_PREFIX.sub("", raw)
        if not fragment or fragment.startswith("-"):
            continue
        found.append(os.path.expandvars(fragment))
    return found


def expand_home(fragment: str) -> Path:
    """`~` and `~user` expanded when the shell would expand them; otherwise the literal path.

    A tilde word that names no user (`~330` in a table, `~nosuchuser/x`) stays literal and is
    resolved against the working directory like any other word. `expanduser` raises on it,
    and a guard that raises fails closed and refuses the call (learned 2026-09-17).
    """
    path = Path(fragment)
    try:
        return path.expanduser()
    except RuntimeError:
        return path


def resolve_all(fragment_list: list[str], cwd: Path) -> tuple[Path, ...]:
    """Each fragment as an absolute path against `cwd`, symlinks followed."""
    resolved = []
    for fragment in fragment_list:
        path = expand_home(fragment)
        absolute = path if path.is_absolute() else cwd / path
        resolved.append(absolute.resolve())
    return tuple(resolved)


def candidate_paths(tool_name: str, tool_input: dict, cwd: Path) -> tuple[Path, ...]:
    """Every path a call names, resolved. Bash: every fragment; file tools: the named keys."""
    if tool_name == "Bash":
        return resolve_all(fragments(str(tool_input.get("command", ""))), cwd)
    named = []
    for key in PATH_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            named.append(value)
    return resolve_all(named, cwd)


def script_candidates(tool_name: str, tool_input: dict, cwd: Path) -> tuple[Path, ...]:
    """Script-suffixed words a Bash line would execute, resolved; existence is not checked here.

    A word counts as executed when it stands first on the line or when a runner word
    (`python`, `sh`, `bash`, `source`, `run`, …) precedes it anywhere in the same command
    segment, so `uv run python -X dev job.py` is caught while `cp a.py b.py` and
    `grep x tests/test_y.py` are not. Segments are split on `;`, `|`, `&&`, `||`, newlines.
    """
    if tool_name != "Bash":
        return ()
    found: list[Path] = []
    for segment in SEGMENT_SPLIT.split(str(tool_input.get("command", ""))):
        seen_runner = False
        for index, word in enumerate(fragments(segment)):
            if Path(word).name in RUNNERS:
                seen_runner = True
            executed = index == 0 or seen_runner
            path = expand_home(word)
            absolute = (path if path.is_absolute() else cwd / path).resolve()
            if executed and absolute.suffix in SCRIPT_SUFFIXES and absolute not in found:
                found.append(absolute)
    return tuple(found)


def _under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def is_under_any(path: Path, roots: list[Path]) -> bool:
    """True if `path` is one of `roots` or lies under one."""
    return any(_under(path, root) for root in roots)


def import_failure(stderr: str, package: Path) -> str | None:
    frames = [Path(match["path"]) for match in TRACE_FRAME.finditer(stderr)]
    inside = [frame for frame in frames if frame.suffix == ".py" and _under(frame, package)]
    if TRACEBACK not in stderr or not inside:
        return None
    parts = inside[-1].relative_to(package).with_suffix("").parts
    module = ".".join((package.name, *parts)).removesuffix(".__init__")
    return f"{module} ({stderr.strip().splitlines()[-1].strip()})"


def _name_matches(part: str, pattern: str) -> bool:
    """`.env` matches `.env` and `.env.local`; `*.env` matches `planted.env` and `prod.env.bak`."""
    if pattern.startswith("*."):
        suffix = pattern[1:]
        return part.endswith(suffix) or (suffix + ".") in part
    return part == pattern or part.startswith(pattern + ".")


def is_human_path(path: Path, repo_root: Path, human_paths: tuple[str, ...]) -> bool:
    """True if `path` is human-authored per `kgme.toml` `[hooks].human_paths`: an entry names a
    file, a directory and everything under it, or a one-level glob over the repository-relative
    path (`docs/*.md`). Paths outside the repository are not human paths; rule 2 has them."""
    try:
        rel = PurePosixPath(folded(path.relative_to(repo_root).as_posix()))
    except ValueError:
        return False
    for entry in map(folded, human_paths):
        if "*" in entry:
            if rel.full_match(entry):
                return True
        elif rel == PurePosixPath(entry) or PurePosixPath(entry) in rel.parents:
            return True
    return False


def folded(path: str) -> str:
    return unicodedata.normalize("NFC", path).casefold()


def exact_entry(raw: str, repo_root: Path, entries: tuple[str, ...]) -> str | None:
    for entry in entries:
        plain = PurePosixPath(entry)
        if plain.as_posix() != entry or plain.is_absolute() or ".." in plain.parts:
            continue
        if any(mark in entry for mark in "*?[]{}~$"):
            continue
        if raw in (entry, f"{repo_root}/{entry}"):
            return entry
    return None


def is_never_opened(entry: str, closed: tuple[str, ...]) -> bool:
    inside = PurePosixPath(folded(entry))
    roots = [PurePosixPath(folded(root)) for root in closed]
    return any(inside == root or root in inside.parents for root in roots)


def is_blocklisted(path: Path, blocklist: list[Path], name_patterns: list[str]) -> bool:
    """True if `path` is, or is under, a blocklisted root, or any part matches a name pattern."""
    if any(_under(path, root) for root in blocklist):
        return True
    return any(
        any(_name_matches(part, pattern) for part in path.parts) for pattern in name_patterns
    )


def decide(
    tool_name: str,
    tool_input: dict,
    cwd: Path,
    repo_root: Path,
    blocklist: list[Path],
    name_patterns: list[str],
    allow_outside: list[Path],
    extra_paths: tuple[Path, ...] = (),
    uninspectable: tuple[Path, ...] = (),
    human_paths: tuple[str, ...] = (),
    loop: tuple[str, ...] | str | None = None,
    loop_handoff: str = "",
    loop_dir: Path | None = None,
    opened: Path | None = None,
    not_opened: str = "",
) -> Decision:
    """The rule (HANDOFF-0028, ADR-013 §2):

    1. Any tool naming a blocklisted path, on the line or inside a script it runs, is refused.
    2. A file tool naming a path outside the repository is refused unless the path is under
       a root in `allow_outside`. A Bash line that executes a script the guard could not
       inspect (outside the allowed roots, or unreadable) is refused for the same reason.
    3. Everything else is allowed; the settings file still decides whether to ask.
    4. A file-writing tool (`Write`, `Edit`, `MultiEdit`, `NotebookEdit`) naming a
       human-authored path (`human_paths`) is refused: the diff is shown, approved, and applied
       through Bash (ADR-004). HANDOFF-0032 follow-up, Michou's ruling of 2026-09-23.
    5. In loop mode (`loop` is not None: `KGME_LOOP_HANDOFF` is set), a file-writing tool
       naming a path outside the handoff's `Outputs`, `tests/`, and `logs/scratch/` is
       refused, and every write is refused when `loop` is the reason there is no list
       (HANDOFF-0045 §2). A write under `loop_dir`, where the loop keeps the list, is
       refused even though `logs/scratch/` is otherwise allowed: the builder never edits its
       own fence (review cycle 1 F2). It is checked before rule 4, so its refusal names the
       loop; it never allows what another rule refuses. Bash, and every program a Bash line
       starts, is fenced in loop mode by the `loose` level's OS sandbox, whose
       `sandbox.filesystem.allowWrite` is the same list (ADR-022, which gives the sandbox
       Bash and the file tools to the hooks; HANDOFF-0047, which the loop, HANDOFF-0043,
       depends on), not by this rule: a pre-tool hook cannot see what a program writes (the
       arbitration of review cycle 1 F1).
    """
    paths = candidate_paths(tool_name, tool_input, cwd) + tuple(extra_paths)
    for path in paths:
        if is_blocklisted(path, blocklist, name_patterns):
            return Decision(False, paths, f"refused: {tool_name} names a blocklisted path {path}")
    if loop is not None and tool_name in WRITE_TOOLS:
        if isinstance(loop, str):
            return Decision(False, paths, f"refused: loop mode: {loop}; every write is refused")
        for path in paths:
            if loop_dir is not None and _under(path, loop_dir):
                return Decision(
                    False,
                    paths,
                    f"refused: {tool_name} names {path}, the loop's own Outputs list "
                    "(loop mode, HANDOFF-0045 §2)",
                )
            inside = _under(path, repo_root) and loop_outputs.is_inside(
                PurePosixPath(path.relative_to(repo_root).as_posix()), loop
            )
            if not inside:
                return Decision(
                    False,
                    paths,
                    f"refused: {tool_name} names {path}, outside {loop_handoff}'s Outputs "
                    "(loop mode, HANDOFF-0045 §2)",
                )
    if tool_name in WRITE_TOOLS:
        for path in paths:
            if is_human_path(path, repo_root, human_paths) and paths != (opened,):
                return Decision(
                    False,
                    paths,
                    f"refused: {tool_name} names a human-authored path {path}; show the diff, "
                    "get approval, apply it through Bash (ADR-004)"
                    + (f"; not opened: {not_opened}" if not_opened else ""),
                )
    if tool_name in FILE_TOOLS:
        for path in paths:
            if not _under(path, repo_root) and not is_under_any(path, allow_outside):
                return Decision(
                    False, paths, f"refused: {tool_name} names a path outside the repository {path}"
                )
    for script in uninspectable:
        return Decision(
            False, paths, f"refused: Bash runs a script the guard cannot inspect {script}"
        )
    return Decision(True, paths, "")
