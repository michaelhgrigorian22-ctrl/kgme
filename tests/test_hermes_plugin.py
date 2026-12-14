"""The Hermes plugin, a thin wrapper of the fence (HANDOFF-0079, task plugin: §1, §3).

Purpose: the plugin in `kgme/hermes_plugin/` registers one `pre_tool_call` callback, which
builds the shell hook's payload plus `base` and `live_cwd`, runs `<pwd home>/.hermes/hooks/
kgme-fence --plugin` with it on stdin, and maps the answer, never returning `None` on a failure.
Two layers: end-to-end tests run the real `fence.wrapper(...)` script against a missing
interpreter and an exit-1 stub; the rest use a fake `ctx`, faked Hermes modules
(`agent.runtime_cwd`, `hermes_constants`, `tools.terminal_tool`, `hermes_cli.plugins`) and a
stub hook command.
Inputs: `tmp_path`, `monkeypatch`.
Outputs: assertions.
Side effects: files under `tmp_path`; the stub hook runs as a subprocess.
"""

import json
import shlex
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from kgme import hermes_fence as fence
from kgme import hermes_plugin as plugin
from tests.fencetools import write_stub

PLUGIN_DIR = Path(plugin.__file__).parent
OUTSIDE = "/Users/someone/Projects/Finance/Active/thesis"
HOOK = ".hermes/hooks/kgme-fence"


class FakeCtx:
    def __init__(self) -> None:
        self.hooks: list[tuple[str, object]] = []

    def register_hook(self, name: str, callback: object) -> None:
        self.hooks.append((name, callback))


class Hermes:
    """The faked Hermes modules, their values set per test, and the real home they run under."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, home: Path) -> None:
        self.home = home
        self.session: object = None
        self.terminal: object = None
        self.cwds: dict[str, str] = {}
        self.keys: list[object] = []
        self.timeout: object = 30.0
        self.resolve_calls = 0
        runtime = ModuleType("agent.runtime_cwd")
        runtime.scoped_session_cwd = lambda: self.value(self.session)
        runtime.scope_terminal_cwd = lambda: self.value(self.terminal)
        runtime.resolve_agent_cwd = lambda: pytest.fail("resolve_agent_cwd was called")
        agent = ModuleType("agent")
        agent.runtime_cwd = runtime
        constants = ModuleType("hermes_constants")
        constants.get_hermes_home = lambda: Path("/profiles/thesis")
        self.terminal_tool = ModuleType("tools.terminal_tool")
        self.terminal_tool.get_session_cwd = self.get_session_cwd
        tools = ModuleType("tools")
        tools.terminal_tool = self.terminal_tool
        plugins = ModuleType("hermes_cli.plugins")
        plugins._resolve_hook_callback_timeout = self.resolve_timeout
        cli = ModuleType("hermes_cli")
        cli.plugins = plugins
        modules = {
            "agent": agent,
            "agent.runtime_cwd": runtime,
            "hermes_constants": constants,
            "tools": tools,
            "tools.terminal_tool": self.terminal_tool,
            "hermes_cli": cli,
            "hermes_cli.plugins": plugins,
        }
        for name, module in modules.items():
            monkeypatch.setitem(sys.modules, name, module)
        account = SimpleNamespace(pw_dir=str(home))
        monkeypatch.setattr(plugin.pwd, "getpwuid", lambda uid: account)
        monkeypatch.setenv("HOME", str(home / "not-the-real-home"))

    @staticmethod
    def value(value: object) -> object:
        if isinstance(value, Exception):
            raise value
        return value

    def get_session_cwd(self, key: object) -> str:
        self.keys.append(key)
        if key not in self.cwds:
            raise KeyError(key)
        return self.cwds[key]

    def resolve_timeout(self) -> object:
        self.resolve_calls += 1
        return self.value(self.timeout)

    def hook(self, code: int = 0, stdout: str = "", stderr: str = "", sleep: float = 0) -> None:
        """Effect: a stub hook command at `<home>/.hermes/hooks/kgme-fence` that records its argv
        and stdin under the home, then prints and exits as told."""
        argv = shlex.quote(str(self.home / "argv"))
        stdin = shlex.quote(str(self.home / "stdin"))
        lines = [
            "#!/bin/sh",
            f'for word in "$@"; do echo "$word"; done > {argv}',
            f"cat > {stdin}",
            f"sleep {sleep}" if sleep else "",
            f"printf '%s' {shlex.quote(stdout)}",
            f"printf '%s' {shlex.quote(stderr)} >&2",
            f"exit {code}",
        ]
        install(self.home, "\n".join(lines) + "\n")

    def sent(self) -> dict:
        return json.loads((self.home / "stdin").read_text())


def install(home: Path, script: str) -> None:
    hook = home / HOOK
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(script)
    hook.chmod(0o755)


def call(**more: object) -> object:
    kwargs = {
        "tool_name": "terminal",
        "args": {"command": "ls"},
        "session_id": "s1",
        "task_id": "t1",
        "tool_call_id": "c1",
        "turn_id": 4,
        "api_request_id": "r1",
        "conversation_id": "v1",
        "middleware_trace": [object()],
    }
    kwargs.update(more)
    return plugin.on_pre_tool_call(**kwargs)


@pytest.fixture
def hermes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Hermes:
    return Hermes(monkeypatch, tmp_path.resolve())


def assert_blocks(answer: object, *words: str) -> None:
    assert isinstance(answer, dict) and answer["action"] == "block", answer
    assert answer["message"].startswith("kgme-fence: "), answer
    for word in words:
        assert word in answer["message"], answer


# --- The manifest and registration -------------------------------------------------------------


@pytest.mark.blocking
def test_the_manifest_names_the_plugin_and_its_one_hook() -> None:
    lines = (PLUGIN_DIR / "plugin.yaml").read_text().splitlines()
    fields = dict(line.split(": ", 1) for line in lines if ": " in line)
    assert fields["name"] == "kgme-fence"
    assert fields["version"] and fields["description"]
    assert fields["provides_hooks"] == "[pre_tool_call]"


@pytest.mark.blocking
def test_register_adds_the_callback_for_pre_tool_call() -> None:
    ctx = FakeCtx()
    plugin.register(ctx)
    assert ctx.hooks == [("pre_tool_call", plugin.on_pre_tool_call)]


@pytest.mark.blocking
def test_the_plugin_imports_only_the_standard_library_at_the_top() -> None:
    source = (PLUGIN_DIR / "__init__.py").read_text()
    tops = [line for line in source.splitlines() if line.startswith(("import ", "from "))]
    assert tops
    for line in tops:
        assert line.split()[1].split(".")[0] in sys.stdlib_module_names, line


@pytest.mark.blocking
def test_the_plugins_unavailable_code_is_the_fences() -> None:
    assert plugin.FENCE_UNAVAILABLE == fence.FENCE_UNAVAILABLE


# --- The payload -------------------------------------------------------------------------------


@pytest.mark.blocking
def test_the_payload_is_the_hooks_plus_base_and_live_cwd(hermes: Hermes, monkeypatch) -> None:
    hermes.hook()
    monkeypatch.chdir(hermes.home)
    hermes.session = OUTSIDE
    hermes.cwds = {"t1": OUTSIDE + "/src"}
    assert call() is None
    assert (hermes.home / "argv").read_text() == "--plugin\n"
    payload = hermes.sent()
    assert payload["hook_event_name"] == "pre_tool_call"
    assert payload["tool_name"] == "terminal" and payload["tool_input"] == {"command": "ls"}
    assert payload["session_id"] == "s1" and payload["cwd"] == str(hermes.home)
    assert payload["profile"] == "/profiles/thesis"
    assert payload["base"] == OUTSIDE and payload["live_cwd"] == OUTSIDE + "/src"
    extra = payload["extra"]
    assert extra["task_id"] == "t1" and extra["turn_id"] == 4
    assert extra["tool_call_id"] == "c1" and extra["conversation_id"] == "v1"
    assert isinstance(extra["middleware_trace"], list)
    assert not {"tool_name", "args", "session_id"} & set(extra)


@pytest.mark.blocking
def test_the_base_is_the_session_value_first(hermes: Hermes) -> None:
    hermes.hook()
    hermes.session, hermes.terminal = OUTSIDE, "/elsewhere"
    call()
    assert hermes.sent()["base"] == OUTSIDE


@pytest.mark.blocking
def test_the_base_falls_back_to_the_terminal_cwd(hermes: Hermes) -> None:
    hermes.hook()
    hermes.session, hermes.terminal = "", OUTSIDE
    call()
    assert hermes.sent()["base"] == OUTSIDE


@pytest.mark.blocking
def test_a_session_tier_that_raises_falls_to_the_terminal_tier(hermes: Hermes) -> None:
    hermes.hook()
    hermes.session, hermes.terminal = RuntimeError("no session"), OUTSIDE
    call()
    assert hermes.sent()["base"] == OUTSIDE


@pytest.mark.blocking
def test_the_base_is_unknown_never_the_process_directory(hermes: Hermes, monkeypatch) -> None:
    hermes.hook()
    monkeypatch.chdir(hermes.home)  # the process directory, outside any root
    hermes.session, hermes.terminal = None, ""
    call()
    assert hermes.sent()["base"] is None
    hermes.session, hermes.terminal = RuntimeError("a"), RuntimeError("b")
    call()
    assert hermes.sent()["base"] is None


@pytest.mark.blocking
def test_the_base_is_unknown_without_runtime_cwd(hermes: Hermes, monkeypatch) -> None:
    hermes.hook()
    monkeypatch.setitem(sys.modules, "agent.runtime_cwd", None)
    monkeypatch.delattr(sys.modules["agent"], "runtime_cwd")
    call()
    assert hermes.sent()["base"] is None


# --- The live directory's key (W1 F1; `terminal_tool.py:1640`) ---------------------------------


@pytest.mark.blocking
def test_cwd_key_is_the_task_id_and_never_the_session_id() -> None:
    assert plugin.cwd_key({"session_id": "s1", "task_id": "t1"}) == "t1"
    assert plugin.cwd_key({"session_id": "s1", "task_id": ""}) is None
    assert plugin.cwd_key({"session_id": "s1"}) is None
    assert plugin.cwd_key({"session_id": "s1", "task_id": None}) is None


@pytest.mark.blocking
def test_an_ordinary_call_sends_its_tasks_directory(hermes: Hermes) -> None:
    hermes.hook()
    hermes.cwds = {"t1": "/dir/t1", "s1": "/dir/s1", "child-7": "/dir/child"}
    call(session_id="s1", task_id="t1")
    assert hermes.sent()["live_cwd"] == "/dir/t1"
    assert hermes.keys == ["t1"]


@pytest.mark.blocking
def test_a_delegated_child_sends_its_own_directory(hermes: Hermes) -> None:
    hermes.hook()
    hermes.cwds = {"t1": "/dir/t1", "s1": "/dir/s1", "child-7": "/dir/child"}
    call(session_id="s1", task_id="child-7")
    assert hermes.sent()["live_cwd"] == "/dir/child"
    assert hermes.keys == ["child-7"]


@pytest.mark.blocking
@pytest.mark.parametrize("task_id", ["", None, "unknown"])
def test_an_empty_or_unknown_key_sends_no_live_cwd(hermes: Hermes, task_id: object) -> None:
    hermes.hook()
    hermes.cwds = {"t1": "/dir/t1", "s1": "/dir/s1"}
    call(session_id="s1", task_id=task_id)
    assert hermes.sent()["live_cwd"] is None
    assert "s1" not in hermes.keys


@pytest.mark.blocking
def test_an_absent_key_sends_no_live_cwd(hermes: Hermes) -> None:
    hermes.hook()
    hermes.cwds = {"s1": "/dir/s1"}
    plugin.on_pre_tool_call(tool_name="terminal", args={}, session_id="s1")
    assert hermes.sent()["live_cwd"] is None and hermes.keys == []


@pytest.mark.blocking
def test_a_lookup_that_raises_sends_no_live_cwd(hermes: Hermes) -> None:
    hermes.hook()

    def broken(key: object) -> str:
        raise OSError("gone")

    hermes.terminal_tool.get_session_cwd = broken
    call()
    assert hermes.sent()["live_cwd"] is None


# --- The command and its timeout (W1 F2) -------------------------------------------------------


def record_run(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    seen: list[dict] = []

    def fake_run(argv: list[str], **kw: object) -> SimpleNamespace:
        seen.append({"argv": argv, **kw})
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(plugin.subprocess, "run", fake_run)
    return seen


@pytest.mark.blocking
@pytest.mark.parametrize(("callback", "expected"), [(30.0, 10.0), (12.0, 6.0), (60, 10.0)])
def test_the_timeout_is_min_ten_and_half_the_callback(hermes, monkeypatch, callback, expected):
    seen = record_run(monkeypatch)
    hermes.timeout = callback
    assert call() is None
    assert seen[0]["timeout"] == expected


@pytest.mark.blocking
def test_the_timeout_is_read_at_call_time(hermes: Hermes, monkeypatch) -> None:
    seen = record_run(monkeypatch)
    hermes.timeout = 30.0
    call()
    hermes.timeout = 4.0
    call()
    assert [s["timeout"] for s in seen] == [10.0, 2.0] and hermes.resolve_calls == 2


@pytest.mark.blocking
def test_an_unreadable_callback_timeout_keeps_ten_seconds(hermes: Hermes, monkeypatch) -> None:
    seen = record_run(monkeypatch)
    hermes.timeout = RuntimeError("no config")
    call()
    assert seen[0]["timeout"] == 10.0


@pytest.mark.blocking
def test_the_command_is_under_the_pwd_home_not_home(hermes: Hermes, monkeypatch) -> None:
    seen = record_run(monkeypatch)
    call()
    assert seen[0]["argv"] == [str(hermes.home / HOOK), "--plugin"]


# --- Mapping the answer ------------------------------------------------------------------------


@pytest.mark.blocking
def test_exit_0_and_empty_stdout_allows(hermes: Hermes) -> None:
    hermes.hook(0, "")
    assert call() is None


@pytest.mark.blocking
def test_exit_0_with_modify_modifies(hermes: Hermes) -> None:
    hermes.hook(0, json.dumps({"action": "modify", "args": {"command": "env -i ls"}}))
    assert call() == {"action": "modify", "args": {"command": "env -i ls"}}


@pytest.mark.blocking
def test_exit_2_blocks_with_the_first_400_characters_of_stderr(hermes: Hermes) -> None:
    hermes.hook(2, stderr="kgme-fence: refused here " + "x" * 600)
    answer = call()
    assert_blocks(answer)
    assert answer["message"].startswith("kgme-fence: refused here")
    assert len(answer["message"]) == 400


@pytest.mark.blocking
def test_exit_1_blocks(hermes: Hermes) -> None:
    hermes.hook(1)
    assert_blocks(call(), "exit 1")


@pytest.mark.blocking
def test_a_timeout_blocks(hermes: Hermes) -> None:
    hermes.hook(0, sleep=5)
    hermes.timeout = 0.4
    assert_blocks(call(), "timed out")


@pytest.mark.blocking
def test_a_missing_command_blocks(hermes: Hermes) -> None:
    assert_blocks(call(), "missing")


@pytest.mark.blocking
@pytest.mark.parametrize(
    "stdout", ["garbage", "[1, 2]", '{"action": "block"}', '{"action": "modify", "args": "ls"}']
)
def test_garbage_stdout_blocks(hermes: Hermes, stdout: str) -> None:
    hermes.hook(0, stdout)
    assert_blocks(call(), "stdout")


@pytest.mark.blocking
def test_fence_unavailable_blocks_naming_it(hermes: Hermes) -> None:
    hermes.hook(fence.FENCE_UNAVAILABLE, stderr="kgme-fence: fence unavailable: the cause")
    answer = call()
    assert_blocks(answer, "the cause")
    assert answer["message"].startswith("kgme-fence: fence unavailable")


@pytest.mark.blocking
def test_fence_unavailable_without_stderr_still_names_it(hermes: Hermes) -> None:
    hermes.hook(fence.FENCE_UNAVAILABLE)
    assert call()["message"].startswith("kgme-fence: fence unavailable")


@pytest.mark.blocking
def test_any_exception_blocks(hermes: Hermes, monkeypatch) -> None:
    def explode(*args: object, **kw: object) -> None:
        raise ValueError("boom")

    monkeypatch.setattr(plugin.subprocess, "run", explode)
    assert_blocks(call(), "ValueError")


@pytest.mark.blocking
def test_values_json_cannot_carry_are_sent_as_text(hermes: Hermes) -> None:
    hermes.hook()
    assert call(args={"path": Path("/x"), "data": b"\xff"}, middleware_trace={1, 2}) is None
    assert hermes.sent()["tool_input"]["path"] == "/x"
    assert hermes.sent()["extra"]["middleware_trace"] == [1, 2]


# --- End to end: the real hook script ----------------------------------------------------------


@pytest.mark.blocking
def test_end_to_end_a_missing_interpreter_is_fence_unavailable(hermes: Hermes) -> None:
    install(hermes.home, fence.wrapper(str(hermes.home / "missing" / "python")))
    answer = call()
    assert_blocks(answer, "missing")
    assert answer["message"].startswith("kgme-fence: fence unavailable")


@pytest.mark.blocking
def test_end_to_end_an_exit_1_interpreter_is_fence_unavailable(hermes: Hermes) -> None:
    folder = hermes.home / "venv"
    folder.mkdir()
    install(hermes.home, fence.wrapper(str(write_stub(folder, 1))))
    answer = call()
    assert_blocks(answer, "exit 1")
    assert answer["message"].startswith("kgme-fence: fence unavailable")
