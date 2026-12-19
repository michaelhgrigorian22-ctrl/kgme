import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from kgme import config, loop_outputs, paths
from kgme.hooks import guard, pre_tool_guard

HOOK = """#!/bin/sh
# PreToolUse (HANDOFF-0028). Every tool call passes through the Python guard, which writes the
# intent and blocks by resolved path. The guard's own verdict is exit 0 (proceed) or 2 (block).
# Anything else, including uv or Python failing to start or an import error, is mapped to 2:
# a guard that cannot run fails closed (ADR-013 §2). No `exec`: the mapping must run.
# The environment passes through unchanged: in loop mode `KGME_LOOP_HANDOFF` and `KGME_LOOP_RUN`
# (set by `kgme review --loop`, HANDOFF-0043) make the guard refuse file writes outside the
# handoff's Outputs list (guard rule 5, HANDOFF-0045 §2).
payload=$(cat)
err=$(printf '%s\\n' "$payload" \\
  | uv run --frozen --project "$CLAUDE_PROJECT_DIR" python -P -m kgme.hooks.pre_tool_guard \\
    --project "$CLAUDE_PROJECT_DIR" 2>&1 >/dev/null)
code=$?
if [ "$code" -eq 0 ]; then
  exit 0
fi
if [ "$code" -eq 2 ]; then
  printf '%s\\n' "$err" >&2
  exit 2
fi
main=$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
main=${main%/.git}
if [ -n "$main" ] && [ "$main" != "$CLAUDE_PROJECT_DIR" ]; then
  echo "guard: this workspace's package did not import (exit $code);" \\
    "the main checkout's guard at $main judges the call" >&2
  printf '%s\\n' "$payload" \\
    | uv run --frozen --project "$main" python -P -m kgme.hooks.pre_tool_guard \\
      --project "$CLAUDE_PROJECT_DIR" --fallback-stderr "$err"
  code=$?
  if [ "$code" -eq 0 ] || [ "$code" -eq 2 ]; then
    exit "$code"
  fi
else
  printf '%s\\n' "$err" >&2
fi
echo "refused: guard exited $code before deciding (startup or import failure); failing closed" >&2
exit 2
"""

FAKE_UV = """#!{python}
import os
import sys

args = sys.argv[1:]
project = args[args.index("--project") + 1]
rest = args[args.index("python") + 1 :]
env = dict(os.environ, PYTHONPATH=project)
os.execve(sys.executable, [sys.executable, *rest], env)
"""

PLANTED = 'raise ImportError("planted by the fixture")\n'
STREAM_KEYS = ("ledger_dir", "trace_dir", "scratch_dir")
HANDOFF = "HANDOFF-9999"
RUN = "fixture"
OUTPUT = "kgme/fixture_out.py"
STRIPPED = ("KGME_", "CLAUDE", "VIRTUAL_ENV", "PYTHON", "UV_")
IDENTITY = ("-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid")


def git(*args: str, cwd: Path) -> None:
    subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def pinned_config(text: str) -> str:
    for key in STREAM_KEYS:
        text = re.sub(rf"(?m)^{key}\s*=.*$", f'{key} = "fixture/{key}"', text)
    return text


def make_pair(base: Path, broken_main: bool) -> tuple[Path, Path, dict[str, str]]:
    main = base / "main"
    shutil.copytree(
        paths.root() / "kgme", main / "kgme", ignore=shutil.ignore_patterns("__pycache__")
    )
    (main / "kgme.toml").write_text(pinned_config(config.config_path().read_text()))
    git("init", "-q", "-b", "main", cwd=main)
    git("add", "kgme", "kgme.toml", cwd=main)
    git(*IDENTITY, "commit", "-qm", "fixture", cwd=main)
    ws = base / "ws"
    git("worktree", "add", "-q", str(ws), "-b", "crew/fixture", cwd=main)
    for tree in [ws] + ([main] if broken_main else []):
        module = tree / "kgme" / "loop_outputs.py"
        module.write_text(PLANTED + module.read_text())
    settings = config.read_config(main / "kgme.toml")
    _, digest = loop_outputs.write_outputs(
        main, paths.scratch_dir(settings, main), HANDOFF, RUN, f"## Outputs\n- `{OUTPUT}`\n"
    )
    bin_dir = base / "bin"
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    uv.write_text(FAKE_UV.format(python=sys.executable))
    uv.chmod(0o755)
    (base / "hook.sh").write_text(HOOK)
    env = {k: v for k, v in os.environ.items() if not k.startswith(STRIPPED)}
    env.update(
        PATH=f"{bin_dir}{os.pathsep}{env.get('PATH', '')}",
        CLAUDE_PROJECT_DIR=str(ws),
        KGME_LOOP_HANDOFF=HANDOFF,
        KGME_LOOP_RUN=RUN,
        KGME_LOOP_OUTPUTS_SHA256=digest,
    )
    return main, ws, env


def run_hook(
    base: Path, ws: Path, env: dict[str, str], tool: str, target: Path
) -> subprocess.CompletedProcess:
    tool_input = {"file_path": str(target)}
    if tool == "Write":
        tool_input["content"] = "x = 1\n"
    payload = {
        "session_id": "fallback-fixture",
        "tool_name": tool,
        "tool_input": tool_input,
        "cwd": str(ws),
    }
    return subprocess.run(
        ["sh", str(base / "hook.sh")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        cwd=ws,
        timeout=120,
    )


def unit_payload(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "session_id": "fallback-unit",
        "tool_name": "Read",
        "tool_input": {"file_path": str(tmp_path / "x")},
        "cwd": str(tmp_path),
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    for name in (loop_outputs.ENV_HANDOFF, loop_outputs.ENV_RUN, loop_outputs.ENV_SHA):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(scope="module")
def pair(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, Path, dict[str, str]]:
    base = tmp_path_factory.mktemp("fallback").resolve()
    main, ws, env = make_pair(base, broken_main=False)
    return base, main, ws, env


@pytest.mark.blocking
def test_a_read_in_a_broken_workspace_is_allowed_by_the_main_guard(pair) -> None:
    base, main, ws, env = pair
    done = run_hook(base, ws, env, "Read", ws / "kgme" / "paths.py")
    assert done.returncode == 0, done.stderr
    assert "main checkout's guard" in done.stderr
    settings = config.read_config(main / "kgme.toml")
    folders = [paths.ledger_dir(settings, main), paths.trace_dir(settings, main)]
    lines = [
        json.loads(line)
        for folder in folders
        for stream in folder.glob("*.jsonl")
        for line in stream.read_text().splitlines()
    ]
    notes = [e for e in lines if e["kind"] == "note" and "kgme.loop_outputs" in e["summary"]]
    assert len(notes) == 1, lines


@pytest.mark.blocking
def test_the_fallback_judges_the_workspace_not_the_main_checkout(pair) -> None:
    base, _, ws, env = pair
    done = run_hook(base, ws, env, "Write", ws / OUTPUT)
    assert done.returncode == 0, done.stderr


@pytest.mark.blocking
def test_a_write_outside_outputs_in_a_broken_workspace_is_refused(pair) -> None:
    base, _, ws, env = pair
    done = run_hook(base, ws, env, "Write", ws / "kgme" / "elsewhere.py")
    assert done.returncode == 2
    assert "Outputs" in done.stderr


@pytest.mark.blocking
def test_both_packages_unimportable_is_exit_two(tmp_path: Path) -> None:
    base = tmp_path.resolve()
    _, ws, env = make_pair(base, broken_main=True)
    done = run_hook(base, ws, env, "Read", ws / "kgme" / "paths.py")
    assert done.returncode == 2
    assert "failing closed" in done.stderr


@pytest.mark.blocking
def test_import_failure_names_the_innermost_module_of_the_package(tmp_path: Path) -> None:
    package = tmp_path / "kgme"
    stderr = (
        "Traceback (most recent call last):\n"
        f'  File "{package}/hooks/pre_tool_guard.py", line 26, in <module>\n'
        f'  File "{package}/hooks/common.py", line 20, in <module>\n'
        f'  File "{package}/cheap.py", line 3, in <module>\n'
        "SyntaxError: invalid syntax\n"
    )
    assert guard.import_failure(stderr, package) == "kgme.cheap (SyntaxError: invalid syntax)"


@pytest.mark.blocking
def test_import_failure_is_none_without_a_frame_of_the_package(tmp_path: Path) -> None:
    other = tmp_path / "elsewhere" / "kgme"
    stderr = (
        "Traceback (most recent call last):\n"
        f'  File "{other}/cheap.py", line 3, in <module>\n'
        "ImportError: boom\n"
    )
    assert guard.import_failure(stderr, tmp_path / "kgme") is None
    assert guard.import_failure("error: uv failed to start", tmp_path / "kgme") is None


@pytest.mark.blocking
def test_a_fallback_without_an_import_failure_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    unit_payload(tmp_path, monkeypatch)
    argv = ["--test-streams", "--project", str(tmp_path), "--fallback-stderr", "error: no uv"]
    assert pre_tool_guard.main(argv) == 2
    assert "not on an import of its package" in capsys.readouterr().err


@pytest.mark.blocking
def test_a_project_that_is_not_a_folder_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    unit_payload(tmp_path, monkeypatch)
    assert pre_tool_guard.main(["--test-streams", "--project", str(tmp_path / "absent")]) == 2
    assert "not a folder" in capsys.readouterr().err
