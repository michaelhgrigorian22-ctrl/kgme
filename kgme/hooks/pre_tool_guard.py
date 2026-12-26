"""PreToolUse entry point: write the intent, or the intent and its refusal (HANDOFF-0028).

Purpose: the enforcement layer ADR-008 named and the first half of the ADR-013 §4 pair. Since
2026-09-23 (HANDOFF-0032 follow-up, Michou's ruling) it also refuses the file-writing tools on
the human-authored paths `kgme.toml` `[hooks].human_paths` names: guard rule 4. In loop mode
(`KGME_LOOP_HANDOFF`, HANDOFF-0045 §2) it refuses a file write outside the handoff's
`Outputs` list, read from `<scratch>/loop/<KGME_LOOP_RUN>/outputs.txt`: guard rule 5. In the
cheap lane (`KGME_GUARD_ROOT`, HANDOFF-0053) it judges paths against the export it names.
Inputs: the hook JSON on stdin; `kgme.toml` `[hooks]` and `[paths]`; `--test-streams` for tests.
Outputs: exit 0 to let the call proceed under the settings file; exit 2 with one line on
stderr to block it. Nothing on stdout.
Side effects: one or two ledger or trace lines per call; reads any script a Bash line would
run, and only after the line itself has been allowed, so a forbidden path is never opened.
Any internal failure is itself recorded as a blocking outcome when the ledger can be reached,
and the call is blocked either way.

This module is live on every tool call of every Claude Code session in the repository. It is
never edited in place: a half-edited guard blocks the edit that would finish it (learned twice,
2026-09-15, AUDIT-0014). A new version is staged, exercised, and copied in whole.
"""

import os
import stat
import sys
from collections.abc import Mapping
from pathlib import Path

from kgme import clean_fs, events, ledger, loop_outputs, paths
from kgme.hooks import common, guard

PROJECT_FLAG = "--project"
FALLBACK_FLAG = "--fallback-stderr"
PACKAGE = "kgme"


def main(argv: list[str]) -> int:
    """Read, decide, record, exit. Returns the exit code; `sys.exit` happens only at the edge."""
    session_id = "no-session"
    try:
        payload = common.read_payload()
        session_id = str(payload.get("session_id") or session_id)
        places, settings = common.read_places(argv)
        hooks = settings["hooks"]
        tool_name = str(payload["tool_name"])
        tool_input = payload.get("tool_input") or {}
        # this checkout, or the cheap lane's export (HANDOFF-0053); a relative blocklist entry
        # holds in both
        root = _read_judged_root(argv, settings)
        failed = _read_fallback(argv, root)
        cwd = Path(payload.get("cwd") or root)
        bases = dict.fromkeys((paths.root(), root))
        blocklist = [
            paths.resolve(p, base)
            for p in hooks["blocklist"]
            if not p.startswith("**/")
            for base in bases
        ]
        blocklist += paths.tier1_paths(settings)
        name_patterns = [p[3:] for p in hooks["blocklist"] if p.startswith("**/")]
        allow_outside = [paths.resolve(p) for p in hooks.get("allow_outside", [])]
        human = tuple(hooks["human_paths"])
        handoff = os.environ.get(loop_outputs.ENV_HANDOFF, "")
        loop = loop_outputs.read_outputs(places.scratch)
        opened, not_opened = read_opened(
            tool_name, tool_input, root, settings, places, loop, os.environ
        )
        fences = {
            "opened": opened,
            "not_opened": not_opened,
            "human_paths": human,
            "loop": loop,
            "loop_handoff": handoff,
            "loop_dir": places.scratch / "loop",
        }
        rule = (cwd, root, blocklist, name_patterns, allow_outside)
        # First the line alone. Only an allowed line has its scripts opened: every script path
        # is itself a fragment of the line, so a forbidden one is refused before any read.
        decision = guard.decide(tool_name, tool_input, *rule, **fences)
        if decision.allowed:
            extra, uninspectable = _read_script_fragments(
                tool_name, tool_input, cwd, root, allow_outside
            )
            if extra or uninspectable:
                decision = guard.decide(
                    tool_name,
                    tool_input,
                    *rule,
                    extra_paths=extra,
                    uninspectable=uninspectable,
                    **fences,
                )
        parent = common.read_session_parent(session_id, places.streams)
        if failed is not None:
            _append_fallback_note(failed, root, tool_name, session_id, parent, places.streams)
        # A refused call's intent carries the blocking class so the writer routes it to the
        # ledger beside its refusal (ADR-019 §2); an allowed call's intent carries none.
        intent_id = _append_intent(
            payload,
            places.streams,
            tool_name,
            tool_input,
            session_id,
            parent,
            len(decision.paths),
            None if decision.allowed else "blocking",
        )
        if decision.allowed:
            return 0
        ledger.append(
            events.make_event(
                source="claude-code",
                actor="claude-code.hook",
                kind="outcome",
                status="refused",
                class_="blocking",
                run_id=session_id,
                job=f"tool:{tool_name}",
                key=common.call_key(payload),
                ref=intent_id,
                parent=parent,
                summary=events.clip(decision.reason),
            ),
            places.streams,
        )
        print(decision.reason, file=sys.stderr)
        return 2
    except Exception as error:  # noqa: BLE001 - a guard that cannot decide must block, and say why
        print(f"refused: guard failed: {type(error).__name__}: {error}", file=sys.stderr)
        _record_failure(argv, error, session_id)
        return 2


def _read_script_fragments(
    tool_name: str, tool_input: dict, cwd: Path, root: Path, allow_outside: list[Path]
) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
    """Paths named inside the scripts a Bash line runs, and the scripts the guard may not read.

    Effects live here, not in `guard`: the existence check and the read. A script outside the
    repository and the allowed roots, or one that cannot be read, is reported uninspectable and
    the line is refused; its text is never opened.
    """
    extra: list[Path] = []
    uninspectable: list[Path] = []
    for script in guard.script_candidates(tool_name, tool_input, cwd):
        if not script.is_file():
            continue
        if not guard.is_under_any(script, [root, *allow_outside]):
            uninspectable.append(script)
            continue
        text = common.read_script_text(script)
        if text is None:
            uninspectable.append(script)
            continue
        extra.extend(guard.resolve_all(guard.fragments(text), cwd))
    return tuple(extra), tuple(uninspectable)


def _append_intent(
    payload: dict,
    dirs: ledger.Dirs,
    tool_name: str,
    tool_input: dict,
    session_id: str,
    parent: str | None,
    candidates: int,
    class_: str | None,
) -> str:
    """The intent, with the budgeted summary; if redaction still overflows the writer's cap,
    once more with the withheld summary. Any other error propagates and blocks the call."""
    fields = dict(
        source="claude-code",
        actor="claude-code.hook",
        kind="intent",
        class_=class_,
        run_id=session_id,
        job=f"tool:{tool_name}",
        key=common.call_key(payload),
        parent=parent,
    )
    try:
        summary = common.summarize_call(tool_name, tool_input, candidates)
        return ledger.append(events.make_event(summary=summary, **fields), dirs)
    except ValueError as error:
        if "after redaction" not in str(error):
            raise
        summary = common.withheld_call(tool_name, candidates)
        return ledger.append(events.make_event(summary=summary, **fields), dirs)


def read_opened(
    tool_name: str,
    tool_input: dict,
    root: Path,
    settings: dict,
    places: common.Places,
    loop: tuple[str, ...] | str | None,
    environ: Mapping[str, str],
) -> tuple[Path | None, str]:
    if not isinstance(loop, tuple) or tool_name not in guard.WRITE_TOOLS:
        return None, ""
    named = [tool_input[key] for key in guard.PATH_KEYS if tool_input.get(key)]
    if len(named) != 1 or not isinstance(named[0], str):
        return None, "the call does not name one path"
    human = tuple(settings["hooks"]["human_paths"])
    spelled = guard.resolve_all([named[0]], root)[0]
    if not guard.is_human_path(spelled, root, human):
        return None, ""
    entry = guard.exact_entry(named[0], root, loop)
    if entry is None:
        return None, "the run's Outputs do not name that exact path"
    if guard.is_never_opened(entry, ("memory", settings["paths"].get("vault", "memory"))):
        return None, "memory/ stays closed"
    handoff = environ.get(loop_outputs.ENV_HANDOFF, "")
    try:
        problem = _read_level_problem(places, environ.get(loop_outputs.ENV_RUN, ""))
        problem = problem or _read_path_problem(root, entry)
        problem = problem or _read_handoff_problem(places.root, settings, handoff, entry)
    except (clean_fs.Refused, OSError, ValueError) as error:
        problem = f"{type(error).__name__}: {error}"
    return (None, problem) if problem else (root / entry, "")


def _read_level_problem(places: common.Places, run: str) -> str:
    notes = [
        event
        for event in (ledger.read(places.streams, run_id=run, stream="ledger") if run else [])
        if event["kind"] == "note" and event["actor"] == "kgme.session"
    ]
    if [event["key"] for event in notes] == ["session:loose"]:
        return ""
    return "the ledger does not show this run as one loose session"


def _read_path_problem(root: Path, entry: str) -> str:
    current = root
    for part in Path(entry).parts:
        here = os.listdir(current) if current.is_dir() else []
        current = current / part
        if current.is_symlink():
            return f"{entry} is a link or lies under one"
        if part not in here and os.path.lexists(current):
            return f"{entry} is not spelled as it is on disk"
    if not os.path.lexists(current):
        return ""
    held = current.lstat()
    if not stat.S_ISREG(held.st_mode):
        return f"{entry} is not a file"
    return f"{entry} has a second name on disk" if held.st_nlink != 1 else ""


def _read_handoff_problem(main_root: Path, settings: dict, handoff: str, entry: str) -> str:
    from kgme.frontmatter import parse_frontmatter

    if not loop_outputs.HANDOFF_ID.match(handoff):
        return "the run names no handoff"
    folder = paths.handoff_dir(settings, main_root)
    found = []
    for path in sorted(folder.glob("*.md")):
        text = clean_fs.read_regular_bytes(main_root, path).decode("utf-8")
        if handoff not in text:
            continue
        data, _ = parse_frontmatter(text)
        if data.get("id") == handoff:
            found.append((data, text))
    if len(found) != 1:
        return f"{len(found)} handoffs at the top of docs/handoff/ carry the id {handoff}"
    data, text = found[0]
    if data.get("status") != "open" or data.get("from") not in ("cowork", "michou"):
        return f"{handoff} is {data.get('status')}, from {data.get('from')}"
    named = loop_outputs.parse_outputs(text)
    return "" if entry in named else f"{handoff}'s Outputs do not name {entry}"


def _flag_value(argv: list[str], flag: str) -> str | None:
    if flag not in argv:
        return None
    at = argv.index(flag) + 1
    if at >= len(argv):
        raise ValueError(f"{flag} takes a value")
    return argv[at]


def _read_judged_root(argv: list[str], settings: dict) -> Path:
    named = common.read_guard_root(settings)
    project = _flag_value(argv, PROJECT_FLAG)
    if project is None or named != paths.root():
        return named
    root = Path(project).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"{PROJECT_FLAG} names {root}, not a folder")
    return root


def _read_fallback(argv: list[str], root: Path) -> str | None:
    text = _flag_value(argv, FALLBACK_FLAG)
    if text is None:
        return None
    failed = guard.import_failure(text, root / PACKAGE)
    if failed is None:
        print(text, file=sys.stderr)
        raise RuntimeError(
            "the workspace's guard stopped before deciding, and not on an import of its package"
        )
    return failed


def _append_fallback_note(
    failed: str, root: Path, tool_name: str, session_id: str, parent: str | None, dirs: ledger.Dirs
) -> None:
    summary = (
        f"guard fallback: {failed} did not import in {root}; "
        f"the guard of {paths.root()} judged this call"
    )
    ledger.append(
        events.make_event(
            source="claude-code",
            actor="claude-code.hook",
            kind="note",
            run_id=session_id,
            job=f"tool:{tool_name}",
            parent=parent,
            summary=events.clip(summary),
        ),
        dirs,
    )


def _record_failure(argv: list[str], error: Exception, session_id: str) -> None:
    """Best effort: a blocking outcome naming the failure. If the ledger failed, stderr is all."""
    try:
        places, _ = common.read_places(argv)
        ledger.append(
            events.make_event(
                source="claude-code",
                actor="claude-code.hook",
                kind="outcome",
                status="error",
                class_="blocking",
                run_id=session_id,
                job="tool:unknown",
                summary=f"guard failed: {type(error).__name__}",
            ),
            places.streams,
        )
    except Exception:  # noqa: BLE001 - nothing left to report to
        return


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
