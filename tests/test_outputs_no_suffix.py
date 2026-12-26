import json
from pathlib import Path

import pytest

from kgme import loop_outputs, paths, session_logic
from kgme.adapters.claude import ClaudeAdapter
from kgme.checks.plan import is_allowed
from kgme.crew import Task

TEMPLATE = paths.root() / session_logic.TEMPLATES / "loose.json"
WORKSPACE = Path("/work/handoff-9159-suffix")
OTHER = "kgme/toy.py"


def render_loose(*outputs: str) -> dict:
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    entries = outputs + loop_outputs.ALWAYS
    return session_logic.render(template, WORKSPACE, Path("/t"), entries, Path("/main"))


def read_rules(*outputs: str) -> list[str]:
    return render_loose(*outputs)["permissions"]["allow"]


def forms(path: str) -> tuple[str, str]:
    return path, f"{WORKSPACE}/{path}"


def commands(path: str) -> tuple[str, str]:
    return f"git add -- {path}", f'git commit --only {path} -m "crew: suffix"'


@pytest.mark.blocking
@pytest.mark.parametrize("name", ["Makefile", "kgme/Makefile"])
def test_a_listed_name_is_staged_committed_and_edited_as_one_exact_path(name):
    rules = read_rules(name, OTHER)
    for form in forms(name):
        for command in commands(form):
            assert is_allowed(command, rules), command
        for command in (*commands(f"{form}/x"), *commands(f"{form}2")):
            assert not is_allowed(command, rules), command
    assert f"Edit(/{WORKSPACE}/{name})" in rules
    assert f"Edit(/{WORKSPACE}/{name}/**)" not in rules


@pytest.mark.blocking
def test_naming_the_makefile_adds_its_own_five_rules_and_one_writable_path():
    without, named = render_loose(OTHER), render_loose(OTHER, "Makefile")
    absolute = f"{WORKSPACE}/Makefile"
    before, after = without["permissions"].pop("allow"), named["permissions"].pop("allow")
    assert [rule for rule in after if rule not in before] == [
        f"Edit(/{absolute})",
        "Bash(git add -- Makefile)",
        f"Bash(git add -- {absolute})",
        "Bash(git commit --only Makefile -m *)",
        f"Bash(git commit --only {absolute} -m *)",
    ]
    assert [rule for rule in after if rule in before] == before
    writable = without["sandbox"]["filesystem"].pop("allowWrite")
    widened = named["sandbox"]["filesystem"].pop("allowWrite")
    assert sorted(widened) == sorted([*writable, absolute])
    assert named == without


@pytest.mark.blocking
def test_a_handoff_that_does_not_name_the_makefile_is_refused_it():
    rules = read_rules(OTHER)
    for form in forms("Makefile"):
        for command in commands(form):
            assert not is_allowed(command, rules), command
    assert not any("Makefile" in rule for rule in rules)


@pytest.mark.blocking
@pytest.mark.parametrize("entry", ["kgme/checks", "kgme/checks/", "Makefile/", "kgme/Makefile/"])
def test_a_folder_entry_keeps_its_prefix_rules(entry):
    rules = read_rules(entry)
    for form in forms(entry.rstrip("/")):
        for command in commands(f"{form}/x"):
            assert is_allowed(command, rules), command
        for command in commands(form):
            assert not is_allowed(command, rules), command


@pytest.mark.blocking
@pytest.mark.parametrize(
    "entry",
    ["makefile", "MAKEFILE", "Makefile2", "xMakefile", "Makefile/x", "Makefile/.", "LICENSE"],
)
def test_any_other_name_without_a_suffix_is_still_a_folder(entry):
    assert session_logic.is_folder(entry)


@pytest.mark.blocking
def test_every_bare_name_the_outputs_parser_keeps_is_a_file_to_the_renderer():
    assert [name for name in loop_outputs.BARE_NAMES if session_logic.is_folder(name)] == []


@pytest.mark.blocking
def test_the_answer_never_depends_on_the_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Makefile").mkdir()
    (tmp_path / "LICENSE").write_text("text\n", encoding="utf-8")
    assert not session_logic.is_folder("Makefile")
    assert session_logic.is_folder("LICENSE")


@pytest.mark.blocking
def test_the_builder_is_told_the_commands_its_rules_allow():
    task = Task("HANDOFF-9159", "suffix", ("Makefile", OTHER), "true", "claude", "")
    request = ClaudeAdapter().request(task, "docs/handoff/toy.md", main="/main")
    message = '-m "crew: suffix (HANDOFF-9159)"'
    told = ("git add -- Makefile", f"git commit --only Makefile {message}")
    rules = read_rules(*task.outputs)
    for command in told:
        assert f"`{command}`" in request
        assert is_allowed(command, rules)
    assert "Makefile/<file>" not in request
