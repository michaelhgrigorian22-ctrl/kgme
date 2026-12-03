"""The fence's base facts and its plugin mode (HANDOFF-0079, task base-facts: §2.1, §1's effects).

Purpose: the plugin sends two top-level keys the shell hook never carries, `base` (the
session's project root) and `live_cwd` (the terminal's recorded directory); the fence reads
them from the top level only, never from the model's `tool_input`, and canonicalises both as
it does every other path. The hook script gets a plugin mode (`--plugin`), in which exits 0
and 2 pass through with their stdout and every other failure is `FENCE_UNAVAILABLE`, its cause
on stderr; with no argument it still fails closed with exit 2. No verdict changes here.
Inputs: a fixture home from `tests/fencetools.py`; stub interpreters.
Outputs: pytest assertions.
Side effects: files under `tmp_path`; the hook script runs as a subprocess.
"""

import json
from pathlib import Path

import pytest
from fencetools import case_insensitive, make_home, read_facts_for, run_hook, write_stub

from kgme import hermes_fence as fence
from kgme.hermes_fence_parse import parse


@pytest.fixture
def home(tmp_path: Path) -> Path:
    return make_home(tmp_path)


def payload(**top: object) -> dict:
    return {"hook_event_name": "pre_tool_call", "tool_name": "read_file",
            "tool_input": {"path": "/x"}, "cwd": "/", **top}  # fmt: skip


# --- §2.1: the two keys, from the top level only -----------------------------------------------


@pytest.mark.blocking
def test_base_and_live_cwd_are_parsed_from_the_top_level() -> None:
    call = parse(payload(base="/p/thesis", live_cwd="/p/thesis/sub"))
    assert call is not None and call.base == "/p/thesis" and call.live_cwd == "/p/thesis/sub"
    bare = parse(payload())
    assert bare is not None and bare.base is None and bare.live_cwd is None


@pytest.mark.blocking
def test_a_base_inside_tool_input_is_ignored() -> None:
    nested = payload(tool_input={"path": "/x", "base": "/p/thesis", "live_cwd": "/p/thesis"})
    call = parse(nested)
    assert call is not None and call.base is None and call.live_cwd is None


@pytest.mark.blocking
@pytest.mark.parametrize("value", ["relative/dir", "", 7, None, ["/p"]])
def test_a_base_that_is_not_an_absolute_string_is_unknown(value: object) -> None:
    call = parse(payload(base=value, live_cwd=value))
    assert call is not None and call.base is None and call.live_cwd is None


@pytest.mark.blocking
def test_base_and_live_cwd_are_canonicalised(home: Path) -> None:
    link = home / "elsewhere/link"
    link.symlink_to(home / "KGME/brain")
    facts = read_facts_for(home, payload(base=str(link), live_cwd=f"{home}/KGME/./brain/docs"))
    assert facts.base == str(home / "KGME/brain")
    assert facts.live_cwd == str(home / "KGME/brain/docs")
    assert read_facts_for(home, payload()).base is None


@pytest.mark.blocking
def test_a_case_alias_of_the_base_is_spelt_as_on_disk(home: Path) -> None:
    if not case_insensitive(home):
        pytest.skip("the fixture's filesystem is case-sensitive")
    facts = read_facts_for(home, payload(base=f"{home}/kgme/BRAIN", live_cwd=f"{home}/kgme"))
    assert facts.base == str(home / "KGME/brain") and facts.live_cwd == str(home / "KGME")


# --- §1's effects half: the hook script's two modes --------------------------------------------


@pytest.mark.blocking
def test_plugin_mode_without_an_interpreter_is_fence_unavailable(tmp_path: Path) -> None:
    done = run_hook(tmp_path, tmp_path / "missing" / "python", "--plugin")
    assert done.returncode == fence.FENCE_UNAVAILABLE == 3
    assert done.stderr.startswith("kgme-fence: fence unavailable: ") and "missing" in done.stderr


@pytest.mark.blocking
def test_plugin_mode_with_an_interpreter_that_is_not_executable_is_unavailable(
    tmp_path: Path,
) -> None:
    stub = write_stub(tmp_path, 0, mode=0o644)
    done = run_hook(tmp_path, stub, "--plugin")
    assert done.returncode == 3
    assert done.stderr.startswith("kgme-fence: fence unavailable: ")
    assert "not executable" in done.stderr


@pytest.mark.blocking
def test_plugin_mode_turns_an_exit_1_into_unavailable_naming_the_cause(tmp_path: Path) -> None:
    done = run_hook(tmp_path, write_stub(tmp_path, 1), "--plugin")
    assert done.returncode == 3
    assert done.stderr.startswith("kgme-fence: fence unavailable: ") and "exit 1" in done.stderr


@pytest.mark.blocking
def test_plugin_mode_passes_a_block_through_with_its_stdout(tmp_path: Path) -> None:
    done = run_hook(tmp_path, write_stub(tmp_path, 2, "blocked here"), "--plugin")
    assert done.returncode == 2 and done.stdout == "blocked here"
    assert "unavailable" not in done.stderr


@pytest.mark.blocking
def test_plugin_mode_passes_an_allow_through_with_its_json(tmp_path: Path) -> None:
    directive = json.dumps({"action": "modify", "args": {"command": "/usr/bin/env -i x"}})
    done = run_hook(tmp_path, write_stub(tmp_path, 0, directive), "--plugin")
    assert done.returncode == 0 and json.loads(done.stdout) == json.loads(directive)
    assert done.stderr == ""


@pytest.mark.blocking
@pytest.mark.parametrize(("code", "mode"), [(1, 0o755), (0, 0o644), (3, 0o755)])
def test_hook_mode_still_gives_2_on_every_failing_stub(tmp_path: Path, code: int,
                                                       mode: int) -> None:  # fmt: skip
    done = run_hook(tmp_path, write_stub(tmp_path, code, mode=mode))
    assert done.returncode == 2 and "unavailable" not in done.stderr


@pytest.mark.blocking
def test_print_wrapper_prints_the_script_with_both_modes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert fence.run_hook(["--print-wrapper", "/opt/py"]) == 0
    script = capsys.readouterr().out
    assert script == fence.wrapper("/opt/py") and script.startswith("#!/bin/sh\n")
    assert "--plugin" in script and f"exit {fence.FENCE_UNAVAILABLE}" in script
