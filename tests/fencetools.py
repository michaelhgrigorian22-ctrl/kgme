"""Helpers shared by the Hermes fence suites (`tests/test_hermes_fence*.py`, HANDOFF-0073).

Purpose: a fixture home holding a root (`<home>/KGME`, the stand-in for `~/Projects/KGME`) with
a brain, a work checkout and the brain's `.venv/bin/kgme`; a folder outside it; a `bin` of
stand-in programs, pinned in `<home>/.hermes/hooks/kgme-fence.paths`; and calls to the fence
as Hermes's hook payload carries them (`agent/shell_hooks.py:1-5`, `:87-106`).
Inputs: `tmp_path`.
It also reads the `Facts` for one payload (`read_facts_for`) and runs the hook script
`fence.wrapper` prints against a stub interpreter (`write_stub`, `run_hook`; HANDOFF-0079).
Outputs: paths, environments, `Verdict`s, `Facts`, finished processes.
Side effects: files under `tmp_path`; the hook script runs as a subprocess.
"""

import json
import shlex
import subprocess
from pathlib import Path

from kgme import hermes_fence as fence
from kgme.hermes_fence_parse import parse
from kgme.hermes_fence_policy import Facts, Verdict

PROGRAMS = ("git", "ls", "cat", "grep", "rg", "uv", "claude", "codex")
PINNED = ("git", "uv", "claude", "codex")
PATHS_FILE = ".hermes/hooks/kgme-fence.paths"


def make_home(tmp_path: Path) -> Path:
    """Effect: the real home: the root is `<home>/KGME`, programs live in `<home>/bin`."""
    base = tmp_path / "KGME"
    for folder in ("brain/kgme", "brain/control", "brain/docs/handoff/proposed", "brain/docs/adr",
                   "brain/docs/readers", "brain/docs/audit", "brain/memory/notes",
                   "brain/.venv/bin", "work/handoff-1/docs/handoff"):  # fmt: skip
        (base / folder).mkdir(parents=True)
    (base / "brain/kgme/cli.py").write_text("")
    (base / "brain/.venv/bin/kgme").write_text("#!/bin/sh\n")
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "bin").mkdir()
    for name in PROGRAMS:
        exe = tmp_path / "bin" / name
        exe.write_text("#!/bin/sh\n")
        exe.chmod(0o755)
    write_pinned(tmp_path.resolve())
    return tmp_path.resolve()


def write_pinned(home: Path, text: str | None = None) -> Path:
    """Effect: the paths file install.sh writes (AUDIT-0178 F10), pinning `<home>/bin/*` by
    default, or holding `text`."""
    path = home / PATHS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    if text is None:
        text = "".join(f"{name}={home / 'bin' / name}\n" for name in PINNED)
    path.write_text(text)
    return path


def case_insensitive(home: Path) -> bool:
    """Effect: the fixture's filesystem treats `kgme` and `KGME` as one folder (macOS's default)."""
    return (home / "kgme").exists()


def env_of(home: Path, **more: str) -> dict:
    return {"HOME": str(home), "PATH": str(home / "bin"), "KGME_CONDUCTOR": "hermes", **more}


def verdict(home: Path, tool: str, args: dict, process: Path | None = None,
            env: dict | None = None, base: Path | str | None = None,
            live_cwd: Path | str | None = None) -> Verdict:  # fmt: skip
    """Effect: the fence's verdict on one call, Hermes started in `process` (outside by default);
    `base` and `live_cwd`, the two keys only the plugin sends (HANDOFF-0079 §1), are left out
    of the payload when None, as the shell hook leaves them out."""
    where = str(process or home / "elsewhere")
    payload = {"hook_event_name": "pre_tool_call", "tool_name": tool, "tool_input": args,
               "cwd": where}  # fmt: skip
    for key, value in (("base", base), ("live_cwd", live_cwd)):
        if value is not None:
            payload[key] = str(value)
    return fence.run_decide(json.dumps(payload), home / "KGME", env or env_of(home), home)


def run(home: Path, command: str, workdir: Path | str | None = None, process: Path | None = None,
        env: dict | None = None) -> Verdict:  # fmt: skip
    """Effect: a terminal call; no `workdir` means Hermes's session directory, unknown."""
    args: dict = {"command": command}
    if workdir is not None:
        args["workdir"] = str(workdir)
    return verdict(home, "terminal", args, process, env)


def outside(home: Path, command: str, **kw) -> Verdict:
    """Effect: a terminal call whose directory the fence knows, outside the root."""
    return run(home, command, workdir=home / "elsewhere", **kw)


def inside(home: Path, command: str, **kw) -> Verdict:
    return run(home, command, workdir=home / "KGME/brain", **kw)


def patch(*ops: str) -> dict:
    return {"mode": "patch", "patch": "*** Begin Patch\n" + "".join(ops) + "*** End Patch\n"}


def read_facts_for(home: Path, payload: dict) -> Facts:
    """Effect (through `fence.read_facts`, which resolves paths and lists folders): the `Facts`
    the fence reads for one hook payload, the fixture root and real home in force.
    Inputs: the fixture home and a payload as the hook or the plugin sends it.
    Output: the `Facts`. Reads the paths file under `home` and every path the payload names."""
    call = parse(payload)
    assert call is not None, payload
    programs = fence.read_pinned(str(home))
    assert not isinstance(programs, str), programs
    return fence.read_facts(call, home / "KGME", env_of(home), str(home), programs)


def write_stub(folder: Path, code: int, stdout: str = "", mode: int = 0o755) -> Path:
    """Effect (writes `<folder>/python`): a stand-in interpreter that prints `stdout` and exits
    `code` whatever its arguments, at file mode `mode`.
    Inputs: a folder, an exit code, the text to print, a file mode. Output: the stub's path."""
    stub = folder / "python"
    stub.write_text(f"#!/bin/sh\nprintf '%s' {shlex.quote(stdout)}\nexit {code}\n")
    stub.chmod(mode)
    return stub


def run_hook(folder: Path, python: Path, *args: str) -> subprocess.CompletedProcess:
    """Effect (writes `<folder>/kgme-fence`, then runs it): the hook script `fence.wrapper`
    prints for `python`, run with `args` (none in hook mode, `--plugin` in plugin mode) on an
    empty payload. Inputs: a folder, an interpreter path, the script's arguments.
    Output: the finished process: its exit code, stdout and stderr."""
    hook = folder / "kgme-fence"
    hook.write_text(fence.wrapper(str(python)))
    hook.chmod(0o755)
    return subprocess.run([str(hook), *args], input="{}", capture_output=True, text=True,
                          check=False)  # fmt: skip
