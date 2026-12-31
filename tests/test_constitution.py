import subprocess
from pathlib import Path

import pytest
from sessiontools import launched, write_checkout, write_workspace

from kgme import coherence, config, constitution, loop, session, session_read, vault
from kgme.adapters.claude import ClaudeAdapter
from kgme.crew import Task
from kgme.hooks import guard
from tests import test_guard_outputs as guarded

pytestmark = pytest.mark.blocking

fx = guarded.fx
NEW, OLD = "AGENTS.md", "CLAUDE.md"
LAYOUTS = [(OLD, NEW), (NEW, OLD)]
MAP = "## Repository map\n\n```\ndocs/   documents\nkgme/   the package\nghost/   nothing\n```\n"
TEXT = f"# The constitution: é\r\nSee `kgme/gone.py`.\n\n{MAP}"
BODY = TEXT.encode()
GUARDED = b'[hooks]\nhuman_paths = ["CLAUDE.md", "AGENTS.md"]\n'
UNGUARDED = b'[hooks]\nhuman_paths = ["CLAUDE.md"]\n'
layouts = pytest.mark.parametrize(("file", "link"), LAYOUTS, ids=["today", "swapped"])


def git(repo: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *argv],
        cwd=repo, check=True, capture_output=True, timeout=30,
    )  # fmt: skip


def write_commit(base: Path, regular: dict[str, bytes], links: dict[str, str]) -> Path:
    if not (base / ".git").exists():
        base.mkdir(parents=True, exist_ok=True)
        git(base, "init", "-q", "-b", "main")
    for name in (NEW, OLD):
        (base / name).unlink(missing_ok=True)
    for name, data in regular.items():
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        (base / name).write_bytes(data)
    for name, target in links.items():
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        (base / name).symlink_to(target)
    git(base, "add", "-A")
    git(base, "commit", "-q", "--allow-empty", "-m", "layout")
    return base


def write_tree(base: Path, regular: dict[str, bytes], links: dict[str, str]) -> Path:
    more = {"kgme.toml": GUARDED, "docs/README.md": b"Index.\n", "kgme/x.py": b""}
    return write_commit(base, {**more, **regular}, links)


def findings(base: Path) -> list[coherence.Finding]:
    return coherence.check_tree(*vault.read_coherence_inputs(base))


def layout_findings(base: Path) -> list[tuple[str, str]]:
    return [(f.path, f.cls) for f in findings(base) if f.rule == "coherence-constitution"]


@layouts
def test_a_loose_run_carries_the_whole_text_byte_for_byte(
    tmp_path: Path, monkeypatch, file: str, link: str
) -> None:
    base, settings = write_checkout(tmp_path)
    write_commit(base, {file: BODY}, {link: file})
    monkeypatch.setattr(session, "read_claude_version", lambda: "toy")
    monkeypatch.chdir(write_workspace(base, tmp_path))
    code, calls = launched(base, settings, "loose", "HANDOFF-9047")
    assert code == 0
    argv = calls[0][1]
    carried = Path(argv[argv.index("--append-system-prompt-file") + 1]).read_bytes()
    assert carried[: len(BODY)] == BODY


@layouts
def test_carried_names_the_regular_file(tmp_path: Path, file: str, link: str) -> None:
    base = write_commit(tmp_path / "repo", {file: BODY}, {link: file})
    _, record = session_read.read_carried_prompt(base, base, guarded.SETTINGS, None)
    assert record["carried"][0] == file and link not in record["carried"]


@layouts
def test_the_commit_is_read_not_the_working_tree(tmp_path: Path, file: str, link: str) -> None:
    base = write_commit(tmp_path / "repo", {file: BODY}, {link: file})
    (base / file).write_text("an uncommitted edit\n")
    assert constitution.read_from_commit(base) == (file, TEXT)
    assert constitution.read_from_disk(base) == (file, "an uncommitted edit\n")


@pytest.mark.parametrize(
    ("regular", "links", "reason"),
    [
        ({}, {}, "neither"),
        ({}, {NEW: OLD, OLD: NEW}, "neither"),
        ({NEW: b"one\n", OLD: b"two\n"}, {}, "both"),
    ],
    ids=["none", "only links", "two that differ"],
)
def test_no_file_or_two_that_differ_is_refused(
    tmp_path: Path, regular: dict, links: dict, reason: str
) -> None:
    base = write_tree(tmp_path / "repo", regular, links)
    for read in (
        constitution.read_from_commit,
        constitution.read_from_disk,
        session_read.read_committed_claude_md,
        vault.read_coherence_inputs,
    ):
        with pytest.raises(ValueError, match=reason) as refused:
            read(base)
        assert NEW in str(refused.value) and OLD in str(refused.value)


def test_two_regular_files_with_one_text_are_the_new_name(tmp_path: Path) -> None:
    base = write_commit(tmp_path / "repo", {NEW: BODY, OLD: BODY}, {})
    assert constitution.read_from_commit(base) == (NEW, TEXT)
    assert constitution.read_from_disk(base)[0] == NEW


@layouts
def test_a_builder_whose_outputs_do_not_name_it_may_not_edit_it(
    fx, monkeypatch, capsys, file: str, link: str
) -> None:
    (fx.tree / OLD).unlink()
    (fx.tree / file).write_text("words\n")
    (fx.tree / link).symlink_to(file)
    guarded.start(fx, monkeypatch, "- `kgme/x.py`")
    assert guarded.ask(fx, monkeypatch, "kgme/x.py") == 0, capsys.readouterr().err
    for name in (NEW, OLD):
        assert guarded.ask(fx, monkeypatch, name) == 2
        assert "outside HANDOFF-9148's Outputs" in capsys.readouterr().err


@layouts
def test_the_guard_holds_it_as_a_human_path_with_no_handoff(
    tmp_path: Path, file: str, link: str
) -> None:
    base = write_commit(tmp_path.resolve() / "repo", {file: BODY}, {link: file})
    human = tuple(config.read_config()["hooks"]["human_paths"])
    for name in (NEW, OLD):
        call = {"file_path": name, "old_string": "a", "new_string": "b"}
        decision = guard.decide("Edit", call, base, base, [], [], [], human_paths=human)
        assert not decision.allowed and "human-authored" in decision.reason, name


@pytest.mark.parametrize(
    ("regular", "links", "found"),
    [
        ({NEW: BODY}, {OLD: NEW}, []),
        ({NEW: BODY}, {}, []),
        ({NEW: BODY}, {OLD: NEW, "docs/CLAUDE.md": "../AGENTS.md"}, []),
        ({NEW: BODY, OLD: BODY}, {}, [(OLD, "blocking")]),
        ({NEW: BODY}, {OLD: "docs/README.md"}, [(OLD, "blocking")]),
        ({NEW: BODY, "docs/CLAUDE.md": b"x\n"}, {OLD: NEW}, [("docs/CLAUDE.md", "blocking")]),
        ({OLD: BODY}, {NEW: OLD}, []),
        ({OLD: BODY, "docs/CLAUDE.md": b"x\n"}, {NEW: OLD}, []),
        ({OLD: BODY}, {}, []),
    ],
    ids=[
        "linked",
        "absent",
        "linked below",
        "regular at the root",
        "linked elsewhere",
        "regular below",
        "today",
        "today with one below",
        "today alone",
    ],
)
def test_after_the_swap_a_regular_claude_md_is_blocking(
    tmp_path: Path, regular: dict, links: dict, found: list
) -> None:
    assert layout_findings(write_tree(tmp_path / "repo", regular, links)) == found


@pytest.mark.parametrize(
    ("file", "link", "found"),
    [(NEW, OLD, [("kgme.toml", "blocking")]), (OLD, NEW, [])],
    ids=["swapped", "today"],
)
def test_after_the_swap_human_paths_must_name_agents_md(
    tmp_path: Path, file: str, link: str, found: list
) -> None:
    base = write_tree(tmp_path / "repo", {file: BODY, "kgme.toml": UNGUARDED}, {link: file})
    assert layout_findings(base) == found


def test_an_untracked_claude_md_below_is_not_found(tmp_path: Path) -> None:
    base = write_tree(tmp_path / "repo", {NEW: BODY}, {OLD: NEW})
    (base / "docs" / OLD).write_text("x\n")
    assert layout_findings(base) == []


@layouts
def test_the_map_and_path_checks_find_the_same(tmp_path: Path, file: str, link: str) -> None:
    base = write_tree(tmp_path / "repo", {file: BODY}, {link: file})
    assert [(f.path, f.rule, f.message) for f in findings(base)] == [
        (file, "coherence-path", "`kgme/gone.py` does not resolve"),
        (file, "coherence-map", "map lists `ghost/`, which neither exists nor is marked later"),
    ]
    documents = [rel for rel, _ in vault.read_coherence_inputs(base)[1]]
    assert documents == [file, "docs/README.md"]


@layouts
def test_a_missing_map_names_the_regular_file(tmp_path: Path, file: str, link: str) -> None:
    base = write_tree(tmp_path / "repo", {file: b"No map.\n"}, {link: file})
    assert [(f.path, f.message) for f in findings(base)] == [(file, "no repository map found")]


def test_what_a_builder_is_told_says_agents_md(tmp_path: Path) -> None:
    task = Task("HANDOFF-9047", "toy", ("kgme/x.py",), "true", description="Build it.")
    folder = tmp_path / "docs" / "handoff"
    folder.mkdir(parents=True)
    text = guarded.handoff_text("- `kgme/x.py`", status="done")
    (folder / "toy.md").write_text(text)
    with pytest.raises(ValueError) as refused:
        session_read.read_handoff(tmp_path, guarded.SETTINGS, guarded.HANDOFF)
    for said in (
        loop.execution_request("HANDOFF-9047", "docs/handoff/toy.md"),
        ClaudeAdapter().request(task, "docs/handoff/toy.md"),
        str(refused.value),
    ):
        assert NEW in said and OLD not in said
