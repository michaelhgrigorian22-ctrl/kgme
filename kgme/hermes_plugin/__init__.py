"""The Hermes plugin `kgme-fence`: a thin wrapper of the fence hook command (HANDOFF-0079 §1).

Purpose: Hermes registers shell hooks per profile home, so Desktop chats ran unfenced, and a
shell hook's payload carries only the process directory. A plugin callback runs in a copy of
the session's context (`hermes_cli/plugins_dispatch.py:388`), so it can see the session's base.
This callback builds the shell hook's payload plus `base` and `live_cwd`, runs the existing hook
command, `<pwd home>/.hermes/hooks/kgme-fence --plugin`, and maps its answer. Policy, pinned
programs and the clean-environment rewrite stay in `kgme.hermes_fence`, under its tests.
Michou copies this folder into each profile's `plugins/kgme-fence/`; Hermes imports it there,
outside this repository, so it uses the standard library only, and Hermes's own modules
(`agent.runtime_cwd`, `hermes_constants`, `tools.terminal_tool`, `hermes_cli.plugins`) are
imported inside the callback, by name (`host`): they belong to the process that loads the
plugin, not to KGME, so no toolbox row or `uv.lock` pin can name them (ADR-020).
Inputs: the callback's keyword arguments (`tool_name`, `args`, `session_id`, `task_id`,
`tool_call_id`, `turn_id`, `api_request_id`, `conversation_id`, `middleware_trace`, ...).
Outputs: `None` to allow, `{"action": "modify", "args": ...}`, or `{"action": "block",
"message": ...}`. A failure of any kind is a block, never `None`.
Side effects: runs the hook command once per call, the payload on its stdin.
"""

import importlib
import json
import os
import pwd
import subprocess

HOOK_UNDER_HOME = (".hermes", "hooks", "kgme-fence")
HOOK_SHOWN = "/".join(HOOK_UNDER_HOME)
# `kgme.hermes_fence.FENCE_UNAVAILABLE`, repeated because the plugin cannot import `kgme`.
FENCE_UNAVAILABLE = 3
UNAVAILABLE = "kgme-fence: fence unavailable"
MAX_TIMEOUT = 10.0
MESSAGE_LIMIT = 400
# The kwargs the payload carries at the top level; the rest go under `extra`.
TOP_LEVEL = ("tool_name", "args", "session_id")


def register(ctx) -> None:
    """Effect: registers the one callback (`provides_hooks: [pre_tool_call]`)."""
    ctx.register_hook("pre_tool_call", on_pre_tool_call)


def block(message: str) -> dict:
    """Pure: a block, its message prefixed and cut to `MESSAGE_LIMIT` characters."""
    if not message.startswith("kgme-fence:"):
        message = f"kgme-fence: {message}"
    return {"action": "block", "message": message[:MESSAGE_LIMIT]}


def json_safe(value: object) -> object:
    """Pure: `value` as JSON can carry it: bytes decoded, sets listed, anything else as text."""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, set | frozenset):
        return sorted(value, key=str)
    return str(value)


def cwd_key(kwargs: dict) -> str | None:
    """Pure: the key the session's recorded cwd is looked up by, `get_session_cwd(task_id)`
    (`~/.hermes/hermes-agent/tools/terminal_tool.py:1640`; a delegated child uses its own
    `task_id`). `None` for an empty or absent `task_id`; never `session_id`."""
    task_id = kwargs.get("task_id")
    return task_id if isinstance(task_id, str) and task_id else None


def host(name: str) -> object:
    """Effect: one of Hermes's own modules, imported at call time from the host process."""
    return importlib.import_module(name)


def text_or_none(value: object) -> str | None:
    """Pure: a non-empty path value as text, else `None`."""
    if isinstance(value, str | os.PathLike):
        text = os.fspath(value)
        return text if isinstance(text, str) and text else None
    return None


def read_base() -> str | None:
    """Effect (asks Hermes): the session's base, by tier: `scoped_session_cwd()`, else
    `scope_terminal_cwd()`, else `None`. A tier whose lookup raises gives `None`. Never
    `resolve_agent_cwd()` or `os.getcwd()`, whose fallback is the process directory
    (`agent/runtime_cwd.py:107-109`)."""
    try:
        runtime_cwd = host("agent.runtime_cwd")
    except Exception:  # noqa: BLE001 - unknown, so the fence's strict rules apply
        return None
    for tier in ("scoped_session_cwd", "scope_terminal_cwd"):
        try:
            value = text_or_none(getattr(runtime_cwd, tier)())
        except Exception:  # noqa: BLE001 - this tier is unknown
            value = None
        if value:
            return value
    return None


def read_live_cwd(kwargs: dict) -> str | None:
    """Effect (asks Hermes): the session's recorded cwd, where a terminal call with no `workdir`
    runs (`tools.terminal_tool.get_session_cwd`, `terminal_tool.py:285`); `None` when the key
    is empty or the lookup fails."""
    key = cwd_key(kwargs)
    if key is None:
        return None
    try:
        return text_or_none(host("tools.terminal_tool").get_session_cwd(key))
    except Exception:  # noqa: BLE001 - unknown
        return None


def read_profile() -> str | None:
    """Effect (asks Hermes): the profile home, or `None` when it cannot be read."""
    try:
        return str(host("hermes_constants").get_hermes_home())
    except Exception:  # noqa: BLE001 - the fence does not need it
        return None


def read_timeout() -> float:
    """Effect (asks Hermes, at call time): min(10 s, half of Hermes's callback timeout), so the
    hook ends before Hermes abandons the callback (`hermes_cli/plugins_dispatch.py:421-433`).
    10 s when the timeout cannot be read."""
    try:
        callback = float(host("hermes_cli.plugins")._resolve_hook_callback_timeout())
    except Exception:  # noqa: BLE001 - Hermes's default is 30 s
        return MAX_TIMEOUT
    if not callback > 0:
        return MAX_TIMEOUT
    return min(MAX_TIMEOUT, callback / 2)


def hook_path() -> str:
    """Effect: the hook command under the real home, from the password database, never
    `$HOME`, since Hermes may give a profile its own home (`hermes_constants.py:821-844`)."""
    return os.path.join(pwd.getpwuid(os.getuid()).pw_dir, *HOOK_UNDER_HOME)


def build_payload(kwargs: dict, base: str | None, live_cwd: str | None,
                  profile: str | None, cwd: str) -> str:  # fmt: skip
    """Pure: the shell hook's payload (`agent/shell_hooks.py:87-106`) plus `base` and
    `live_cwd`, as JSON."""
    payload = {
        "hook_event_name": "pre_tool_call",
        "tool_name": kwargs.get("tool_name"),
        "tool_input": kwargs.get("args"),
        "session_id": kwargs.get("session_id"),
        "cwd": cwd,
        "profile": profile,
        "extra": {key: value for key, value in kwargs.items() if key not in TOP_LEVEL},
        "base": base,
        "live_cwd": live_cwd,
    }
    return json.dumps(payload, default=json_safe)


def map_answer(code: int, stdout: str, stderr: str) -> dict | None:
    """Pure: the fence's answer as Hermes reads a callback's: exit 0 and empty stdout allows,
    exit 0 and a `modify` directive modifies, exit 2 blocks with stderr, and anything else is a
    block naming the failure."""
    if code == 0:
        if not stdout.strip():
            return None
        args = read_modify(stdout)
        if args is None:
            return block("the fence's stdout is not a modify directive; refusing")
        return {"action": "modify", "args": args}
    reason = stderr.strip()
    if code == 2:
        return block(reason or "the fence refused the call")
    if code == FENCE_UNAVAILABLE:
        if reason.startswith(UNAVAILABLE):
            return block(reason)
        return block(f"{UNAVAILABLE}: {reason}" if reason else f"{UNAVAILABLE}: exit {code}")
    cause = f": {reason}" if reason else ""
    return block(f"the fence failed (exit {code}){cause}; refusing")


def read_modify(stdout: str) -> dict | None:
    """Pure: the arguments of a `modify` directive on the fence's stdout, else `None`."""
    try:
        answer = json.loads(stdout)
    except ValueError:
        return None
    if not isinstance(answer, dict) or answer.get("action") != "modify":
        return None
    args = answer.get("args")
    return args if isinstance(args, dict) else None


def on_pre_tool_call(**kwargs) -> dict | None:
    """Effect: the callback. Builds the payload, runs the hook command with it on stdin, and
    maps the answer. Every failure (a timeout, a missing command, any exception) is a block."""
    try:
        payload = build_payload(kwargs, read_base(), read_live_cwd(kwargs), read_profile(),
                                os.getcwd())  # fmt: skip
        timeout = read_timeout()
        done = subprocess.run([hook_path(), "--plugin"], input=payload, capture_output=True,
                              text=True, timeout=timeout, check=False)  # fmt: skip
        return map_answer(done.returncode, done.stdout or "", done.stderr or "")
    except subprocess.TimeoutExpired:
        return block(f"the fence timed out after {timeout:g} s; refusing")
    except FileNotFoundError:
        return block(f"the fence command ~/{HOOK_SHOWN} is missing; refusing")
    except Exception as error:  # noqa: BLE001 - fail closed on anything
        return block(f"the plugin failed ({type(error).__name__}); refusing")
