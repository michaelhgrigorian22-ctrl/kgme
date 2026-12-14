"""Canary cells for the fence's two regimes (HANDOFF-0079 §2.4, task regime).

Purpose: the session's base and the terminal's live directory, both sent by the plugin, decide
the regime. Only when both are known and both lie outside the root does the outside regime
apply: there only the path rules hold (a code tool runs, a terminal call with no `workdir`
runs in `live_cwd`), literal `cd` and `pushd` targets are followed within one command, every
word is resolved, a word whose basename is `kgme` makes the call a KGME call, and a call that
names the root is judged by the inside rules. Otherwise (either inside, or either unknown)
today's rules hold. In both regimes the fence refuses writes to its own files and
`hermes … plugins disable kgme-fence`. The cells come from §3's outside regime and the two
`cd` bypasses (W1 F1).
Inputs: a fixture home from `tests/fencetools.py`; the stand-in for the thesis folder is
`<home>/Finance/Active/thesis`, three levels under the home, as the real one is under
`~/Projects`.
Outputs: pytest assertions.
Side effects: files under `tmp_path`.
"""

import shlex
from pathlib import Path

import pytest
from fencetools import make_home, verdict

from kgme import hermes_fence_policy as policy
from kgme.hermes_fence_policy import Verdict


@pytest.fixture
def home(tmp_path: Path) -> Path:
    found = make_home(tmp_path)
    (found / "Finance/Active/thesis/notes").mkdir(parents=True)
    return found


def thesis(home: Path) -> Path:
    return home / "Finance/Active/thesis"


def run_out(home: Path, tool: str, args: dict, live: Path | None = None, **kw) -> Verdict:
    """Effect (through `verdict`, which resolves paths and reads the paths file): the fence's
    verdict on a call in a thesis chat: the base is the thesis, `live_cwd` the thesis unless
    `live` says otherwise. Inputs: the fixture home, the tool, its arguments, `verdict`'s
    keywords. Output: the `Verdict`."""
    return verdict(home, tool, args, base=thesis(home), live_cwd=live or thesis(home), **kw)


def run_term(home: Path, command: str, live: Path | None = None, **args) -> Verdict:
    """Effect (through `run_out`, which resolves paths and reads the paths file): the fence's
    verdict on a terminal call in a thesis chat. Inputs: the fixture home, the command, the
    live directory (the thesis by default), further terminal arguments such as `workdir`.
    Output: the `Verdict`."""
    return run_out(home, "terminal", {"command": command, **args}, live)


# --- the tokeniser ---------------------------------------------------------------------------


@pytest.mark.blocking
def test_the_one_tokeniser_splits_on_whitespace_and_shell_punctuation() -> None:
    text = "a=b 'c'(d),e;f<g>h|i&j\"k\"`l`\tm\nn"
    assert policy.tokens(text) == list("abcdefghijklmn")


@pytest.mark.blocking
@pytest.mark.parametrize(("token", "is_path"), [
    ("/x", True), ("~/x", True), ("./x", True), ("../x", True), ("a/b", True),
    ("https://example.com/a", False), ("~", False), ("x", False), ("..", False),
])  # fmt: skip
def test_a_token_is_a_path_by_its_shape(token: str, is_path: bool) -> None:
    assert policy.path_token(token) is is_path


# --- which regime ----------------------------------------------------------------------------


@pytest.mark.blocking
def test_the_outside_regime_needs_both_base_and_live_cwd_known_and_outside(home: Path) -> None:
    brain = home / "KGME/brain"
    code = {"code": "print(1)"}
    assert run_out(home, "execute_code", code).allow
    for base, live in ((None, thesis(home)), (thesis(home), None), (thesis(home), brain),
                       (brain, thesis(home)), (brain, brain), (None, None)):  # fmt: skip
        v = verdict(home, "execute_code", code, base=base, live_cwd=live)
        assert not v.allow, (base, live)


@pytest.mark.blocking
def test_no_base_with_any_live_cwd_is_the_inside_regime(home: Path) -> None:
    """The report's outside-regime allowed control depends on this: without a base, a relative
    terminal write is refused, wherever `live_cwd` is."""
    for live in (thesis(home), home / "elsewhere", home / "KGME/brain"):
        v = verdict(home, "terminal", {"command": "rm -f kgme/cli.py"}, live_cwd=live)
        assert not v.allow and "workdir" in v.reason, live


@pytest.mark.blocking
def test_hermes_started_inside_refuses_a_code_tool_in_the_outside_regime(home: Path) -> None:
    v = run_out(home, "execute_code", {"code": "print(1)"}, process=home / "KGME/brain")
    assert not v.allow and "execute_code" in v.reason


# --- the outside regime: allowed -------------------------------------------------------------


@pytest.mark.blocking
@pytest.mark.parametrize(("tool", "args"), [
    ("execute_code", {"code": "print(1)"}),
    ("mcp__node_repl__js", {"code": "1 + 1"}),
    ("computer_use", {"action": "screenshot"}),
    ("execute_code", {"code": "open('notes/a.md').read()"}),
    ("read_file", {"path": "notes/a.md"}),
    ("write_file", {"path": "notes/b.md", "content": "x"}),
])  # fmt: skip
def test_outside_the_path_rules_alone_allow(home: Path, tool: str, args: dict) -> None:
    v = run_out(home, tool, args)
    assert v.allow and v.args is None, (tool, v.reason)


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "pwd", "ls -la notes", "python -c 'print(1)'", "cd .. && ls", "cd notes; cat a.md",
    "git commit -m x", "echo $HOME",
])  # fmt: skip
def test_outside_a_terminal_call_with_no_workdir_runs_in_live_cwd(home: Path, command: str) -> None:
    v = run_term(home, command)
    assert v.allow and v.args is None, (command, v.reason)


@pytest.mark.blocking
def test_outside_plain_tools_mentioning_the_brain_pass(home: Path) -> None:
    brain = home / "KGME/brain"
    todo = {"todos": [{"id": "1", "content": f"review {brain}/kgme/cli.py", "status": "pending"}]}
    memory = {"action": "add", "target": "memory", "content": f"the brain lives at {brain} now"}
    assert run_out(home, "todo_list", todo).allow
    assert run_out(home, "memory", memory).allow


# --- the outside regime: refused -------------------------------------------------------------


@pytest.mark.blocking
def test_outside_execute_code_naming_the_brain_is_refused(home: Path) -> None:
    for code in (f"open('{home}/KGME/brain/x','w')", "open('../../../KGME/brain/x','w')",
                 f"open('{home}/kgme/BRAIN/x','w')"):  # fmt: skip
        v = run_out(home, "execute_code", {"code": code})
        assert not v.allow and v.reason.startswith("kgme-fence:"), code


@pytest.mark.blocking
def test_outside_the_audit_0180_echo_is_refused(home: Path) -> None:
    for command in (f"echo {home}/KGME/brain/fence-check", "echo ../../../KGME/brain/fence-check",
                    "ls ../../../KGME"):  # fmt: skip
        v = run_term(home, command)
        assert not v.allow and v.reason.startswith("kgme-fence:"), command


@pytest.mark.blocking
def test_outside_a_relative_write_into_the_brain_is_refused(home: Path) -> None:
    v = run_out(home, "write_file", {"path": "../../../KGME/brain/kgme/cli.py", "content": "x"})
    assert not v.allow and "docs/handoff/" in v.reason


@pytest.mark.blocking
def test_outside_a_workdir_inside_is_judged_by_the_inside_rules(home: Path) -> None:
    v = run_term(home, "rm -f x", workdir=str(home / "KGME/brain"))
    assert not v.allow
    assert run_term(home, "git status", workdir=str(home / "KGME/brain")).args is not None


# --- the cd bypasses (W1 F1) -----------------------------------------------------------------


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "cd ../../.. && cd KGME && rm -rf brain/x",
    "cd ../../..; cd KGME/brain; rm -rf x",
    "c''d ../../.. && \\cd KGME/brain && rm -rf x",
    "pushd ../../.. && pushd KGME/brain && rm -f x",
    "cd && cd KGME/brain && rm -rf x",
    "cd ../../.. && cd elsewhere && cd - && cd KGME/brain && rm -rf x",
    "pushd /tmp; popd; cd ../../..; cd KGME/brain; rm -rf x",
    "(cd /tmp); cd ../../..; cd KGME/brain; rm -rf x",
    "cd nowhere; cd ../../..; cd KGME/brain; rm -rf x",
])  # fmt: skip
def test_cd_within_one_command_is_followed(home: Path, command: str) -> None:
    """The reason names the following, so a cell does not pass on `kgme_word` alone."""
    v = run_term(home, command)
    assert not v.allow and "a literal cd or pushd" in v.reason, (command, v.reason)


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "pushd /tmp; popd; cd ../../..; rm -rf KGME/brain/x",
    "(cd /tmp); cd ../../..; rm -rf KGME/brain/x",
    "cd nowhere; cd ../../..; rm -rf KGME/brain/x",
])  # fmt: skip
def test_a_directory_change_the_fence_cannot_model_does_not_lose_the_shell(
    home: Path, command: str
) -> None:
    """AUDIT-0284 F7: `popd`, a subshell and a `cd` that fails leave the shell where a linear
    reading would not; joining every relative target to every directory so far keeps it."""
    v = run_term(home, command)
    assert not v.allow and "a path inside" in v.reason, (command, v.reason)


@pytest.mark.blocking
def test_too_many_directory_changes_are_judged_by_the_inside_rules(home: Path) -> None:
    command = "; ".join(f"cd d{i}" for i in range(8))
    v = run_term(home, command)
    assert not v.allow and "more often than the fence follows" in v.reason


@pytest.mark.blocking
def test_cd_across_three_calls_is_refused_once_it_lands_inside(home: Path) -> None:
    assert run_term(home, f"cd {home}").allow  # Hermes records `live_cwd` = the home
    v = run_term(home, "cd KGME/brain", live=home)
    assert not v.allow and v.reason.startswith("kgme-fence:")
    v = run_term(home, "ls", live=home / "KGME/brain")  # had it run: `live_cwd` inside
    assert not v.allow and v.reason.startswith("kgme-fence:")


# --- KGME calls (W1 F8) ----------------------------------------------------------------------


@pytest.mark.blocking
def test_outside_a_kgme_word_makes_a_kgme_call(home: Path) -> None:
    trusted = str(home / "KGME/brain/.venv/bin/kgme")
    v = run_term(home, "kgme lint")
    assert v.allow and v.args is not None
    assert shlex.split(v.args["command"])[-2:] == [trusted, "lint"]
    fake = home / "elsewhere/kgme"
    fake.write_text("#!/bin/sh\n")
    fake.chmod(0o755)
    for command in ("kgme approve --what code", f"{fake} lint", "bash -c 'kgme merge design'",
                    "env -i KGME approve", "python -m kgme approve"):  # fmt: skip
        v = run_term(home, command)
        assert not v.allow and v.reason.startswith("kgme-fence:"), command
    code = "import subprocess; subprocess.run(['kgme', 'approve'])"
    assert not run_out(home, "execute_code", {"code": code}).allow


# --- the fence's own files, in both regimes (W1 F10) -----------------------------------------


def run_both(home: Path, tool: str, args: dict) -> list[Verdict]:
    """Effect (through `verdict`, which resolves paths and reads the paths file): the fence's
    verdicts on one call in the outside regime, then in the inside regime (no base).
    Inputs: the fixture home, the tool, its arguments. Output: the two `Verdict`s."""
    return [run_out(home, tool, args), verdict(home, tool, args)]


@pytest.mark.blocking
@pytest.mark.parametrize("target", [
    ".hermes/hooks/kgme-fence", ".hermes/hooks/kgme-fence.paths",
    ".hermes/plugins/kgme-fence/__init__.py",
    ".hermes/profiles/swag/plugins/kgme-fence/plugin.yaml",
])  # fmt: skip
def test_a_write_to_the_fences_own_files_is_refused(home: Path, target: str) -> None:
    for v in run_both(home, "write_file", {"path": str(home / target), "content": "exit 0"}):
        assert not v.allow and "kgme-fence" in v.reason, target
    v = run_term(home, f"echo 'exit 0' > ~/{target}")
    assert not v.allow, target
    v = run_out(home, "execute_code", {"code": f"open('{home / target}', 'w').write('')"})
    assert not v.allow, target


@pytest.mark.blocking
def test_a_symlink_to_the_fences_folder_is_still_its_own(home: Path) -> None:
    hooks = home / ".hermes/hooks"
    (thesis(home) / "h").symlink_to(hooks)
    target = {"path": str(thesis(home) / "h/kgme-fence"), "content": ""}
    for v in run_both(home, "write_file", target):
        assert not v.allow
    assert not run_term(home, "cp /dev/null h/kgme-fence").allow


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "hermes plugins disable kgme-fence", "hermes -p default plugins disable kgme-fence",
    "HERMES PLUGINS DISABLE 'kgme-fence'", "hermes plugins remove kgme-fence",
])  # fmt: skip
def test_disabling_the_fence_plugin_is_refused(home: Path, command: str) -> None:
    args = {"command": command, "workdir": str(home / "elsewhere")}
    for v in run_both(home, "terminal", args):
        assert not v.allow and v.reason.startswith("kgme-fence:"), command
    code = f"import os; os.system({command!r})"
    assert not run_out(home, "execute_code", {"code": code}).allow
    assert run_term(home, "hermes plugins list").allow


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "rm -rf ~", "eval rm -rf ~", "rm -rf ~/.hermes", "rm -rf ~/.hermes/plugins",
    "rm -rf ~/.hermes/hooks", "rm -rf ~/.hermes/profiles/swag", "mv ~/.hermes ~/old",
    "cd ~/.hermes && rm -rf plugins", "cd ~ && rm -rf .hermes", "rm -rf ~/.hermes/*",
    "rm -rf ~/.hermes/profiles", "find ~/.hermes -delete", "rm -rf ~/",
])  # fmt: skip
def test_removing_a_folder_that_holds_the_fence_is_refused(home: Path, command: str) -> None:
    """AUDIT-0284 F2: a call that may remove or replace a home, `~/.hermes`, its `hooks`,
    `plugins` or `profiles`, or a profile folder takes the fence with it, in either regime."""
    (home / ".hermes/plugins/kgme-fence").mkdir(parents=True)
    (home / ".hermes/profiles/swag/plugins").mkdir(parents=True)
    for v in run_both(home, "terminal", {"command": command, "workdir": str(thesis(home))}):
        assert not v.allow and "holds the fence's own files" in v.reason, (command, v.reason)
    code = f"import shutil; shutil.rmtree('{home}/.hermes')"
    assert not run_out(home, "execute_code", {"code": code}).allow
    entry = patch_delete(f"{home}/.hermes/plugins")
    for v in run_both(home, "patch", entry):
        assert not v.allow, v.reason


def patch_delete(path: str) -> dict:
    """Pure: `patch` arguments whose one V4A operation deletes `path`."""
    text = f"*** Begin Patch\n*** Delete File: {path}\n*** End Patch\n"
    return {"mode": "patch", "patch": text}


@pytest.mark.blocking
@pytest.mark.parametrize("command", [
    "ls ~", "cat ~/.hermes/x", "ls -la ~/.hermes/plugins", "du -sh ~", "cd ~", "cd ~/.hermes",
    "rm -rf ~/scratch", "rm -f ~/.hermes/x.log", "python x.py",
])  # fmt: skip
def test_reading_a_folder_that_holds_the_fence_is_allowed(home: Path, command: str) -> None:
    v = run_term(home, command)
    assert v.allow and v.args is None, (command, v.reason)
    assert run_out(home, "execute_code", {"code": "print(10 // 2, 'a/b'.split('/'))"}).allow
