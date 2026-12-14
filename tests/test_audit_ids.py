import fnmatch
import json
import multiprocessing
import os
import subprocess
from pathlib import Path

import pytest

from kgme import audit_ids, cli, config, ledger, lint, paths, review_io, review_run, workspace
from tests.test_review import SAMPLE
from tests.test_review_run import fake_codex

ROOT = paths.root()
PROCESSES = 8
EACH = 25
LESSONS = (
    "# lessons: kgme-builder\n"
    "- **A refusal is a correction, not a stop.** Read it, rerun the command in the exact form "
    "your first line gives, and continue: the level matches those forms and no other.\n"
    "- **The review command on your first line is the route.** A session that ends without "
    "running it is an error, whatever it built.\n"
)
COMMAND = "uv run --frozen --project {main} kgme review audit-id"


def dirs_in(root: Path) -> ledger.Dirs:
    return ledger.Dirs(root / "ledger", root / "trace", ())


def report(number: int) -> str:
    return (
        f"---\nid: AUDIT-{number:04d}\ntype: report\nstatus: final\nauthor: claude-code\n"
        "source: inferred\ntier: 2\ncreated: 2026-12-03T10:00:00-08:00\nperiod: 2026-12-03\n"
        "---\nA report.\n"
    )


def notes(dirs: ledger.Dirs) -> list[dict]:
    return [e for e in ledger.read(dirs, stream="ledger") if e["job"] == "audit"]


def places_in(tmp_path: Path, handoff: str) -> review_io.Places:
    settings = config.read_config()
    handoff_dir = tmp_path / "handoff"
    handoff_dir.mkdir()
    (handoff_dir / "toy.md").write_text(
        f"---\nid: {handoff}\ntype: handoff\n---\n\n# Toy\n\n## What\nA toy.\n"
    )
    (tmp_path / "audit").mkdir()
    return review_io.Places(
        dirs=dirs_in(tmp_path),
        audit_dir=tmp_path / "audit",
        scratch=tmp_path / "scratch",
        payloads=paths.payloads_dir(settings) / "test" / f"{os.getpid()}-{tmp_path.name}",
        handoff_dir=handoff_dir,
        prompt_path=paths.review_prompt(settings),
        root=ROOT,
    )


def run_git(repo: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@localhost",
         "-c", "core.hooksPath=/dev/null", *argv],
        cwd=repo, check=True, capture_output=True, text=True,
    )  # fmt: skip


def run_reserver(root: str) -> None:
    base = Path(root)
    for _ in range(EACH):
        audit_ids.write_reservation(dirs_in(base), [base / "audit"], base / "audit-id.lock")


@pytest.mark.blocking
def test_next_is_one_above_the_highest_of_the_three_sources() -> None:
    assert audit_ids.next_number([], [], []) == 1
    assert audit_ids.next_number([3, 9], [7], [4]) == 10
    assert audit_ids.next_number([2], [5], [240]) == 241
    assert audit_ids.next_number([300], [5], [240]) == 301


@pytest.mark.blocking
def test_reserved_numbers_read_only_the_reservation_notes() -> None:
    found = [
        {"kind": "note", "job": "audit", "key": "audit-id:AUDIT-0012"},
        {"kind": "note", "job": "audit", "key": "audit-id:AUDIT-0300"},
        {"kind": "outcome", "job": "audit", "key": "audit-id:AUDIT-0900"},
        {"kind": "note", "job": "review:X", "key": "audit-id:AUDIT-0800"},
        {"kind": "note", "job": "audit", "key": None},
    ]
    assert sorted(audit_ids.reserved_numbers(found)) == [12, 300]


@pytest.mark.blocking
def test_one_reservation_is_one_note_and_the_next_call_moves_on(tmp_path: Path) -> None:
    dirs, folder, lock = dirs_in(tmp_path), tmp_path / "audit", tmp_path / "audit-id.lock"
    folder.mkdir()
    assert audit_ids.write_reservation(dirs, [folder], lock) == "AUDIT-0001"
    written = notes(dirs)
    assert len(written) == 1
    assert written[0]["kind"] == "note" and written[0]["key"] == "audit-id:AUDIT-0001"
    assert audit_ids.write_reservation(dirs, [folder], lock) == "AUDIT-0002"
    assert [e["key"] for e in notes(dirs)] == ["audit-id:AUDIT-0001", "audit-id:AUDIT-0002"]
    assert list(folder.iterdir()) == []


@pytest.mark.blocking
def test_a_folder_id_above_the_reservations_raises_the_next(tmp_path: Path) -> None:
    dirs, folder = dirs_in(tmp_path), tmp_path / "audit"
    folder.mkdir()
    (folder / "AUDIT-0050-x.md").write_text(report(50))
    assert audit_ids.write_reservation(dirs, [folder], tmp_path / "l.lock") == "AUDIT-0051"


@pytest.mark.blocking
def test_a_removed_lock_file_is_made_again(tmp_path: Path) -> None:
    dirs, lock = dirs_in(tmp_path), tmp_path / "scratch" / "audit-id.lock"
    audit_ids.write_reservation(dirs, [], lock)
    lock.unlink()
    assert audit_ids.write_reservation(dirs, [], lock) == "AUDIT-0002"
    assert lock.is_file()


@pytest.mark.blocking
def test_eight_writers_get_two_hundred_distinct_contiguous_ids(tmp_path: Path) -> None:
    (tmp_path / "audit").mkdir()
    context = multiprocessing.get_context("spawn")
    workers = [
        context.Process(target=run_reserver, args=(str(tmp_path),)) for _ in range(PROCESSES)
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=300)
        assert worker.exitcode == 0
    keys = [e["key"] for e in notes(dirs_in(tmp_path))]
    assert len(keys) == PROCESSES * EACH
    assert sorted(int(k.rsplit("-", 1)[1]) for k in keys) == list(range(1, PROCESSES * EACH + 1))


@pytest.mark.blocking
def test_a_report_in_another_worktree_is_the_floor(tmp_path: Path) -> None:
    main = tmp_path / "main"
    main.mkdir()
    run_git(main, "init", "-q", "-b", "main")
    run_git(main, "commit", "-q", "--allow-empty", "-m", "fixture")
    other = tmp_path / "other"
    run_git(main, "worktree", "add", "-q", "-b", "other", str(other))
    (other / "docs" / "audit").mkdir(parents=True)
    (other / "docs" / "audit" / "2026-12-03-x.md").write_text(report(240))
    (main / "docs" / "audit").mkdir(parents=True)
    folders = audit_ids.read_audit_folders(main / "docs" / "audit", main)
    assert other.resolve() / "docs" / "audit" in [f.resolve() for f in folders]
    reserved = audit_ids.write_reservation(dirs_in(tmp_path), folders, tmp_path / "l.lock")
    assert reserved == "AUDIT-0241"


@pytest.mark.blocking
def test_a_folder_outside_git_has_no_worktree_floor(tmp_path: Path) -> None:
    assert audit_ids.read_audit_folders(tmp_path / "audit", tmp_path) == [tmp_path / "audit"]


@pytest.mark.blocking
def test_a_cycle_takes_a_reserved_id_and_skips_one_reserved_between(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", fake_codex(tmp_path, SAMPLE))
    handoff = f"HANDOFF-T{os.getpid()}R"
    places = places_in(tmp_path, handoff)
    assert review_run.run_cycle(handoff, "fake", "", "diff one\n", places, False, backoff=()) == 1
    first = [e["key"] for e in notes(places.dirs)]
    assert len(first) == 1
    one = first[0].removeprefix("audit-id:")
    assert list(places.audit_dir.glob(f"{one}-review-*-cycle-1.md"))
    between = audit_ids.run_reserve(places)
    assert int(between.rsplit("-", 1)[1]) == int(one.rsplit("-", 1)[1]) + 1
    code = review_run.run_cycle(handoff, "fake", "fixed", "diff two\n", places, False, backoff=())
    assert code in (1, 3)
    keys = [e["key"].removeprefix("audit-id:") for e in notes(places.dirs)]
    assert len(keys) == 3 and len(set(keys)) == 3
    two = keys[-1]
    assert int(two.rsplit("-", 1)[1]) == int(between.rsplit("-", 1)[1]) + 1
    text = next(places.audit_dir.glob("*-cycle-2.md")).read_text()
    assert f"id: {two}\n" in text and not list(places.audit_dir.glob(f"{between}-*"))


@pytest.mark.blocking
@pytest.mark.parametrize("where", ["main", "workspace"])
def test_the_command_prints_the_id_alone(
    where: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    places = places_in(tmp_path, "HANDOFF-T0")
    monkeypatch.setattr(ledger, "read_worktree_refusal", lambda base: "")
    monkeypatch.setattr(review_run, "read_places", lambda test_streams, ws=None: places)
    if where == "workspace":
        (tmp_path / "ws").mkdir()
        monkeypatch.chdir(tmp_path / "ws")
        monkeypatch.setattr(workspace, "read_is_workspace", lambda path, settings, main: True)
    else:
        monkeypatch.chdir(ROOT)
    capsys.readouterr()
    assert cli.main(["review", "audit-id"]) == 0
    out = capsys.readouterr().out
    assert out.count("\n") == 1
    printed = out.strip()
    assert printed.startswith("AUDIT-") and printed[6:].isdigit() and len(printed[6:]) >= 4
    assert [e["key"] for e in notes(places.dirs)] == [f"audit-id:{printed}"]


@pytest.mark.blocking
def test_the_loose_level_allows_the_command_and_keeps_it_out_of_the_sandbox() -> None:
    from kgme import session_logic

    template = json.loads((ROOT / "control" / "policy" / "sessions" / "loose.json").read_text())
    main, repo = Path("/m/brain"), Path("/m/work/handoff-0001-a")
    rendered = session_logic.render(template, repo, Path("/t"), ("kgme/x.py",), main)
    command = COMMAND.format(main=main)
    allowed = rendered["permissions"]["allow"]
    rules = [r[len("Bash(") : -1] for r in allowed if r.startswith("Bash(")]
    assert any(fnmatch.fnmatchcase(command, rule) for rule in rules)
    excluded = rendered["sandbox"]["excludedCommands"]
    assert any(fnmatch.fnmatchcase(command, rule) for rule in excluded)


@pytest.mark.blocking
def test_two_reports_with_one_id_give_one_blocking_unique_id() -> None:
    found = lint.lint_files(
        [("docs/audit/2026-12-03-a.md", report(332)), ("docs/audit/2026-12-03-b.md", report(332))]
    )
    unique = [f for f in found if f.rule == "unique-id"]
    assert len(unique) == 1 and unique[0].cls == "blocking"


@pytest.mark.blocking
def test_the_builder_skill_names_its_lessons_and_the_command() -> None:
    lessons = ROOT / "skills" / "kgme-builder" / "lessons.md"
    assert lessons.read_text() == LESSONS
    skill = (ROOT / "skills" / "kgme-builder" / "SKILL.md").read_text()
    assert "See `lessons.md` beside this file, and keep it short." in skill
    assert "kgme review audit-id" in skill
