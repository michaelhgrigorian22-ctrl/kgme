import json
import subprocess
from pathlib import Path

import pytest
from sessiontools import GUARDED, SETTINGS, run_git, write_checkout, write_workspace

from kgme import events, session, session_logic
from tests import test_guard_outputs as guarded

pytestmark = pytest.mark.blocking

fx = guarded.fx
HANDOFF = "HANDOFF-9047"
RULES = "docs/rules.md"
DOCS_LINE = "Edit(/docs/*.md)"
DENY = [
    "Bash(rm -rf *)",
    "Read(/elsewhere/secrets/**)",
    "Edit(/CLAUDE.md)",
    DOCS_LINE,
    "Edit(/docs/adr/**)",
    "Edit(/memory/notes/**)",
    "Edit(/control/**)",
]
HUMAN = ["CLAUDE.md", "docs/*.md", "docs/adr", "memory/notes", "control"]
FILES = {
    "docs/charter.md": "charter\n",
    "docs/STATUS.md": "status\n",
    "docs/adr/ADR-001-x.md": "adr\n",
    "docs/adr/old/ADR-000-x.md": "adr\n",
    "memory/notes/n.md": "note\n",
    ".gitignore": "logs/\ndocs/ignored.md\n",
}


def handoff_text(outputs: str) -> str:
    return f"---\nid: {HANDOFF}\nstatus: open\nfrom: michou\n---\n\n## Outputs\n{outputs}\n"


class Launcher:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outputs: str, deny: list):
        files = {**FILES, "docs/handoff/toy.md": handoff_text(outputs)}
        self.main, settings = write_checkout(tmp_path, files)
        self.policy = {**GUARDED, "permissions": {"deny": deny}}
        (self.main / ".claude/settings.json").write_text(json.dumps(self.policy))
        run_git(self.main, "commit", "-q", "-am", "policy")
        self.tree = write_workspace(self.main, tmp_path)
        self.settings = {
            **settings,
            "paths": {**SETTINGS["paths"], **guarded.SETTINGS["paths"]},
            "hooks": {**guarded.SETTINGS["hooks"], "human_paths": HUMAN},
        }
        monkeypatch.setattr(session, "read_claude_version", lambda: "toy")
        monkeypatch.chdir(self.tree)

    def start(self, level: str = "loose", task: str | None = None) -> tuple[str, dict]:
        launch, record = session.read_launch(
            level, HANDOFF, [], self.main, self.settings, events.new_ulid(), task
        )
        return launch.settings, record

    def deny(self, **more: str) -> list[str]:
        return json.loads(self.start(**more)[0])["permissions"]["deny"]


@pytest.fixture
def launcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    return lambda outputs, deny=DENY: Launcher(tmp_path, monkeypatch, outputs, list(deny))


def swapped(line: str, *instead: str) -> list[str]:
    at = DENY.index(line)
    return [*DENY[:at], *instead, *DENY[at + 1 :]]


def test_the_one_line_over_the_opened_path_becomes_a_line_for_each_other_file(launcher) -> None:
    toy = launcher(f"- `{RULES}`, `kgme/toy.py`")
    assert toy.deny() == swapped(DOCS_LINE, "Edit(/docs/STATUS.md)", "Edit(/docs/charter.md)")
    assert toy.start()[1]["opened"] == [RULES]


def test_untracked_ignored_and_workspace_files_are_denied_by_name_too(launcher) -> None:
    toy = launcher(f"- `{RULES}`")
    for name in ("docs/draft.md", "docs/ignored.md", RULES):
        (toy.main / name).write_text("x\n")
    (toy.tree / "docs/only-here.md").write_text("x\n")
    deny = toy.deny()
    for name in ("draft", "ignored", "only-here", "charter", "STATUS"):
        assert f"Edit(/docs/{name}.md)" in deny, name
    assert f"Edit(/{RULES})" not in deny and DOCS_LINE not in deny
    assert "Edit(/CLAUDE.md)" in deny


def test_a_line_for_one_file_goes_and_every_other_line_stays(launcher) -> None:
    assert launcher("- `CLAUDE.md`").deny() == [line for line in DENY if line != "Edit(/CLAUDE.md)"]


def test_a_folder_line_names_the_files_below_it_at_any_depth(launcher) -> None:
    toy = launcher("- `docs/adr/ADR-001-x.md`")
    assert toy.deny() == swapped("Edit(/docs/adr/**)", "Edit(/docs/adr/old/ADR-000-x.md)")


def test_two_opened_paths_under_one_line_are_both_left_out(launcher) -> None:
    toy = launcher(f"- `{RULES}`, `docs/charter.md`")
    assert toy.deny() == swapped(DOCS_LINE, "Edit(/docs/STATUS.md)")


@pytest.mark.parametrize(
    "outputs",
    ["- `kgme/toy.py`", "- `docs/audit/toy.md`", "- `docs/`", "- `docs/adr`", "- `docs/adr/`",
     "- `docs/*.md`", "- `docs/../CLAUDE.md`", "- `memory/notes/n.md`", "- `Memory/notes/n.md`",
     "- `MEMORY/Notes/new.md`", "- `memory/notes/`", "- `./memory/notes/n.md`"],
)  # fmt: skip
def test_without_an_opened_path_the_settings_are_byte_for_byte_the_same(
    launcher, outputs: str
) -> None:
    toy = launcher(outputs)
    text, record = toy.start()
    template = json.loads((toy.main / session.TEMPLATES / "loose.json").read_text())
    entries = tuple(session.loop_outputs.parse_outputs(handoff_text(outputs)))
    tmp = Path(session.tempfile.gettempdir()).resolve()
    expected = session.render(
        template, toy.tree, tmp, entries + session.loop_outputs.ALWAYS, toy.main
    )
    own = expected["permissions"].get("deny", [])
    expected["permissions"]["deny"] = list(dict.fromkeys([*own, *DENY]))
    expected["disableAllHooks"] = False
    command = f"{toy.main}/control/hooks/pre_tool_guard.sh"
    hook = {"matcher": "", "hooks": [{"type": "command", "command": command}]}
    expected["hooks"] = {"PreToolUse": [hook]}
    assert text == json.dumps(expected, indent=2, sort_keys=True) + "\n"
    assert "opened" not in record and "opening_error" not in record


def test_a_note_beside_an_opened_path_stays_denied(launcher) -> None:
    deny = launcher(f"- `{RULES}`, `memory/notes/n.md`").deny()
    assert "Edit(/memory/notes/**)" in deny and DOCS_LINE not in deny


def link_the_path(toy: Launcher, _: pytest.MonkeyPatch) -> None:
    (toy.tree / RULES).symlink_to(toy.tree / "memory/notes/n.md")


def double_the_handoff(toy: Launcher, _: pytest.MonkeyPatch) -> None:
    (toy.main / "docs/handoff/zz.md").write_text(handoff_text(f"- `{RULES}`"))


def break_a_handoff(toy: Launcher, _: pytest.MonkeyPatch) -> None:
    (toy.main / "docs/handoff/zz.md").write_bytes(b"\xff\xfe")


def name_a_file_oddly(toy: Launcher, _: pytest.MonkeyPatch) -> None:
    (toy.main / "docs/a[1].md").write_text("x\n")


def fail_the_listing(_: Launcher, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object) -> None:
        raise subprocess.CalledProcessError(128, "git")

    monkeypatch.setattr(session, "read_covered", fail)


def block_the_name(toy: Launcher, _: pytest.MonkeyPatch) -> None:
    toy.settings["hooks"]["blocklist"] = ["**/rules.md"]


@pytest.mark.parametrize(
    "doubt",
    [link_the_path, double_the_handoff, break_a_handoff, name_a_file_oddly, fail_the_listing,
     block_the_name],
)  # fmt: skip
def test_any_doubt_keeps_the_full_deny_list(launcher, monkeypatch, doubt) -> None:
    toy = launcher(f"- `{RULES}`")
    assert toy.deny() != DENY
    doubt(toy, monkeypatch)
    text, record = toy.start()
    assert json.loads(text)["permissions"]["deny"] == DENY
    assert record["opening_error"] and "opened" not in record


def test_a_doubt_about_one_path_keeps_the_line_of_another(launcher) -> None:
    toy = launcher(f"- `{RULES}`, `CLAUDE.md`")
    (toy.tree / RULES).mkdir()
    assert toy.deny() == DENY


@pytest.mark.parametrize("extra", ["Edit(/docs/rules.md)", "Edit(/docs/**)"])
def test_a_path_under_two_lines_is_not_opened(launcher, extra: str) -> None:
    assert launcher(f"- `{RULES}`", [*DENY, extra]).deny() == [*DENY, extra]


@pytest.mark.parametrize("line", ["Edit", "Edit(**/*.md)", "Edit(//r/docs/*.md)", "Edit(/**)"])
def test_a_line_of_another_form_is_always_carried(launcher, line: str) -> None:
    deny = launcher(f"- `{RULES}`", [line]).deny()
    assert deny == [line]


@pytest.mark.parametrize(
    "handoff,task,opened",
    [(RULES, RULES, True), (RULES, "kgme/toy.py", False), ("kgme/toy.py", RULES, False)],
)
def test_the_task_and_the_handoff_must_both_name_the_path(
    launcher, monkeypatch, handoff: str, task: str, opened: bool
) -> None:
    toy = launcher(f"- `{handoff}`")
    monkeypatch.setattr(session, "read_task_record", lambda *_: {"outputs": [task]})
    assert (toy.deny(task="rules") != DENY) is opened


def test_only_a_loose_launch_looks_for_an_opened_path(launcher, monkeypatch) -> None:
    toy = launcher(f"- `{RULES}`")
    monkeypatch.setattr(session, "read_opening", lambda *_: pytest.fail("looked"))
    for level in ("tight", "work"):
        assert "opened" not in toy.start(level=level)[1]


def test_the_guard_refuses_a_new_file_the_left_out_line_would_have_covered(
    fx, monkeypatch, capsys
) -> None:
    guarded.start(fx, monkeypatch, f"- `{RULES}`")
    assert guarded.ask(fx, monkeypatch, RULES) == 0
    assert guarded.ask(fx, monkeypatch, "docs/brand-new.md") == 2
    assert "outside HANDOFF-9148's Outputs" in capsys.readouterr().err


def test_a_line_covers_what_it_names_in_any_case_and_nothing_else() -> None:
    assert session_logic.covers(DOCS_LINE, "Docs/CHARTER.MD")
    assert session_logic.covers("Edit(/docs/adr/**)", "docs/adr/a/b.md")
    assert session_logic.covers("Edit(/CLAUDE.md)", "CLAUDE.md")
    for line, path in (
        (DOCS_LINE, "docs/adr/x.md"), (DOCS_LINE, "x/docs/a.md"), (DOCS_LINE, "docs/a.txt"),
        ("Read(/docs/*.md)", RULES), ("Edit(/docs/[a-z]*.md)", RULES), ("Edit(/*/*.md)", RULES),
    ):  # fmt: skip
        assert not session_logic.covers(line, path), (line, path)
