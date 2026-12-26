import io
import json
import os
from dataclasses import dataclass
from pathlib import Path

import pytest

from kgme import events, ledger, loop_outputs, paths
from kgme.hooks import common, guard, pre_tool_guard

pytestmark = pytest.mark.blocking

HANDOFF = "HANDOFF-9148"
RULES = "docs/rules.md"
SETTINGS = {
    "paths": {
        "vault": "memory",
        "ledger_dir": "logs/ledger",
        "trace_dir": "logs/trace",
        "scratch_dir": "logs/scratch",
        "handoff_dir": "docs/handoff",
        "tier1_paths": ["elsewhere/tier1"],
    },
    "hooks": {
        "blocklist": ["elsewhere/secrets"],
        "human_paths": ["CLAUDE.md", "docs/*.md", "docs/adr", "memory/notes", "control"],
        "read_only_tools": ["Read"],
        "allow_outside": [],
    },
}


@dataclass
class Fixture:
    main: Path
    tree: Path
    places: common.Places


def handoff_text(outputs: str, status: str = "open", author: str = "michou") -> str:
    return (
        f"---\nid: {HANDOFF}\ntype: handoff\nfrom: {author}\nstatus: {status}\n---\n\n"
        f"# A toy\n\n## Outputs\n{outputs}\n"
    )


@pytest.fixture
def fx(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fixture:
    main, tree = tmp_path.resolve() / "brain", tmp_path.resolve() / "work"
    for folder in (main / "docs/handoff/done", tree / "docs/adr", tree / "control"):
        folder.mkdir(parents=True)
    (tree / "memory/notes").mkdir(parents=True)
    for name in ("CLAUDE.md", RULES, "docs/adr/ADR-001-x.md", "memory/notes/n.md"):
        (tree / name).write_text("words\n")
    streams = ledger.Dirs(main / "logs/ledger", main / "logs/trace", frozenset({"Read"}))
    scratch = main / "logs/scratch"
    places = common.Places(streams, scratch, scratch / "payloads", main)
    monkeypatch.setattr(common, "read_places", lambda argv: (places, SETTINGS))
    monkeypatch.setattr(paths, "root", lambda: tree)
    monkeypatch.delenv("KGME_GUARD_ROOT", raising=False)
    monkeypatch.delenv("KGME_LOOP_PARENT", raising=False)
    monkeypatch.chdir(tree)
    return Fixture(main, tree, places)


def start(
    fx: Fixture,
    monkeypatch: pytest.MonkeyPatch,
    outputs: str,
    level: str = "loose",
    listed: str | None = None,
    text: str | None = None,
) -> None:
    run = events.new_ulid()
    toy = fx.main / "docs/handoff/toy.md"
    toy.write_text(handoff_text(outputs) if text is None else text)
    task = handoff_text(outputs if listed is None else listed)
    _, digest = loop_outputs.write_outputs(fx.main, fx.places.scratch, HANDOFF, run, task)
    if level:
        note = events.make_event(
            source="kgme", actor="kgme.session", kind="note", job="session",
            key=f"session:{level}", run_id=run, summary=f"session {level}",
        )  # fmt: skip
        ledger.append(note, fx.places.streams)
    monkeypatch.setenv(loop_outputs.ENV_HANDOFF, HANDOFF)
    monkeypatch.setenv(loop_outputs.ENV_RUN, run)
    monkeypatch.setenv(loop_outputs.ENV_SHA, digest)


def ask(
    fx: Fixture, monkeypatch: pytest.MonkeyPatch, path: str, cwd: Path | None = None, **more: str
) -> int:
    call = {
        "session_id": "s-1",
        "tool_name": "Edit",
        "tool_input": {"file_path": path, "old_string": "a", "new_string": "b", **more},
        "tool_use_id": f"toolu_{events.new_ulid()}",
        "cwd": str(cwd or fx.tree),
    }
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(call)))
    return pre_tool_guard.main(["--project", str(fx.tree)])


def test_the_exact_path_an_open_handoff_names_is_opened(fx, monkeypatch, capsys) -> None:
    start(fx, monkeypatch, "- `CLAUDE.md`, `docs/rules.md`, `kgme/x.py`")
    for path in ("CLAUDE.md", RULES, str(fx.tree / RULES), "kgme/x.py"):
        assert ask(fx, monkeypatch, path) == 0, capsys.readouterr().err
    assert ask(fx, monkeypatch, "docs/adr/ADR-001-x.md") == 2
    assert ask(fx, monkeypatch, "control/hook.sh") == 2


def test_a_new_file_at_the_exact_path_is_opened(fx, monkeypatch) -> None:
    (fx.tree / RULES).unlink()
    start(fx, monkeypatch, "- `docs/rules.md`")
    assert ask(fx, monkeypatch, RULES) == 0


def test_with_no_handoff_a_human_path_stays_closed(fx, monkeypatch) -> None:
    for name in (loop_outputs.ENV_HANDOFF, loop_outputs.ENV_RUN, loop_outputs.ENV_SHA):
        monkeypatch.delenv(name, raising=False)
    assert ask(fx, monkeypatch, "CLAUDE.md") == 2


@pytest.mark.parametrize("level", ["", "work", "tight", "crew", "cheap"])
def test_only_a_loose_session_gets_the_path(fx, monkeypatch, capsys, level: str) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`", level=level)
    assert ask(fx, monkeypatch, RULES) == 2
    assert "one loose session" in capsys.readouterr().err


@pytest.mark.parametrize("outputs", ["- `docs/`", "- `docs/*.md`", "- `docs`", "- `./docs/`"])
def test_a_folder_or_a_glob_opens_nothing(fx, monkeypatch, outputs: str) -> None:
    start(fx, monkeypatch, outputs)
    assert ask(fx, monkeypatch, RULES) == 2


def test_the_run_and_the_handoff_must_both_name_the_path(fx, monkeypatch, capsys) -> None:
    start(fx, monkeypatch, "- `docs/`", listed="- `docs/rules.md`")
    assert ask(fx, monkeypatch, RULES) == 2
    assert "do not name docs/rules.md" in capsys.readouterr().err
    start(fx, monkeypatch, "- `docs/rules.md`", listed="- `docs/`")
    assert ask(fx, monkeypatch, RULES) == 2


CLOSED = {
    "done": handoff_text("- `docs/rules.md`", status="done"),
    "proposed": handoff_text("- `docs/rules.md`", status="proposed"),
    "by-an-agent": handoff_text("- `docs/rules.md`", author="claude-code"),
    "no-frontmatter": f"{HANDOFF}\n\n## Outputs\n- `docs/rules.md`\n",
    "broken-yaml": f"---\nid: {HANDOFF}\nstatus: [open\n---\n\n## Outputs\n- `docs/rules.md`\n",
    "another-id": handoff_text("- `docs/rules.md`").replace(f"id: {HANDOFF}", "id: HANDOFF-9149"),
    "no-outputs": handoff_text("").replace("## Outputs", "## Results\n- `docs/rules.md`"),
    "empty": "",
}


@pytest.mark.parametrize("name", CLOSED)
def test_a_handoff_that_is_not_open_and_readable_opens_nothing(fx, monkeypatch, name: str) -> None:
    start(fx, monkeypatch, "", listed="- `docs/rules.md`", text=CLOSED[name])
    assert ask(fx, monkeypatch, RULES) == 2


def test_the_path_closes_when_the_handoff_does(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`")
    toy = fx.main / "docs/handoff/toy.md"
    assert ask(fx, monkeypatch, RULES) == 0
    toy.rename(toy.parent / "done/toy.md")
    assert ask(fx, monkeypatch, RULES) == 2


def test_an_unreadable_a_linked_and_a_doubled_handoff_open_nothing(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`")
    toy = fx.main / "docs/handoff/toy.md"
    good = toy.read_text()
    toy.write_bytes(good.encode() + b"\xff\xfe")
    assert ask(fx, monkeypatch, RULES) == 2
    toy.unlink()
    (fx.main / "elsewhere.md").write_text(good)
    toy.symlink_to(fx.main / "elsewhere.md")
    assert ask(fx, monkeypatch, RULES) == 2
    toy.unlink()
    toy.write_text(good)
    assert ask(fx, monkeypatch, RULES) == 0
    (toy.parent / "again.md").write_text(handoff_text("- `docs/rules.md`", status="done"))
    assert ask(fx, monkeypatch, RULES) == 2


def test_the_workspaces_own_copy_of_the_handoff_counts_for_nothing(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `kgme/x.py`", listed="- `docs/rules.md`")
    (fx.tree / "docs/handoff").mkdir()
    (fx.tree / "docs/handoff/toy.md").write_text(handoff_text("- `docs/rules.md`"))
    assert ask(fx, monkeypatch, RULES) == 2


@pytest.mark.parametrize(
    "path",
    ["./docs/rules.md", "docs//rules.md", "docs/../docs/rules.md", "docs/Rules.md", "Docs/rules.md",
     "docs/adr/../rules.md", "docs/rules.md/", "DOCS/RULES.MD"],
)  # fmt: skip
def test_a_second_spelling_of_the_path_is_refused(fx, monkeypatch, path: str) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`")
    assert ask(fx, monkeypatch, path) == 2
    assert ask(fx, monkeypatch, f"{fx.tree}/{path}") == 2


def test_an_output_spelled_unlike_the_disk_is_refused(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `docs/Rules.md`, `claude.md`")
    for path in ("docs/Rules.md", "claude.md"):
        if (fx.tree / path).exists():
            assert ask(fx, monkeypatch, path) == 2


def test_the_same_words_from_another_folder_are_another_path(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`")
    assert ask(fx, monkeypatch, RULES, cwd=fx.tree / "docs") == 2
    assert ask(fx, monkeypatch, RULES, notebook_path="docs/adr/ADR-001-x.md") == 2


def test_a_link_is_refused_at_the_path_and_above_it(fx, monkeypatch) -> None:
    start(fx, monkeypatch, "- `docs/rules.md`, `control/rules.sh`")
    target = fx.tree / RULES
    target.unlink()
    target.symlink_to(fx.tree / "CLAUDE.md")
    assert ask(fx, monkeypatch, RULES) == 2
    target.unlink()
    os.link(fx.tree / "CLAUDE.md", target)
    assert ask(fx, monkeypatch, RULES) == 2
    (fx.tree / "control").rmdir()
    (fx.tree / "control").symlink_to(fx.tree / "docs")
    assert ask(fx, monkeypatch, "control/rules.sh") == 2


def test_a_folder_that_stands_at_the_path_is_refused(fx, monkeypatch) -> None:
    (fx.tree / RULES).unlink()
    (fx.tree / RULES).mkdir()
    start(fx, monkeypatch, "- `docs/rules.md`")
    assert ask(fx, monkeypatch, RULES) == 2


@pytest.mark.parametrize("path", ["memory/notes/n.md", "Memory/notes/n.md", "MEMORY/Notes/n.md"])
def test_memory_stays_closed_whatever_a_handoff_says(fx, monkeypatch, path: str) -> None:
    start(fx, monkeypatch, f"- `{path}`")
    assert ask(fx, monkeypatch, path) == 2


def test_the_pure_rule_opens_one_path_and_no_other() -> None:
    root = Path("/r")
    entries = ("docs/rules.md", "docs/", "tests/", "../up.md", "/etc/x.md")
    assert guard.exact_entry("docs/rules.md", root, entries) == "docs/rules.md"
    assert guard.exact_entry("/r/docs/rules.md", root, entries) == "docs/rules.md"
    for raw in ("docs/", "docs/other.md", "../up.md", "/etc/x.md", "/r//docs/rules.md", ""):
        assert guard.exact_entry(raw, root, entries) is None, raw
    assert guard.is_never_opened("Memory/x.md", ("memory",))
    assert not guard.is_never_opened("docs/memory.md", ("memory",))


def test_a_refusal_says_why_the_path_was_not_opened(fx, monkeypatch, capsys) -> None:
    start(fx, monkeypatch, "", listed="- `docs/rules.md`", text=CLOSED["done"])
    assert ask(fx, monkeypatch, RULES) == 2
    assert "HANDOFF-9148 is done" in capsys.readouterr().err
