import fcntl
import os
from pathlib import Path

import pytest

from kgme import cli, config, land, land_undo, ledger, merge_rules, paths
from tests import test_land as toy
from tests import test_land_two as two

pytestmark = pytest.mark.blocking

fx = toy.fx
HANDOFF, GUARD = toy.HANDOFF, two.GUARD


def undo(fx: toy.Fixture, capsys, handoff: str = HANDOFF, check: str = "true") -> tuple[int, str]:
    capsys.readouterr()
    code = land_undo.run_undo(fx.main, fx.settings, handoff, check)
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def landed(fx: toy.Fixture, capsys, rel: str = "kgme/tool.py", text: str = "VALUE = 2\n") -> None:
    toy.build(fx, rel, text)
    if land.protected([rel]):
        two.second(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def code_tree(fx: toy.Fixture) -> str:
    return toy.git(fx.main, "ls-tree", "-r", "HEAD", "--", "kgme", "README.md", "tests")


def whole(fx: toy.Fixture) -> tuple[str, str, str]:
    return (*toy.state(fx), toy.git(fx.main, "diff", "HEAD", "--", ".", ":!logs"))


def notes(fx: toy.Fixture) -> list[str]:
    kept = ledger.read(toy.dirs(fx), stream="ledger")
    return [e["summary"] for e in kept if e["kind"] == "note" and e["job"] == f"land:{HANDOFF}"]


def test_undo_restores_the_earlier_tree_commits_and_pushes(fx: toy.Fixture, capsys) -> None:
    two.seed(fx, {GUARD: "LIMIT = 1\n", "kgme/gone.py": "OLD = 1\n"})
    before = code_tree(fx)
    toy.git(fx.tree, "rm", "--quiet", "kgme/gone.py")
    toy.write(fx.tree, "kgme/added.py", "NEW = 1\n")
    toy.git(fx.tree, "add", "--", "kgme/added.py")
    toy.git(fx.tree, "commit", "--quiet", "-m", "more")
    toy.reviewed(fx, toy.UNIT, two.patch_of(fx))
    toy.reviewed(fx, toy.UNIT, two.patch_of(fx), two.OTHER)
    landed(fx, capsys, GUARD, "LIMIT = 9\n")
    assert code_tree(fx) != before
    two.say_yes(fx, "undo")
    code, out = undo(fx, capsys)
    assert code == 0, out
    assert code_tree(fx) == before
    assert (fx.main / GUARD).read_text() == "LIMIT = 1\n"
    assert (fx.main / "kgme" / "gone.py").exists()
    assert not (fx.main / "kgme" / "added.py").exists()
    assert toy.git(fx.origin, "rev-parse", "main") == toy.git(fx.main, "rev-parse", "HEAD")
    assert notes(fx)[-1].startswith("undone=")
    again, said = undo(fx, capsys)
    assert again == 2, said
    assert "no landing" in said


def test_undo_without_a_yes_since_the_landing_is_refused(fx: toy.Fixture, capsys) -> None:
    two.say_yes(fx, "undo")
    landed(fx, capsys)
    two.say_yes(fx, "land")
    before = whole(fx)
    code, out = undo(fx, capsys)
    assert code == 2, out
    assert f"kgme yes undo {HANDOFF}" in out
    assert whole(fx) == before


def test_undo_on_a_conflict_changes_nothing(fx: toy.Fixture, capsys) -> None:
    two.seed(fx, {"kgme/tool.py": "VALUE = 1\n", "kgme/other.py": "OTHER = 1\n"})
    toy.build(fx, "kgme/other.py", "OTHER = 2\n")
    landed(fx, capsys)
    toy.write(fx.main, "kgme/tool.py", "VALUE = 3\n")
    toy.git(fx.main, "commit", "--quiet", "-m", "later work", "--", "kgme/tool.py")
    toy.write(fx.main, "README.md", "an unstaged edit of his\n")
    toy.write(fx.main, "his-notes.txt", "untracked\n")
    two.say_yes(fx, "undo")
    before = whole(fx)
    code, out = undo(fx, capsys)
    assert code == 1, out
    assert "did not apply" in out and "back as it was" in out
    assert whole(fx) == before
    assert (fx.main / "his-notes.txt").read_text() == "untracked\n"
    assert toy.git(fx.main, "rev-parse", "-q", "--verify", "REVERT_HEAD", check=False) == ""


def test_undo_with_a_red_check_changes_nothing(fx: toy.Fixture, capsys) -> None:
    landed(fx, capsys)
    toy.write(fx.main, "README.md", "an unstaged edit of his\n")
    two.say_yes(fx, "undo")
    before = whole(fx)
    code, out = undo(fx, capsys, check="false")
    assert code == 1, out
    assert "red" in out and "back as it was" in out
    assert whole(fx) == before
    assert (fx.main / "kgme" / "tool.py").exists()
    assert toy.git(fx.main, "rev-parse", "-q", "--verify", "REVERT_HEAD", check=False) == ""
    assert not [n for n in notes(fx) if n.startswith("undone=")]


def test_undo_keeps_the_report_its_handoff_names(fx: toy.Fixture, capsys) -> None:
    own = "docs/audit/2026-12-14-toy.md"
    report = (
        f"---\nid: AUDIT-0950\ntype: report\nhandoff: {HANDOFF}\n"
        "created: 2026-12-14T11:00:00-08:00\n---\n\n# The toy\n"
    )
    toy.build(fx, own, report)
    landed(fx, capsys)
    two.say_yes(fx, "undo")
    code, out = undo(fx, capsys)
    assert code == 0, out
    assert (fx.main / own).read_text() == report
    assert not (fx.main / "kgme" / "tool.py").exists()


def test_undo_over_a_local_edit_of_the_same_file_is_refused(fx: toy.Fixture, capsys) -> None:
    landed(fx, capsys)
    toy.write(fx.main, "kgme/tool.py", "VALUE = 'his'\n")
    two.say_yes(fx, "undo")
    code, out = undo(fx, capsys)
    assert code == 2, out
    assert "kgme/tool.py" in out
    assert (fx.main / "kgme" / "tool.py").read_text() == "VALUE = 'his'\n"


def test_safety_landings_are_undone_newest_first(fx: toy.Fixture, capsys) -> None:
    landed(fx, capsys, GUARD, "LIMIT = 1\n")
    older = toy.git(fx.main, "log", "--merges", "-1", "--format=%P").split()[1]
    side = fx.main.parent / "side"
    toy.git(fx.main, "worktree", "add", "--quiet", "-b", "side", str(side), "main")
    toy.write(side, "control/x.sh", "true\n")
    toy.git(side, "add", "--", "control/x.sh")
    toy.git(side, "commit", "--quiet", "-m", "later safety work")
    head = toy.git(side, "rev-parse", "HEAD")
    toy.git(fx.main, "merge", "--quiet", "--no-ff", "-m", "later", "side")
    later = land_undo.make("note", "", "HANDOFF-0901", land.merged_note(head, "side"))
    ledger.append(later, toy.dirs(fx))
    two.say_yes(fx, "undo")
    before = whole(fx)
    code, out = undo(fx, capsys)
    assert code == 2, out
    assert "HANDOFF-0901" in out and "first" in out
    assert whole(fx) == before
    two.say_yes(fx, "undo", "HANDOFF-0901")
    assert undo(fx, capsys, "HANDOFF-0901")[0] == 0
    code, out = undo(fx, capsys)
    assert code == 0, out
    assert older[:12] in notes(fx)[-1]


def test_a_landing_already_reverted_by_hand_is_recorded_as_undone(fx: toy.Fixture, capsys) -> None:
    landed(fx, capsys)
    merged = toy.git(fx.main, "log", "--merges", "-1", "--format=%H")
    toy.git(fx.main, "revert", "--no-edit", "-m", "1", merged)
    two.say_yes(fx, "undo")
    before = whole(fx)
    code, out = undo(fx, capsys)
    assert code == 0, out
    assert "nothing of it was left" in out
    assert whole(fx)[1:] == before[1:]
    assert undo(fx, capsys)[0] == 2


def test_undo_runs_the_rules_on_main_and_waits_for_the_lock(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    landed(fx, capsys)
    two.say_yes(fx, "undo")
    before = whole(fx)
    with monkeypatch.context() as patched:
        patched.setattr(paths, "root", lambda: Path("/elsewhere"))
        code, out = undo(fx, capsys)
        assert code == 2 and "the rules on main" in out
    monkeypatch.setattr(land_undo, "LOCK_WAIT", 0)
    held = os.open(merge_rules.read_merge_lock(fx.main), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(held, fcntl.LOCK_EX)
        code, out = undo(fx, capsys)
    finally:
        os.close(held)
    assert code == 2 and "merge lock" in out
    assert whole(fx) == before


def test_an_undo_interrupted_in_its_check_puts_the_tree_back(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    landed(fx, capsys)
    two.say_yes(fx, "undo")
    before = whole(fx)

    def interrupted(*_args):
        raise KeyboardInterrupt

    monkeypatch.setattr(land_undo, "run_check", interrupted)
    with pytest.raises(KeyboardInterrupt):
        undo(fx, capsys)
    assert whole(fx) == before


def test_a_yes_to_land_does_not_outlive_an_undo(fx: toy.Fixture, capsys) -> None:
    two.seed(fx, {"kgme.toml": two.TOML})
    two.say_yes(fx)
    note = land.undone_note("a" * 40, "b" * 40)
    ledger.append(land_undo.make("note", "", HANDOFF, note), toy.dirs(fx))
    toy.build(fx, "kgme.toml", two.HELD["budget"])
    two.second(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "his yes is needed" in out
    two.say_yes(fx)
    assert toy.land_now(fx, capsys)[0] == 0


def test_an_undone_head_is_not_called_landed(fx: toy.Fixture, capsys) -> None:
    landed(fx, capsys)
    two.say_yes(fx, "undo")
    assert undo(fx, capsys)[0] == 0
    before = whole(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2, out
    assert "was undone" in out and "fresh branch" in out
    assert whole(fx) == before


def test_one_yes_undoes_one_landing(fx: toy.Fixture, capsys) -> None:
    earlier = land_undo.make("note", "", HANDOFF, land.merged_note("a" * 40, "crew/x"))
    ledger.append(earlier, toy.dirs(fx))
    landed(fx, capsys)
    two.say_yes(fx, "undo")
    assert undo(fx, capsys)[0] == 0
    code, out = undo(fx, capsys)
    assert code == 2 and f"kgme yes undo {HANDOFF}" in out


def test_kgme_land_undo_reaches_the_run(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(config, "read_config", lambda *a, **k: fx.settings)
    monkeypatch.setattr(land_undo, "run_undo", lambda b, s, h: calls.append(h) or 0)
    assert cli.main(["land", "undo", HANDOFF]) == 0
    assert calls == [HANDOFF]
