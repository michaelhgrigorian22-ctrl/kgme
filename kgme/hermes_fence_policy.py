"""Hermes's fence, the policy (HANDOFF-0073 §2): the verdict on one tool call, from `Facts`.

Purpose: the conductor (Opus through Hermes Agent) dispatches only through `kgme`. The fence
allows only what it fully understands and refuses the rest inside `~/Projects/KGME` (Cowork's
rulings on review cycles 1 and 2). Threat model (the cycle-2 ruling): the fence makes
accidental and casual writes by the conductor into KGME impossible and every dispatch
attributable; it is not a security boundary against a deliberately adversarial shell, which
only an OS-level sandbox gives. The rules:
- inside, the terminal runs one simple command, no operator, redirection, substitution,
  expansion or `cd`: the brain's own `kgme …` (never `approve`, `merge`, `skills install`,
  `fence install` or `fence upgrade-wrapper`, Michou's own acts), or
  `git status|log|diff|show` bare, no options and no paths; it runs rewritten, by the
  absolute path install.sh pinned in `~/.hermes/hooks/kgme-fence.paths`, under a clean
  environment whose `PATH` is the pinned programs' folders then the system's, never
  Hermes's inherited `PATH` (AUDIT-0178 F10), through Hermes's `modify` directive
  (`agent/shell_hooks.py:651-653`, merged at `hermes_cli/plugins.py:1162-1166`), because the
  terminal re-exports the session's variables (`tools/environments/base_session_env.py:198-242`);
- a terminal call is inside when Hermes's process directory is, when it has no absolute
  `workdir` (the session directory never reaches the hook, `tools/terminal_tool.py:256`), when
  the `workdir` is, or, outside, when its text read after quote removal and case-folding
  (`flat`) changes directory or names the root, when it does not lex, when it expands a
  variable, a substitution or a brace, or when it names a path that resolves inside;
- the tool's name is normalised first (`normalise`, HANDOFF-0079 §2.2), and refusals quote it
  as sent; a code tool (`runs_code`: `CODE_TOOLS`, every `mcp__<server>__<tool>`, a scripted
  `cronjob_manage`, and any tool on no list) is refused while the base is inside the root or
  unknown; a plain tool (`PLAIN_TOOLS`) goes through `judge_other`;
- the regime (HANDOFF-0079 §2.4, `outside_regime`): only when the plugin sent both the
  session's base and the terminal's live directory, and both are outside the root, do the
  outside rules apply, and there only the path rules hold: a code tool runs and a terminal call
  runs as sent unless Hermes's process directory is inside, a string names the root, a word
  whose basename is `kgme` makes it a KGME call, or a path resolves inside (`why_outside`,
  `why_code_outside`). The terminal starts in its absolute `workdir`, else in `live_cwd`;
  literal `cd` and `pushd` targets are followed (`directories`), and every word is resolved
  against every directory the command passes through. A terminal call caught so is judged by
  the inside rules (`judge_strict`); a code tool is refused. Words come from one tokeniser
  (`tokens`), and a word is a path by its shape (`path_token`). Everything else is the inside
  regime, today's rules;
- in both regimes a write to the fence's own files (`~/.hermes/hooks/kgme-fence`, its paths
  file, any `plugins/kgme-fence/`) and `hermes … plugins disable kgme-fence` are refused
  (`own_problem`, W1 F10);
- `write_file` and `patch` write inside only under
  `<checkout>/docs/handoff|adr|readers/` and `<checkout>/docs/STATUS.md`; a relative target
  resolves against `live_cwd` when the plugin sent it and is refused otherwise; Delete and Move
  are judged on the entry itself;
- any other tool naming a path inside the root must be a read tool (`READ_TOOLS`).
Inputs: a `Call` and the `Facts` the effects read (`kgme.hermes_fence.read_facts`), every path
in them canonical (symlinks resolved, components spelt as on disk).
Outputs: `Verdict`s. Side effects: none; everything here is pure.
"""

import posixpath
import re
import shlex
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from kgme.hermes_fence_parse import (
    ASSIGNMENT,
    DIRECTORY_CHANGE,
    PINNED,
    Call,
    Target,
    absolute_texts,
    flat,
    home_texts,
    lex,
    path_like,
    simple_problem,
    strings,
    terminal_base,
    terminal_texts,
    write_targets,
)

ENV = "/usr/bin/env"
TERMINAL_TOOLS = ("terminal",)
WRITE_TOOLS = ("write_file", "patch")
# Tools that run code (HANDOFF-0079 §2.3; AUDIT-0186 (c)), and every `mcp__<server>__<tool>`
# (`MCP_PREFIX`); any tool on no list is presumed to run code as well (`runs_code`).
CODE_TOOLS = ("execute_code", "process_manage", "browser_exec", "browser_cdp", "computer_use",
              "manage_catalog")  # fmt: skip
# A code tool only with a non-empty `script` or a true `no_agent`
# (`~/.hermes/hermes-agent/tools/cronjob_tools.py:674-684`); else a plain tool.
CRONJOB = "cronjob_manage"
# Tools that only read; any tool not named here that names a path in the repo is refused.
READ_TOOLS = ("read_file", "search_files", "skill_view", "skills_list")
# Tools that run no code: AUDIT-0186 (c)'s list (`toolsets.py:11-36`, `:72-151`), then the six
# HANDOFF-0079 §2.3 adds (`connectors__*` is `CONNECTOR_PREFIX`). Judged by `judge_other`,
# except the write and read tools, which keep their own rules.
PLAIN_TOOLS = (
    "web_search", "web_extract", "x_search", "read_file", "search_files", "write_file", "patch",
    "vision_analyze", "video_analyze", "image_generate", "video_generate", "xai_video_edit",
    "xai_video_extend", "skills_list", "skill_view", "text_to_speech", "todo_list", "memory",
    "session_search", "clarify", "kanban_show", "kanban_list", "kanban_complete", "kanban_block",
    "kanban_request_review", "kanban_request_changes", "kanban_heartbeat", "kanban_comment",
    "kanban_link", "kanban_unblock", "kanban_attach", "kanban_attach_url", "kanban_attachments",
    "browser_dialog", "browser_vault", "read_terminal", "close_terminal", "desktop_preview",
    "drive_preview", "annotate_preview", "read_window_below", "focus_pane", "react_to_message",
    "gui_tour", "show_tip", "set_theme", "setup_beat", "tool_search", "tool_describe",
    "delegate_task", "kanban_create", "manage_connections", "skill_manage", "desktop_project",
)  # fmt: skip
CONNECTOR_PREFIX = "connectors__"
# The OAuth wire prefix, stripped once when the rest holds no `__`
# (`agent/anthropic_adapter.py:548-556`); `mcp__<server>__<tool>` stays as sent.
MCP_PREFIX = "mcp__"
# Hermes maps these before the hook (`agent/transports/anthropic.py:12-23`); the fence maps
# them again, as defence in depth (HANDOFF-0079 §2.2).
ALIASES = {
    "chat_history_lookup": "session_search",  # OAuth alias, agent/anthropic_adapter.py:327
    "context_notes": "memory",  # OAuth alias, agent/anthropic_adapter.py:327
    "todo": "todo_list",  # ~/.hermes/hermes-agent/tools/todo_tool.py:287
    "cronjob": "cronjob_manage",  # model_tools.py:636-639
    "process": "process_manage",  # model_tools.py:636-639
    "tour": "gui_tour",  # model_tools.py:636-639
    "tip": "show_tip",  # model_tools.py:636-639
}
GIT_READS = ("status", "log", "diff", "show")
SYSTEM_PATH = ("/usr/bin", "/bin", "/usr/sbin", "/sbin")
KGME_REFUSED = {
    "approve": "`kgme approve` is Michou's approval, never the conductor's",
    "merge": "`kgme merge` lands on main, which is Michou's approval",
    "skills install": "`kgme skills install` is Michou's command",
    "fence install": "`kgme fence install` is Michou's command (HANDOFF-0079 §4)",
    "fence upgrade-wrapper": "`kgme fence upgrade-wrapper` is Michou's command (HANDOFF-0079)",
}
# What a rewritten command keeps of Hermes's own environment; HOME is the real home and PATH
# is built from the pinned programs (`child_path`), never inherited.
CLEAN_ENV = ("USER", "LOGNAME", "SHELL", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE", "TERM",
             "SSH_AUTH_SOCK", "KGME_CONDUCTOR")  # fmt: skip
GIT_ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
UV_ENV = {"UV_NO_CONFIG": "1"}
WRITABLE_DIRS = ("handoff", "adr", "readers")
ROOT_NAME = "projects/kgme"
# The policy's one tokeniser (HANDOFF-0079 §2.4): words split on whitespace and these.
SEPARATORS = re.compile(r"[\s\"'`(),;=<>|&]+")
# Where a shell command may start another simple command, read after quote removal.
SEGMENT = re.compile(r"[;&|()\n\r`]|\$\(")
QUOTES = re.compile(r"['\"\\]")
DIRECTORY_WORDS = ("cd", "pushd")
# How many directories one command may pass through before the fence stops following them and
# judges the call by the inside rules; every relative target joins every directory so far.
MAX_DIRS = 64
KGME_WORD = "kgme"
# Programs that only read or print, and change no file, unless redirected (`>`) or `find` is
# given one of `FIND_WRITES`; a simple command run by any other program may write.
READ_PROGRAMS = ("ls", "cat", "head", "tail", "less", "more", "stat", "file", "wc", "du", "df",
                 "find", "grep", "rg", "tree", "pwd", "echo", "printf", "cd", "pushd", "popd",
                 "readlink", "realpath", "which", "type", "diff", "shasum", "md5", "test",
                 "true", "false")  # fmt: skip
FIND_WRITES = ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0",
               "-fprintf", "-fls")  # fmt: skip
# Under a home's `.hermes`, the folders that hold the fence's own files, as path shapes after
# an optional `profiles/<profile>` (W1 F10; the cycle-4 ruling on ancestors).
HERMES = ".hermes"
PROFILES = "profiles"
# The fence's own files (W1 F10), read on flattened text and on canonical paths (`own_file`).
OWN_TEXT = re.compile(r"(?:hooks|plugins)/kgme-fence")
OWN_PARENTS = ("hooks", "plugins")
OWN_NAME = "kgme-fence"
# `hermes … plugins disable kgme-fence` and its siblings, read on flattened text.
DISABLE = re.compile(
    r"\bhermes\b.*\bplugins?\b.*\b(?:disable|remove|uninstall|rm)\b.*kgme-fence", re.DOTALL
)


@dataclass(frozen=True)
class Verdict:
    """Allow or block, and why; `args`, when set, are the call's arguments as rewritten."""

    allow: bool
    reason: str = ""
    args: Mapping | None = None


ALLOW = Verdict(True)


@dataclass(frozen=True)
class Facts:
    """What the effects read, so the policy reads nothing: the root, the homes `~` may mean
    (the real one first), every path text resolved (glob matches included), every Delete and
    Move entry with its final component kept, the brain and its trusted `kgme`, the pinned
    programs (every name of `PINNED`), the clean env, and the session's base and live
    directory when the plugin sent them (HANDOFF-0079 §2.1; None when unknown), which decide the
    regime (`outside_regime`), and why the paths file failed, when it did (`unpinned`,
    HANDOFF-0079 §2.5: then no program is pinned and only KGME calls are refused). Every path
    is canonical."""

    root: Path
    homes: tuple[str, ...]
    resolved: Mapping[str, tuple[Path, ...]]
    entries: Mapping[str, Path]
    trusted_kgme: Path
    brain: Path
    programs: Mapping[str, str]
    env: Mapping[str, str]
    base: str | None = None
    live_cwd: str | None = None
    unpinned: str | None = None


def block(reason: str) -> Verdict:
    """Pure: a refusal, its reason prefixed so Hermes's transcript names the fence."""
    return Verdict(False, f"kgme-fence: {reason}")


def within(path: Path, root: Path) -> bool:
    """Pure: `path` is `root` or under it (both canonical)."""
    return path == root or root in path.parents


def child_path(programs: Mapping[str, str]) -> str:
    """Pure: the `PATH` a rewritten command runs under: the pinned programs' folders in
    `PINNED` order, then `SYSTEM_PATH`, each once; every entry absolute by construction."""
    folders = [programs[name].rsplit("/", 1)[0] or "/" for name in PINNED if name in programs]
    return ":".join(dict.fromkeys([*folders, *SYSTEM_PATH]))


def clean_env(environ: Mapping[str, str], home: str, programs: Mapping[str, str]) -> dict[str, str]:
    """Pure: the environment a rewritten command runs under: the real home, the child `PATH`
    from the pinned programs, and the few variables of Hermes's own environment a program
    needs (`CLEAN_ENV`)."""
    kept = {k: environ[k] for k in CLEAN_ENV if k in environ}
    return {"HOME": home, "PATH": child_path(programs), **kept}


def normalise(name: str) -> str:
    """Pure: the name the fence judges a tool by: one `mcp__` prefix stripped when the rest
    holds no `__`, then an alias mapped to its target (`ALIASES`); `mcp__<server>__<tool>` and
    `connectors__<connector>__<tool>` stay as sent."""
    rest = name.removeprefix(MCP_PREFIX)
    bare = rest if rest != name and rest and "__" not in rest else name
    return ALIASES.get(bare, bare)


def tokens(text: str) -> list[str]:
    """Pure: the policy's one tokeniser (HANDOFF-0079 §2.4): the text split on whitespace and
    ``"'`(),;=<>|&``, empty words dropped."""
    return [t for t in SEPARATORS.split(text) if t]


def path_token(token: str) -> bool:
    """Pure: a token is a path when it starts with `/`, `~/`, `./` or `../`, or holds a `/`
    and no `://`."""
    return token.startswith(("/", "~/", "./", "../")) or ("/" in token and "://" not in token)


def dequote(text: str) -> str:
    """Pure: the text with every quote and backslash removed, case kept (`flat` folds it)."""
    return QUOTES.sub("", text)


def anchored(text: str, start: str | None, homes: tuple[str, ...]) -> list[str] | None:
    """Pure: the absolute texts a path may name: absolute as is, `~` under every home, else
    joined to `start` (the live directory); None when it is relative and `start` is unknown,
    or `~user`."""
    found = absolute_texts(text, homes)
    if found is not None or start is None or text.startswith("~"):
        return found
    return [f"{start.rstrip('/')}/{text}"]


def kgme_word(text: str) -> bool:
    """Pure: a word of the text, before or after quote removal, has the basename `kgme` in any
    case (W1 F8). It over-reads, any word and not only a command word, since `bash -c 'kgme …'`
    and `subprocess.run(['kgme', …])` run it too; that only ever adds a refusal."""
    words = tokens(text) + tokens(dequote(text))
    return any(w.rstrip("/").rsplit("/", 1)[-1].casefold() == KGME_WORD for w in words)


def terminal_start(call: Call) -> str | None:
    """Pure: where a terminal call starts in the outside regime: its absolute `workdir`, else,
    with no `workdir`, Hermes's live directory; None when the `workdir` is not absolute or the
    live directory is unknown."""
    if call.args.get("workdir") in (None, ""):
        return call.live_cwd
    return terminal_base(call.args)


def directories(command: str, start: str, homes: tuple[str, ...]) -> list[str]:
    """Pure: every directory one terminal command may pass through, `start` first: each
    literal `cd` or `pushd` target, read after quote removal, followed as the shell's logical
    `cd` follows it (`..` lexically); with no target, every home. The shell's own directory is
    not tracked: a relative target joins every directory found so far, so a `popd`, a subshell
    or a `cd` that fails cannot move the reading away from where the shell is (AUDIT-0284 F7),
    and `-` is every directory so far. A target is the next word in its simple command that is
    not an option. The list stops growing at `MAX_DIRS`, where the caller judges the call by
    the inside rules. It over-reads, which only ever adds a refusal."""
    found = [start]
    for segment in SEGMENT.split(dequote(command)):
        words = tokens(segment)
        for i, word in enumerate(words):
            if word.casefold() not in DIRECTORY_WORDS:
                continue
            target = next((w for w in words[i + 1 :] if w == "-" or not w.startswith("-")), None)
            if target is None:
                options = list(homes)
            elif target == "-":
                options = []
            elif target == "~" or target.startswith("~/"):
                options = home_texts(target, homes)
            elif target.startswith("/"):
                options = [target]
            else:
                options = [f"{d.rstrip('/')}/{target}" for d in found]
            found = list(dict.fromkeys([*found, *(posixpath.normpath(o) for o in options)]))
            if len(found) >= MAX_DIRS:
                return found[:MAX_DIRS]
    return found


def reads_only(segment: str) -> bool:
    """Pure: one simple command (quotes removed) only reads or prints: its program, the first
    word that is not an assignment, is on `READ_PROGRAMS`, it has no `>` and no `find` action
    that writes. An empty segment reads only."""
    words = segment.split()
    program = next((w for w in words if not ASSIGNMENT.match(w)), None)
    if program is None:
        return True
    if ">" in segment or any(w.casefold() in FIND_WRITES for w in words):
        return False
    return program.rsplit("/", 1)[-1].casefold() in READ_PROGRAMS


def write_texts(command: str, start: str | None, homes: tuple[str, ...]) -> list[str]:
    """Pure: the absolute texts the words of a terminal command's writing simple commands may
    name (every simple command not `reads_only`): each word after quote removal, absolute as
    is, `~` under every home, any other joined to every directory the command passes through
    when `start` is known. A `cd` target is not among them, so `cd ~` alone writes nothing."""
    dirs = directories(command, start, homes) if start is not None else []
    texts: list[str] = []
    for segment in SEGMENT.split(dequote(command)):
        if reads_only(segment):
            continue
        for word in tokens(segment):
            if word.startswith("/"):
                texts.append(word)
            elif word == "~" or word.startswith("~/"):
                texts += home_texts(word, homes)
            else:
                texts += [f"{d.rstrip('/')}/{word}" for d in dirs]
    return list(dict.fromkeys(texts))


def outside_texts(command: str, start: str, homes: tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Pure: the directories an outside terminal command passes through, and every absolute
    text its words may name: each word, before and after quote removal, absolute as is, `~`
    under every home, any other joined to every directory."""
    dirs = directories(command, start, homes)
    texts: list[str] = []
    for word in dict.fromkeys(tokens(command) + tokens(dequote(command))):
        if word.startswith("/"):
            texts.append(word)
        elif word == "~" or word.startswith("~/"):
            texts += home_texts(word, homes)
        else:
            texts += [f"{d.rstrip('/')}/{word}" for d in dirs]
    return dirs, list(dict.fromkeys(texts))


def code_texts(args: Mapping, start: str | None, homes: tuple[str, ...]) -> list[str]:
    """Pure: the absolute texts a code tool's path tokens may name, relative ones joined to
    `start`."""
    found = (anchored(t, start, homes) for s in strings(args) for t in tokens(s) if path_token(t))
    return list(dict.fromkeys(text for texts in found for text in texts or []))


def runs_code(name: str, args: Mapping) -> bool:
    """Pure: the tool, by its normalised name, runs code: on `CODE_TOOLS`, any
    `mcp__<server>__<tool>`, a `cronjob_manage` with a non-empty `script` or a true
    `no_agent`, or any tool on no list. The terminal, write and read tools have their own
    rules and are not code tools here."""
    if name in CODE_TOOLS or name.startswith(MCP_PREFIX):
        return True
    if name == CRONJOB:
        return bool(args.get("script")) or bool(args.get("no_agent"))
    known = (*TERMINAL_TOOLS, *WRITE_TOOLS, *READ_TOOLS, *PLAIN_TOOLS)
    return not (name in known or name.startswith(CONNECTOR_PREFIX))


def wanted(call: Call, homes: tuple[str, ...]) -> tuple[set[str], set[str]]:
    """Pure: the absolute path texts the policy will look up for this call, by its normalised
    name: those to resolve fully, and the Delete and Move entries."""
    call = replace(call, name=normalise(call.name))
    texts: set[str] = set()
    entries: set[str] = set()
    if call.process_dir:
        texts.add(call.process_dir)
    if call.name in TERMINAL_TOOLS:
        base = terminal_base(call.args)
        if base:
            texts.add(base)
        command = str(call.args.get("command", ""))
        words = lex(command)
        if not isinstance(words, str):
            texts.update(terminal_texts(words, base, homes))
        start = terminal_start(call)
        if start is not None:
            for found in outside_texts(command, start, homes):
                texts.update(found)
        texts.update(write_texts(command, start, homes))
    elif call.name in WRITE_TOOLS:
        targets = write_targets(call.name, call.args)
        for target in targets if isinstance(targets, list) else []:
            found = anchored(target.text, call.live_cwd, homes) or []
            (entries if target.entry else texts).update(found)
    elif call.name not in READ_TOOLS:
        for text in filter(path_like, strings(call.args)):
            texts.update(anchored(text, call.live_cwd, homes) or [])
        if runs_code(call.name, call.args):
            texts.update(code_texts(call.args, call.live_cwd, homes))
    return texts, entries


def lands_inside(text: str, facts: Facts) -> bool:
    """Pure: the text resolves inside the root; a text nobody resolved counts as inside."""
    paths = facts.resolved.get(text)
    return paths is None or any(within(p, facts.root) for p in paths)


def names_root(text: str, facts: Facts) -> bool:
    """Pure: the flattened text names the root outright, in any case."""
    return ROOT_NAME in text or flat(str(facts.root)) in text


def outside_regime(facts: Facts) -> bool:
    """Pure: the outside regime (HANDOFF-0079 §2.4): the session's base and the live directory
    both known and both outside the root; either inside, or either unknown, is the inside
    regime (W1 F1)."""
    known = (facts.base, facts.live_cwd)
    return all(p is not None and not within(Path(p), facts.root) for p in known)


def own_file(path: Path) -> bool:
    """Pure: the path is one of the fence's own files: under a `hooks` folder, a name starting
    `kgme-fence` (the hook script and its paths file), or anything in a `plugins/kgme-fence`."""
    parts = [p.casefold() for p in path.parts]
    pairs = zip(parts[:-1], parts[1:], strict=True)
    return any(a in OWN_PARENTS and b.startswith(OWN_NAME) for a, b in pairs)


def holds_own(path: Path, homes: tuple[str, ...]) -> bool:
    """Pure: removing or replacing the path would take the fence's own files with it: it is a
    home or above one, or under a home's `.hermes` it is `.hermes` itself, its `hooks` or
    `plugins` folder, `profiles`, a profile folder, or a profile's `hooks` or `plugins`
    folder. The filesystem root alone is left out, since BSD `rm` refuses it and code splits
    on `"/"` everywhere."""
    if path == Path(path.anchor):
        return False
    for home in map(Path, homes):
        if within(home, path):
            return True
        hermes = home / HERMES
        if within(path, hermes):
            rest = [p.casefold() for p in path.relative_to(hermes).parts]
            if rest[:1] == [PROFILES]:
                rest = rest[2:]
            if not rest or (len(rest) == 1 and rest[0] in OWN_PARENTS):
                return True
    return False


def own_holders(call: Call, facts: Facts) -> list[Path]:
    """Pure: the canonical paths a call may remove or replace whole: a terminal command's
    writing words (`write_texts`), a code tool's path tokens and one-word path strings, and a
    patch's Delete and Move entries. A plain tool removes nothing and is not read."""
    if call.name in WRITE_TOOLS:
        return list(facts.entries.values())
    if call.name in TERMINAL_TOOLS:
        command = str(call.args.get("command", ""))
        texts = write_texts(command, terminal_start(call), facts.homes)
    elif runs_code(call.name, call.args):
        texts = code_texts(call.args, call.live_cwd, facts.homes)
        for text in filter(path_like, strings(call.args)):
            texts += anchored(text, call.live_cwd, facts.homes) or []
    else:
        return []
    return [p for t in texts for p in facts.resolved.get(t, ())]


def own_problem(call: Call, facts: Facts) -> str | None:
    """Pure: why the call reaches the fence's own files or turns its plugin off, in either
    regime (W1 F10), or None. A terminal or code tool is read in full, any other tool by its
    write targets or its one-word path strings; every path the call names is also checked
    canonical, so a symlink to the fence's folder is the fence's folder. A call that may
    remove or replace a folder holding the fence's files (`holds_own`: `rm -rf ~`,
    `rm -rf ~/.hermes/plugins`) is refused too, while reading one (`ls ~`) is not."""
    if any(holds_own(p, facts.homes) for p in own_holders(call, facts)):
        return ("it may remove or replace a folder that holds the fence's own files (a home, "
                "~/.hermes, its hooks, plugins or profiles); that is Michou's to do")  # fmt: skip
    if call.name in WRITE_TOOLS:
        targets = write_targets(call.name, call.args)
        scanned = [t.text for t in targets] if isinstance(targets, list) else []
    elif call.name in TERMINAL_TOOLS or runs_code(call.name, call.args):
        scanned = strings(call.args)
        if any(DISABLE.search(flat(s)) for s in scanned):
            return "turning the kgme-fence plugin off is Michou's act, never an agent's"
    else:
        scanned = [s for s in strings(call.args) if path_like(s)]
    named = [p for t, ps in facts.resolved.items() if t != call.process_dir for p in ps]
    if any(OWN_TEXT.search(flat(s)) for s in scanned) or any(
        own_file(p) for p in (*named, *facts.entries.values())
    ):
        return ("the fence's own files (~/.hermes/hooks/kgme-fence, its paths file, "
                "plugins/kgme-fence/) are Michou's to change")  # fmt: skip
    return None


def why_outside(call: Call, facts: Facts) -> str | None:
    """Pure: in the outside regime, why a terminal call is judged by the inside rules, or None
    when it runs as sent."""
    command = str(call.args.get("command", ""))
    if call.process_dir and lands_inside(call.process_dir, facts):
        return "Hermes was started inside ~/Projects/KGME"
    start = terminal_start(call)
    if start is None:
        return "its `workdir` is not absolute, so where it runs is uncertain"
    if lands_inside(start, facts):
        return "its directory is inside ~/Projects/KGME"
    if names_root(flat(command), facts):
        return "it names ~/Projects/KGME (read after quote removal, in any case)"
    dirs, texts = outside_texts(command, start, facts.homes)
    if len(dirs) >= MAX_DIRS:
        return f"it changes directory more often than the fence follows ({MAX_DIRS} folders)"
    if any(lands_inside(d, facts) for d in dirs):
        return "a literal cd or pushd in it lands inside ~/Projects/KGME"
    if kgme_word(command):
        return "it names a program called kgme, so it is a KGME call"
    if any(lands_inside(t, facts) for t in texts):
        return "it names a path inside ~/Projects/KGME"
    return None


def why_code_outside(call: Call, facts: Facts) -> str | None:
    """Pure: in the outside regime, why a code tool is refused, or None when it runs."""
    if call.process_dir and lands_inside(call.process_dir, facts):
        return "Hermes was started inside ~/Projects/KGME"
    texts = strings(call.args)
    if any(names_root(flat(s), facts) for s in texts):
        return "it names ~/Projects/KGME (read after quote removal, in any case)"
    if any(kgme_word(s) for s in texts):
        return "it names a program called kgme, so it is a KGME call"
    if any(lands_inside(t, facts) for t in code_texts(call.args, call.live_cwd, facts.homes)):
        return "it names a path inside ~/Projects/KGME"
    return None


def why_inside(call: Call, facts: Facts) -> str | None:
    """Pure: why a terminal call counts as inside the root, or None when it is outside."""
    command = str(call.args.get("command", ""))
    base = terminal_base(call.args)
    if call.process_dir and lands_inside(call.process_dir, facts):
        return "Hermes was started inside ~/Projects/KGME"
    if base is None:
        return ("it has no absolute `workdir`; Hermes's session directory never reaches the "
                "hook, so it may run inside ~/Projects/KGME")  # fmt: skip
    if lands_inside(base, facts):
        return "its `workdir` is inside ~/Projects/KGME"
    text = flat(command)
    if DIRECTORY_CHANGE.search(text):
        return "it changes directory (read after quote removal), so its paths have no known base"
    if names_root(text, facts):
        return "it names ~/Projects/KGME (read after quote removal, in any case)"
    words = lex(command)
    if isinstance(words, str):
        return f"it does not lex ({words}), so where it acts is uncertain"
    if any(w.expands or "{" in w.marks for w in words):
        return "it expands a variable, a substitution or a brace the fence cannot see"
    if any(lands_inside(t, facts) for t in terminal_texts(words, base, facts.homes)):
        return "it names a path inside ~/Projects/KGME"
    return None


def kgme_plan(argv: list[str], facts: Facts) -> tuple[list[str], dict] | str | None:
    """Pure: when `argv` dispatches, the argv that runs the brain's own `kgme` and its extra
    env, or why it is refused; None when it is not a dispatch."""
    name, trusted = argv[0], str(facts.trusted_kgme)
    if name == "kgme":
        plan, rest, extra = [trusted], argv[1:], {}
    elif name.startswith("/") and facts.resolved.get(name, (None,))[0] == facts.trusted_kgme:
        plan, rest, extra = [trusted], argv[1:], {}
    elif name == "uv":
        project = argv[4] if len(argv) > 4 else ""
        brain = facts.resolved.get(project, (None,))[0] if project.startswith("/") else None
        if (
            argv[1:4] != ["run", "--frozen", "--project"]
            or argv[5:6] != ["kgme"]
            or (brain != facts.brain)
        ):
            return (
                f"dispatch through uv is exactly `uv run --frozen --project {facts.brain} kgme …`"
            )
        plan = [facts.programs["uv"], "run", "--frozen", "--project", str(facts.brain), "kgme"]
        rest, extra = argv[6:], UV_ENV
    elif name.rsplit("/", 1)[-1] == "kgme":
        return f"only the brain's own kgme dispatches ({trusted}, or `kgme`); not {name}"
    else:
        return None
    sub = next((a for a in rest if not a.startswith("-")), "")
    for key, reason in KGME_REFUSED.items():
        head, _, action = key.partition(" ")
        if sub == head and (not action or action in rest):
            return reason
    return plan + rest, extra


def command_plan(argv: list[str], facts: Facts) -> tuple[list[str], dict] | str:
    """Pure: the argv and extra env one simple command runs as, or why it is refused."""
    name = argv[0]
    if ASSIGNMENT.match(name):
        return f"a leading variable assignment (`{name}`) is refused"
    if name == "cd":
        return "`cd` is refused; name the folder as the terminal's absolute `workdir`"
    dispatch = kgme_plan(argv, facts)
    if dispatch is not None:
        return dispatch
    if name != "git":
        return (f"`{name}` is not one the conductor runs in ~/Projects/KGME: it runs kgme … and "
                "bare git status|log|diff|show; read files with read_file")  # fmt: skip
    if len(argv) != 2 or argv[1] not in GIT_READS:
        return ("git here is bare git status, log, diff or show, no options and no paths; "
                "a richer view is a read-only kgme subcommand; Michou runs git writes")  # fmt: skip
    return [facts.programs["git"], argv[1]], GIT_ENV


def judge_strict(call: Call, facts: Facts, why: str) -> Verdict:
    """Pure: an inside terminal call: one simple allowlisted command, rewritten to run by
    absolute path under a clean environment."""
    words = lex(str(call.args.get("command", "")))
    problem = words if isinstance(words, str) else simple_problem(words)
    if problem:
        return block(f"{problem} ({why})")
    argv = [home_texts(w.text, facts.homes)[0] if w.tilde else w.text for w in words]
    plan = command_plan(argv, facts)
    if isinstance(plan, str):
        return block(f"{plan} ({why})")
    program_argv, extra = plan
    env = {**facts.env, **extra}
    command = shlex.join([ENV, "-i", *(f"{k}={v}" for k, v in env.items()), *program_argv])
    return Verdict(True, "", {**call.args, "command": command})


def kgme_call(call: Call, facts: Facts, outside: bool = False) -> str | None:
    """Pure: why a terminal call is a KGME call, judged by the inside rules and so rewritten
    with the pinned programs, in the outside regime when `outside`; None for any other call."""
    if call.name not in TERMINAL_TOOLS or not isinstance(call.args.get("command"), str):
        return None
    return why_outside(call, facts) if outside else why_inside(call, facts)


def judge_terminal(call: Call, facts: Facts, outside: bool = False) -> Verdict:
    """Pure: the terminal rule, in the outside regime when `outside`."""
    if not isinstance(call.args.get("command"), str):
        return block("the terminal call names no command")
    why = kgme_call(call, facts, outside)
    return ALLOW if why is None else judge_strict(call, facts, why)


def writable(path: Path, root: Path) -> bool:
    """Pure: a path the conductor may write as architect: `<checkout>/docs/handoff|adr|readers/…`
    or `<checkout>/docs/STATUS.md`, `<checkout>` one folder under the root."""
    parts = path.relative_to(root).parts
    if len(parts) < 3 or parts[1] != "docs":
        return False
    return parts[2:] == ("STATUS.md",) or (len(parts) >= 4 and parts[2] in WRITABLE_DIRS)


def target_paths(target: Target, text: str, facts: Facts) -> tuple[Path | None, ...]:
    """Pure: where a write lands: the entry itself for Delete and Move, else the text resolved;
    None when nobody resolved it."""
    if target.entry:
        return (facts.entries.get(text),)
    return tuple(facts.resolved.get(text) or (None,))


def judge_write(call: Call, facts: Facts) -> Verdict:
    """Pure: `write_file` and `patch`: every target absolute, or relative to the live
    directory when the plugin sent it, and inside only the architect's."""
    targets = write_targets(call.name, call.args)
    if isinstance(targets, str):
        return block(targets)
    if not targets:
        return block(f"{call.name} names no path the fence can check")
    for target in targets:
        texts = anchored(target.text, call.live_cwd, facts.homes)
        if texts is None:
            return block(f"{call.name} needs an absolute path: `{target.text}` would resolve "
                         "against the session directory, which never reaches the hook")  # fmt: skip
        for path in (p for text in texts for p in target_paths(target, text, facts)):
            if path is None:
                return block(f"{call.name}: `{target.text}` was not resolved; refusing")
            if within(path, facts.root) and not writable(path, facts.root):
                return block(f"{call.name} may write in the repo only under docs/handoff/, "
                             f"docs/adr/, docs/readers/, docs/STATUS.md; not {path}")  # fmt: skip
    return ALLOW


def judge_other(call: Call, facts: Facts, outside: bool = False) -> Verdict:
    """Pure: a plain tool: refused when it names a path inside the root, or a relative path
    whose base is unknown (in the outside regime it resolves against the live directory)."""
    start = call.live_cwd if outside else None
    for text in filter(path_like, strings(call.args)):
        texts = anchored(text, start, facts.homes)
        if texts is None:
            return block(f"`{call.name}` names a relative path (`{text[:80]}`) whose base the "
                         "fence cannot see; use an absolute path")  # fmt: skip
        if any(lands_inside(t, facts) for t in texts):
            return block(f"`{call.name}` names a path in ~/Projects/KGME and is not a read tool")
    return ALLOW


def judge_named(call: Call, facts: Facts, sent: str) -> Verdict:
    """Pure: the verdict on one tool call by its normalised name, `sent` the name as sent: a
    read tool passes, the fence's own files are refused in both regimes, then the regime's
    rules. With the paths file failed (`facts.unpinned`), a KGME call is refused naming it,
    and every other call is judged as usual (HANDOFF-0079 §2.5)."""
    if call.name in READ_TOOLS:
        return ALLOW
    own = own_problem(call, facts)
    if own:
        return block(f"`{sent}`: {own}")
    outside = outside_regime(facts)
    why = kgme_call(call, facts, outside) if facts.unpinned else None
    if why:
        return block(f"{facts.unpinned}; refusing this KGME call ({why})")
    if call.name in TERMINAL_TOOLS:
        return judge_terminal(call, facts, outside)
    if call.name in WRITE_TOOLS:
        return judge_write(call, facts)
    if runs_code(call.name, call.args):
        why = why_code_outside(call, facts) if outside else None
        if outside and why is None:
            return ALLOW
        where = why or "the session's base is inside ~/Projects/KGME or unknown"
        return block(f"`{sent}` runs code (or is on no list, so is presumed to) where {where}; "
                     "dispatch through kgme")  # fmt: skip
    return judge_other(call, facts, outside)


def judge(call: Call, facts: Facts) -> Verdict:
    """Pure: the verdict on one tool call, judged by its normalised name; a refusal quotes the
    name as sent."""
    sent, name = call.name, normalise(call.name)
    verdict = judge_named(replace(call, name=name), facts, sent)
    if verdict.allow or name == sent or f"`{sent}`" in verdict.reason:
        return verdict
    return Verdict(False, f"{verdict.reason} (sent as `{sent}`)")
