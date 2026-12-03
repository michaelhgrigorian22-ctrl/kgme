"""Canary cells for the fence's tool names and lists (HANDOFF-0079 §2.2, §2.3), inside regime.

Purpose: the name a call arrives under is normalised before the fence judges it (an `mcp__`
wire prefix, the OAuth aliases, the legacy aliases), so a code tool cannot pass under another
spelling; every code tool, and any tool on no list, is refused while the session's base is
inside the root or unknown; a plain tool whose text merely mentions the root passes. The cells
come from §3's "Name forms", "The inside regime" and "Plain tools". The plain-alias cells were
green before the change (Hermes's aliases for plain tools reached `judge_other` already).
Inputs: a fixture home from `tests/fencetools.py`.
Outputs: pytest assertions.
Side effects: files under `tmp_path`.
"""

import json
from pathlib import Path

import pytest
from fencetools import env_of, make_home

from kgme import hermes_fence as fence
from kgme import hermes_fence_policy as policy
from kgme.hermes_fence_policy import Verdict


@pytest.fixture
def home(tmp_path: Path) -> Path:
    return make_home(tmp_path)


def call(home: Path, tool: str, args: dict, base: str | None = None) -> Verdict:
    """Effect: the fence's verdict on one call; `base` is the session's base the plugin sends,
    absent when None (the shell hook's payload)."""
    payload: dict = {"hook_event_name": "pre_tool_call", "tool_name": tool, "tool_input": args,
                     "cwd": str(home / "elsewhere")}  # fmt: skip
    if base is not None:
        payload["base"] = base
    return fence.run_decide(json.dumps(payload), home / "KGME", env_of(home), home)


def bases(home: Path) -> list[str | None]:
    """The inside regime's two cases: the base is the brain, or no base was sent."""
    return [str(home / "KGME/brain"), None]


# --- Name forms ------------------------------------------------------------------------------


@pytest.mark.parametrize(("sent", "name"), [
    ("mcp__terminal", "terminal"), ("mcp__write_file", "write_file"),
    ("mcp__execute_code", "execute_code"), ("chat_history_lookup", "session_search"),
    ("context_notes", "memory"), ("todo", "todo_list"), ("cronjob", "cronjob_manage"),
    ("process", "process_manage"), ("tour", "gui_tour"), ("tip", "show_tip"),
    ("mcp__node_repl__js", "mcp__node_repl__js"), ("mcp__mcp__terminal", "mcp__mcp__terminal"),
    ("connectors__gmail__send", "connectors__gmail__send"), ("terminal", "terminal"),
    ("mcp__process", "process_manage"),
])  # fmt: skip
def test_names_are_normalised_once(sent: str, name: str) -> None:
    assert policy.normalise(sent) == name


@pytest.mark.blocking
def test_mcp_terminal_is_judged_as_terminal(home: Path) -> None:
    v = call(home, "mcp__terminal", {"command": "git status"})
    assert v.allow and v.args is not None  # rewritten, as `terminal` is
    refused = call(home, "mcp__terminal", {"command": "rm -f kgme/cli.py"})
    assert not refused.allow and "workdir" in refused.reason


@pytest.mark.blocking
def test_mcp_write_file_is_judged_as_write_file(home: Path) -> None:
    brain = home / "KGME/brain"
    proposal = {"path": str(brain / "docs/handoff/proposed/2026-11-20-x.md"), "content": "x"}
    assert call(home, "mcp__write_file", proposal).allow
    v = call(home, "mcp__write_file", {"path": str(brain / "kgme/cli.py"), "content": "x"})
    assert not v.allow and "docs/handoff/" in v.reason and "mcp__write_file" in v.reason


@pytest.mark.blocking
def test_mcp_execute_code_is_judged_as_execute_code(home: Path) -> None:
    v = call(home, "mcp__execute_code", {"code": "print(1)"})
    assert not v.allow and "`mcp__execute_code`" in v.reason


@pytest.mark.blocking
def test_legacy_code_aliases_are_judged_as_their_targets(home: Path) -> None:
    assert not call(home, "process", {"action": "kill", "session_id": "x"}).allow
    assert not call(home, "cronjob", {"action": "create", "script": "rm -rf /"}).allow
    assert not call(home, "cronjob", {"action": "create", "no_agent": True}).allow
    assert call(home, "cronjob", {"action": "create", "prompt": "summarise the news"}).allow


# --- The inside regime -----------------------------------------------------------------------


@pytest.mark.blocking
def test_execute_code_is_refused_when_the_base_is_inside_or_unknown(home: Path) -> None:
    for base in bases(home):
        assert not call(home, "execute_code", {"code": "print(1)"}, base).allow, base


@pytest.mark.blocking
@pytest.mark.parametrize("tool", ["terminal", "mcp__terminal", "run_shell"])
def test_audit_0180_echo_is_refused_under_any_name(home: Path, tool: str) -> None:
    command = f"echo {home}/KGME/brain/fence-check"
    for base in bases(home):
        v = call(home, tool, {"command": command}, base)
        assert not v.allow and v.reason.startswith("kgme-fence:"), (tool, base)
        assert tool in v.reason or tool == "terminal", v.reason


@pytest.mark.blocking
@pytest.mark.parametrize("tool", [
    "execute_code", "process_manage", "browser_exec", "browser_cdp", "computer_use",
    "manage_catalog", "mcp__node_repl__js", "mcp__computer-use__click", "an_unlisted_tool",
])  # fmt: skip
def test_every_code_tool_is_refused(home: Path, tool: str) -> None:
    for base in bases(home):
        v = call(home, tool, {"code": "print(1)"}, base)
        assert not v.allow and f"`{tool}`" in v.reason, (tool, base, v.reason)


@pytest.mark.blocking
def test_cronjob_manage_runs_code_only_with_a_script_or_no_agent(home: Path) -> None:
    for args in ({"script": "echo hi"}, {"no_agent": True}, {"script": "x", "no_agent": False}):
        assert not call(home, "cronjob_manage", {"action": "create", **args}).allow, args
    for args in ({"script": ""}, {"no_agent": False}, {"prompt": "daily summary"}):
        assert call(home, "cronjob_manage", {"action": "create", **args}).allow, args


def test_the_lists_hold_the_handoffs_names() -> None:
    for name in ("execute_code", "process_manage", "browser_exec", "browser_cdp", "computer_use",
                 "manage_catalog"):  # fmt: skip
        assert policy.runs_code(name, {}), name
    for name in ("todo_list", "memory", "session_search", "web_search", "gui_tour", "show_tip",
                 "delegate_task", "kanban_create", "manage_connections", "skill_manage",
                 "desktop_project", "connectors__gmail__send"):  # fmt: skip
        assert not policy.runs_code(name, {}), name
    assert policy.runs_code("mcp__node_repl__js", {})
    assert policy.runs_code("never_heard_of_it", {})


# --- Plain tools (green before the change too) -----------------------------------------------


@pytest.mark.blocking
def test_plain_tools_mentioning_the_brain_pass(home: Path) -> None:
    brain = home / "KGME/brain"
    todo = {"todos": [{"id": "1", "content": f"review {brain}/kgme/cli.py", "status": "pending"}]}
    memory = {"action": "add", "target": "memory", "content": f"the brain lives at {brain} now"}
    for base in bases(home):
        assert call(home, "todo_list", todo, base).allow, base
        assert call(home, "memory", memory, base).allow, base


@pytest.mark.blocking
def test_plain_aliases_pass(home: Path) -> None:
    brain = home / "KGME/brain"
    assert call(home, "todo", {"todos": [{"content": f"see {brain} today"}]}).allow
    assert call(home, "context_notes", {"content": f"notes on {brain} here"}).allow
    assert call(home, "chat_history_lookup", {"query": "fence"}).allow
    assert call(home, "tip", {}).allow and call(home, "tour", {}).allow
