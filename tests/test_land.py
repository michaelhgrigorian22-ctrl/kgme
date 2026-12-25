import fcntl
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from kgme import events, land, land_io, ledger, merge_rules, paths, review, review_io, workspace
from kgme.cli_parser import build_land_parser

pytestmark = pytest.mark.blocking

HANDOFF = "HANDOFF-0900"
UNIT = f"{HANDOFF}:build"
BRANCH = f"crew/{HANDOFF}/build"
NAME = "handoff-0900-build"
BUILDER = "claude-opus-5-5"
REVIEWER = "claude-fable-5-2"
HANDOFF_REL = "docs/handoff/2026-12-14-toy.md"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "kgme-test",
    "GIT_AUTHOR_EMAIL": "test@kgme.local",
    "GIT_COMMITTER_NAME": "kgme-test",
    "GIT_COMMITTER_EMAIL": "test@kgme.local",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_TERMINAL_PROMPT": "0",
}
TOY = (
    f"---\nid: {HANDOFF}\ntype: handoff\ncreated: 2026-12-14T09:00:00-08:00\nfrom: michou\n"
    "to: claude-code\ntier: 2\nstatus: open\ndepends_on: []\n---\n\n# A toy\n"
)


@dataclass
class Fixture:
    main: Path
    origin: Path
    tree: Path
    settings: dict
    audits: int = 0


def git(repo: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check)
    return done.stdout.strip()


def write(repo: Path, rel: str, text: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def make_settings(tmp_path: Path) -> dict:
    return {
        "paths": {
            "ledger_dir": "logs/ledger",
            "trace_dir": "logs/trace",
            "scratch_dir": "logs/scratch",
            "payloads_dir": "logs/scratch/payloads",
            "audit_dir": "docs/audit",
            "handoff_dir": "docs/handoff",
        },
        "hooks": {"read_only_tools": []},
        "crew": {"root": str(tmp_path / "work")},
        "sync": {"git_timeout_seconds": 30},
    }


@pytest.fixture
def fx(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fixture:
    for name, value in GIT_ENV.items():
        monkeypatch.setenv(name, value)
    origin, main = tmp_path / "origin.git", tmp_path / "brain"
    monkeypatch.setattr(paths, "root", lambda: main)
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch=main", str(origin))
    main.mkdir()
    write(main, ".gitignore", "logs/scratch/\nlogs/trace/\n")
    write(main, "README.md", "seed\n")
    write(main, "kgme.toml", "[paths]\n")
    write(main, HANDOFF_REL, TOY)
    git(main, "init", "--quiet", "--initial-branch=main")
    git(main, "add", "--all")
    git(main, "commit", "--quiet", "--message", "seed")
    git(main, "remote", "add", "origin", str(origin))
    git(main, "push", "--quiet", "--set-upstream", "origin", "main")
    settings = make_settings(tmp_path)
    tree = tmp_path / "work" / NAME
    git(main, "worktree", "add", "--quiet", "-b", BRANCH, str(tree), "main")
    record = {"model": BUILDER, "branch": BRANCH, "workspace": str(tree), "state": "open"}
    workspace.write_record(settings, main, NAME, record)
    return Fixture(main, origin, tree, settings)


def dirs(fx: Fixture) -> ledger.Dirs:
    return ledger.read_base_dirs(fx.settings, fx.main)


def note(fx: Fixture, kind: str, key: str, summary: str, **more) -> str:
    event = events.make_event(
        source="kgme", actor="kgme.review", kind=kind, job=f"review:{UNIT}", key=key,
        summary=summary, **more,
    )  # fmt: skip
    return ledger.append(event, dirs(fx))


def build(
    fx: Fixture, rel: str, text: str, reviewer: str = REVIEWER, gate: int = 0, sha: str = ""
) -> str:
    write(fx.tree, rel, text)
    git(fx.tree, "add", "--", rel)
    digest = sha or review_io.sha256_text(review_io.read_staged_patch(fx.tree))[:16]
    fx.audits += 1
    audit = f"AUDIT-{fx.audits:04d}"
    note(fx, "note", f"gate:{UNIT}:{fx.audits}", review.gate_summary(UNIT, gate, gate, "a" * 32))
    words = f"review:{UNIT} cycle {fx.audits} sha={digest} reviewer={reviewer} ruled=-"
    intent = note(fx, "intent", f"review:{UNIT}:{digest}", words)
    summary = review.summary_line(UNIT, fx.audits, "PASS", digest, [], audit)
    note(fx, "outcome", f"review:{UNIT}:{digest}", summary, status="ok", ref=intent)
    body = f"---\nid: {audit}\ncreated: 2026-12-14T10:0{fx.audits}:00-08:00\n---\n\nPASS\n"
    write(fx.main, f"docs/audit/{audit}-review-handoff-0900-build-cycle-1.md", body)
    git(fx.tree, "commit", "--quiet", "--only", rel, "-m", f"crew: build ({HANDOFF})")
    return digest


def land_now(fx: Fixture, capsys, check: str = "true") -> tuple[int, str]:
    capsys.readouterr()
    code = land_io.run_land(fx.main, fx.settings, HANDOFF, BRANCH, check)
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def state(fx: Fixture) -> tuple[str, str]:
    return git(fx.main, "rev-parse", "HEAD"), git(fx.main, "status", "--porcelain", "-uno")


def test_green_unprotected_lands_files_and_closes(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    build(fx, "tests/test_tool.py", "def test_value():\n    assert True\n")
    head = git(fx.main, "rev-parse", BRANCH)
    code, out = land_now(fx, capsys)
    assert code == 0, out
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", head, "main"], cwd=fx.main)
    assert ancestor.returncode == 0
    assert (fx.main / "kgme" / "tool.py").read_text() == "VALUE = 1\n"
    tracked = git(fx.main, "ls-files", "docs/audit")
    assert "AUDIT-0001" in tracked and "AUDIT-0002" in tracked
    done = fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name
    assert not (fx.main / HANDOFF_REL).exists()
    text = done.read_text()
    assert "status: done" in text and "status: open" not in text
    assert "completed: 2026-12-14T10:02:00-08:00" in text
    assert "report: docs/audit/AUDIT-0002-review-handoff-0900-build-cycle-1.md" in text
    assert not fx.tree.exists()
    assert workspace.read_record(fx.settings, fx.main, NAME) is None
    assert git(fx.origin, "rev-parse", "main") == git(fx.main, "rev-parse", "HEAD")
    again, said = land_now(fx, capsys)
    assert again == 0, said
    assert "already landed" in said


def test_red_check_commits_nothing_and_leaves_the_tree_clean(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    before = state(fx)
    code, out = land_now(fx, capsys, check="false")
    assert code == 1, out
    assert "red" in out
    assert state(fx) == before
    assert not (fx.main / "kgme" / "tool.py").exists()
    assert fx.tree.exists()


def test_a_diff_touching_kgme_toml_waits_for_a_second_pass(fx: Fixture, capsys) -> None:
    build(fx, "kgme.toml", "[paths]\nvault = 'x'\n")
    head = git(fx.main, "rev-parse", BRANCH)
    before = state(fx)
    code, out = land_now(fx, capsys)
    assert code == 3, out
    assert land.approve_line(head) in out
    assert state(fx) == before


def test_a_reviewer_equal_to_the_builder_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n", reviewer=BUILDER)
    before = state(fx)
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert f"the reviewer {BUILDER} is the builder" in out
    assert state(fx) == before


def test_a_pass_for_another_sha_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n", sha="0123456789abcdef")
    before = state(fx)
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert "no PASS on record covers the diff" in out
    assert state(fx) == before


def test_a_clashing_local_file_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    write(fx.main, "kgme/tool.py", "VALUE = 2\n")
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert "changed both locally and on" in out and "kgme/tool.py" in out
    assert (fx.main / "kgme" / "tool.py").read_text() == "VALUE = 2\n"


def test_an_unknown_builder_model_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    workspace.write_record(fx.settings, fx.main, NAME, {"branch": BRANCH, "model": ""})
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert f"the builder model of {UNIT} is unknown" in out


def test_a_pass_without_a_green_gate_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n", gate=1)
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert "no green gate before it" in out


def test_a_commit_no_review_covers_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    write(fx.tree, "kgme/extra.py", "EXTRA = 1\n")
    git(fx.tree, "add", "--", "kgme/extra.py")
    git(fx.tree, "commit", "--quiet", "-m", f"crew: build ({HANDOFF})")
    code, out = land_now(fx, capsys)
    assert code == 2, out
    assert "no PASS on record covers the diff" in out


@pytest.mark.parametrize(
    "rel",
    ["kgme.toml", "CLAUDE.md", "AGENTS.md", "docs/charter.md",
     "control/hooks/x.sh", "kgme/hooks/guard.py", "kgme/hermes_fence_policy.py",
     "kgme/approve.py", "kgme/land.py", "kgme/land_io.py", "kgme/land_undo.py", "kgme/yes.py",
     "kgme/yes_io.py", "kgme/handoff_open.py", "kgme/review.py", "Kgme.TOML"],
)  # fmt: skip
def test_the_protected_set(rel: str) -> None:
    assert land.protected([rel, "kgme/tool.py", "docs/adr/ADR-099-x.md"]) == [rel]


def test_the_check_is_make_check_and_no_flag_changes_it() -> None:
    assert land_io.run_land.__defaults__[-1] == "make check"
    args = build_land_parser().parse_args(["--handoff", HANDOFF])
    assert args.branch == ""
    with pytest.raises(SystemExit):
        build_land_parser().parse_args(["--handoff", HANDOFF, "--check", "true"])


def test_an_interrupted_close_is_finished_by_the_next_run(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    real = land_io.write_close

    def broken(*args, **kwargs):
        raise subprocess.CalledProcessError(128, ["git", "add"], "", "index.lock exists")

    monkeypatch.setattr(land_io, "write_close", broken)
    code, out = land_now(fx, capsys)
    assert code == 1, out
    assert "filing failed" in out and "index.lock" in out
    assert (fx.main / HANDOFF_REL).exists()
    monkeypatch.setattr(land_io, "write_close", real)
    again, said = land_now(fx, capsys)
    assert again == 0, said
    assert "already landed" in said
    assert (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()
    assert "AUDIT-0001" in git(fx.main, "ls-files", "docs/audit")
    assert not fx.tree.exists()
    outcomes = [e for e in ledger.read(dirs(fx), stream="ledger") if e["job"] == f"land:{HANDOFF}"]
    assert [e["status"] for e in outcomes if e["kind"] == "outcome"] == ["error", "ok"]


def test_a_failed_merge_commit_aborts_the_merge(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    before = state(fx)
    hooks = fx.main.parent / "hooks"
    write(hooks, "pre-commit", "#!/bin/sh\nexit 1\n")
    (hooks / "pre-commit").chmod(0o755)
    git(fx.main, "config", "core.hooksPath", str(hooks))
    code, out = land_now(fx, capsys)
    assert code == 1, out
    assert "the merge commit failed" in out and "the merge was aborted" in out
    assert state(fx) == before
    assert git(fx.main, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) == ""


def test_a_close_that_fails_after_the_move_is_repaired(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    real = land_io.run_git
    calls = {"close": 0}

    def flaky(args: list[str], repo: Path, **more):
        if args[:2] == ["--literal-pathspecs", "commit"] and calls["close"] == 0:
            calls["close"] += 1
            raise subprocess.CalledProcessError(128, args, "", "index.lock exists")
        return real(args, repo, **more)

    monkeypatch.setattr(land_io, "run_git", flaky)
    code, out = land_now(fx, capsys)
    assert code == 1, out
    assert "filing failed" in out
    monkeypatch.setattr(land_io, "run_git", real)
    again, said = land_now(fx, capsys)
    assert again == 0, said
    done = f"docs/handoff/done/{Path(HANDOFF_REL).name}"
    assert git(fx.main, "ls-files", done) == done
    assert git(fx.main, "ls-files", HANDOFF_REL) == ""
    assert "status: done" in git(fx.main, "show", f"HEAD:{done}")
    assert subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=fx.main).returncode == 0


def test_a_head_already_on_main_without_proof_files_nothing(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    capsys.readouterr()
    code = land_io.run_land(fx.main, fx.settings, HANDOFF, "main", "true")
    out = capsys.readouterr().out
    assert code == 0, out
    assert "nothing of HANDOFF-0900 left to file" in out
    assert (fx.main / HANDOFF_REL).exists()
    assert fx.tree.exists()
    assert "AUDIT-0001" not in git(fx.main, "ls-files", "docs/audit")


def test_a_handoff_with_no_pass_of_its_own_is_refused(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    before = state(fx)
    capsys.readouterr()
    code = land_io.run_land(fx.main, fx.settings, "HANDOFF-0901", BRANCH, "true")
    captured = capsys.readouterr()
    assert code == 2, captured.err
    assert f"no PASS of HANDOFF-0901 covers any part of {BRANCH}" in captured.err
    assert state(fx) == before
    assert (fx.main / HANDOFF_REL).exists()


def test_a_proof_planted_through_the_branch_argument_files_nothing(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    head = git(fx.main, "rev-parse", "main")
    capsys.readouterr()
    planted = f"nope {land.proven_token(head)}"
    assert land_io.run_land(fx.main, fx.settings, HANDOFF, planted, "true") == 2
    git(fx.main, "branch", land.proven_token(head), "main")
    land_io.run_land(fx.main, fx.settings, HANDOFF, land.proven_token(head), "true")
    code = land_io.run_land(fx.main, fx.settings, HANDOFF, "main", "true")
    out = capsys.readouterr().out
    assert code == 0, out
    assert "nothing of HANDOFF-0900 left to file" in out
    assert (fx.main / HANDOFF_REL).exists()
    assert fx.tree.exists()
    assert "AUDIT-0001" not in git(fx.main, "ls-files", "docs/audit")


def test_a_held_merge_lock_lands_nothing(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    monkeypatch.setattr(land_io, "LOCK_WAIT", 0)
    before = state(fx)
    held = os.open(merge_rules.read_merge_lock(fx.main), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(held, fcntl.LOCK_EX)
        code, out = land_now(fx, capsys)
    finally:
        os.close(held)
    assert code == 2, out
    assert "merge lock" in out
    assert state(fx) == before
    again, said = land_now(fx, capsys)
    assert again == 0, said


def test_a_run_killed_after_its_merge_commit_is_closed_by_the_next(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    real = land_io.write_close

    def killed(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(land_io, "write_close", killed)
    with pytest.raises(KeyboardInterrupt):
        land_now(fx, capsys)
    assert "VALUE = 1" in git(fx.main, "show", "HEAD:kgme/tool.py")
    monkeypatch.setattr(land_io, "write_close", real)
    code, out = land_now(fx, capsys)
    assert code == 0, out
    assert "already landed" in out
    assert (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()
    assert "AUDIT-0001" in git(fx.main, "ls-files", "docs/audit")


def test_a_finished_landing_retires_its_proof(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    code, out = land_now(fx, capsys)
    assert code == 0, out
    head = git(fx.main, "rev-parse", "HEAD")
    again, said = land_now(fx, capsys)
    assert again == 0, said
    assert f"nothing of {HANDOFF} left to file" in said
    assert git(fx.main, "rev-parse", "HEAD") == head


def test_a_wait_for_the_merge_lock_is_said(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    monkeypatch.setattr(land_io, "LOCK_WAIT", 0)
    held = os.open(merge_rules.read_merge_lock(fx.main), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(held, fcntl.LOCK_EX)
        code, out = land_now(fx, capsys)
    finally:
        os.close(held)
    assert code == 2, out
    assert "waiting for the merge lock" in out


def test_a_merge_that_times_out_is_aborted(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    before = state(fx)
    real = land_io.run_git

    def slow(args: list[str], repo: Path, **more):
        done = real(args, repo, **more)
        if args[:2] == ["merge", "--no-ff"]:
            raise subprocess.TimeoutExpired(["git", *args], 1)
        return done

    monkeypatch.setattr(land_io, "run_git", slow)
    code, out = land_now(fx, capsys)
    assert code == 1, out
    assert "the merge was aborted" in out
    assert state(fx) == before
    assert git(fx.main, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) == ""


def test_a_handoff_whose_report_is_missing_stays_open(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    (fx.main / "docs" / "audit" / "AUDIT-0001-review-handoff-0900-build-cycle-1.md").unlink()
    code, out = land_now(fx, capsys)
    assert code == 0, out
    assert f"{HANDOFF} stays open" in out
    assert (fx.main / HANDOFF_REL).exists()
    assert "status: open" in (fx.main / HANDOFF_REL).read_text()
    assert not (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()


INTEGRATION = f"crew/{HANDOFF}/integration"
LOOP_BRANCH = "loop/handoff-0900"
ANY_CONFIG = [{}, {"builder": REVIEWER}, {"builder": BUILDER}, {"builder": ""}]


def git_raw(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True).stdout


def started(fx: Fixture, unit: str, model: str) -> None:
    summary = f"loop {unit} level=loose model={model} claude=1.0 codex=1.0"
    event = events.make_event(
        source="kgme", actor="kgme.loop", kind="intent", job=f"review:{unit}",
        key=f"loop:{unit}:{events.new_ulid()}", summary=summary,
    )  # fmt: skip
    ledger.append(event, dirs(fx))


def reviewed(fx: Fixture, unit: str, patch: str, reviewer: str = REVIEWER) -> str:
    digest = review_io.sha256_text(patch)[:16]
    fx.audits += 1
    audit = f"AUDIT-{fx.audits:04d}"

    def add(kind: str, key: str, summary: str, **more) -> str:
        event = events.make_event(
            source="kgme", actor="kgme.review", kind=kind, job=f"review:{unit}", key=key,
            summary=summary, **more,
        )  # fmt: skip
        return ledger.append(event, dirs(fx))

    add("note", f"gate:{unit}:{fx.audits}", review.gate_summary(unit, 0, 0, "a" * 32))
    words = f"review:{unit} cycle {fx.audits} sha={digest} reviewer={reviewer} ruled=-"
    intent = add("intent", f"review:{unit}:{digest}", words)
    summary = review.summary_line(unit, fx.audits, "PASS", digest, [], audit)
    add("outcome", f"review:{unit}:{digest}", summary, status="ok", ref=intent)
    body = f"---\nid: {audit}\ncreated: 2026-12-14T11:0{fx.audits}:00-08:00\n---\n\nPASS\n"
    write(fx.main, f"docs/audit/{audit}-review-{unit.lower().replace(':', '-')}.md", body)
    return audit


def integrate(fx: Fixture, models: dict[str, str]) -> str:
    trial, tasks = fx.main.parent / "trial", fx.main.parent / "tasks"
    git(fx.main, "worktree", "add", "--quiet", "-b", INTEGRATION, str(trial), "main")
    git(fx.main, "worktree", "add", "--quiet", "--detach", str(tasks), "main")
    for task, model in models.items():
        branch = f"crew/{HANDOFF}/{task}"
        git(tasks, "checkout", "--quiet", "-b", branch, "main")
        write(tasks, f"kgme/{task}.py", f"NAME = '{task}'\n")
        git(tasks, "add", "--", f"kgme/{task}.py")
        git(tasks, "commit", "--quiet", "-m", f"crew: {task} ({HANDOFF})")
        started(fx, f"{HANDOFF}:{task}", model)
        git(trial, "merge", "--no-ff", "--quiet", "-m", f"crew: integrate {task}", branch)
    git(fx.main, "worktree", "remove", "--force", str(tasks))
    git(fx.main, "worktree", "remove", "--force", str(trial))
    head = git(fx.main, "rev-parse", INTEGRATION)
    base = git(fx.main, "merge-base", "main", head)
    return git_raw(fx.main, "diff", "--no-renames", base, head)


def loop_build(fx: Fixture, model: str | None) -> None:
    tree = fx.main.parent / "loop"
    git(fx.main, "worktree", "add", "--quiet", "-b", LOOP_BRANCH, str(tree), "main")
    if model is not None:
        started(fx, HANDOFF, model)
    write(tree, "kgme/tool.py", "VALUE = 1\n")
    git(tree, "add", "--", "kgme/tool.py")
    reviewed(fx, HANDOFF, review_io.read_staged_patch(tree))
    git(tree, "commit", "--quiet", "--only", "kgme/tool.py", "-m", f"loop: tool ({HANDOFF})")


def land_on(fx: Fixture, capsys, branch: str) -> tuple[int, str]:
    capsys.readouterr()
    code = land_io.run_land(fx.main, fx.settings, HANDOFF, branch, "true")
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def is_on_main(fx: Fixture, sha: str) -> bool:
    done = subprocess.run(["git", "merge-base", "--is-ancestor", sha, "main"], cwd=fx.main)
    return done.returncode == 0


@pytest.mark.parametrize("models", ANY_CONFIG)
def test_an_integration_branch_lands_on_the_builders_recorded_at_start(
    fx: Fixture, capsys, models: dict
) -> None:
    fx.settings["models"] = models
    audit = reviewed(fx, f"{HANDOFF}:integration", integrate(fx, {"a": BUILDER, "b": BUILDER}))
    head = git(fx.main, "rev-parse", INTEGRATION)
    code, out = land_on(fx, capsys, "")
    assert code == 0, out
    assert is_on_main(fx, head)
    done = fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name
    assert f"report: docs/audit/{audit}-review-handoff-0900-integration.md" in done.read_text()


@pytest.mark.parametrize("models", ANY_CONFIG)
def test_an_integration_reviewed_by_one_of_its_builders_is_refused(
    fx: Fixture, capsys, models: dict
) -> None:
    fx.settings["models"] = models
    reviewed(fx, f"{HANDOFF}:integration", integrate(fx, {"a": BUILDER, "b": REVIEWER}))
    before = state(fx)
    code, out = land_on(fx, capsys, "")
    assert code == 2, out
    assert f"the reviewer {REVIEWER} is the builder {REVIEWER}" in out
    assert state(fx) == before


@pytest.mark.parametrize("models", ANY_CONFIG)
def test_a_loop_handoff_with_no_task_lands_on_its_recorded_builder(
    fx: Fixture, capsys, models: dict
) -> None:
    fx.settings["models"] = models
    loop_build(fx, BUILDER)
    code, out = land_on(fx, capsys, LOOP_BRANCH)
    assert code == 0, out
    assert (fx.main / "kgme" / "tool.py").read_text() == "VALUE = 1\n"
    assert (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()


def test_an_integration_with_a_rename_lands(fx: Fixture, capsys) -> None:
    write(fx.main, "kgme/old_name.py", "".join(f"LINE_{n} = {n}\n" for n in range(40)))
    git(fx.main, "add", "--", "kgme/old_name.py")
    git(fx.main, "commit", "--quiet", "-m", "seed a module")
    trial = fx.main.parent / "trial"
    git(fx.main, "worktree", "add", "--quiet", "-b", INTEGRATION, str(trial), "main")
    git(trial, "mv", "kgme/old_name.py", "kgme/new_name.py")
    git(trial, "commit", "--quiet", "-m", f"crew: rename ({HANDOFF})")
    git(fx.main, "worktree", "remove", "--force", str(trial))
    started(fx, f"{HANDOFF}:rename", BUILDER)
    head = git(fx.main, "rev-parse", INTEGRATION)
    base = git(fx.main, "merge-base", "main", head)
    reviewed(fx, f"{HANDOFF}:integration", git_raw(fx.main, "diff", "--no-renames", base, head))
    code, out = land_on(fx, capsys, "")
    assert code == 0, out
    assert is_on_main(fx, head)


@pytest.mark.parametrize("model", [None, "?"])
@pytest.mark.parametrize("models", ANY_CONFIG)
def test_a_builder_not_recorded_at_start_stays_unknown_whatever_the_config(
    fx: Fixture, capsys, models: dict, model: str | None
) -> None:
    fx.settings["models"] = models
    loop_build(fx, model)
    before = state(fx)
    code, out = land_on(fx, capsys, LOOP_BRANCH)
    assert code == 2, out
    assert f"the builder model of {HANDOFF} is unknown" in out
    assert state(fx) == before


HOLD_ONCE = """#!/bin/sh
dir="$(git rev-parse --git-dir)"
[ -e "$dir/held-once" ] && exit 0
touch "$dir/held-once" "$dir/index.lock"
(sleep 2; rm -f "$dir/index.lock") >/dev/null 2>&1 &
exit 0
"""


def land_outcomes(fx: Fixture) -> list[str]:
    found = ledger.read(dirs(fx), stream="ledger")
    return [e["status"] for e in found if e["job"] == f"land:{HANDOFF}" and e["kind"] == "outcome"]


def test_a_close_waits_for_an_index_held_after_the_merge_commit(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    hooks = fx.main.parent / "hooks"
    write(hooks, "post-commit", HOLD_ONCE)
    (hooks / "post-commit").chmod(0o755)
    git(fx.main, "config", "core.hooksPath", str(hooks))
    code, out = land_now(fx, capsys)
    assert code == 0, out
    assert "waiting for the index lock" in out
    assert (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()
    assert land_outcomes(fx) == ["ok"]


def test_a_close_that_turns_lint_red_keeps_the_merge_and_the_handoff_open(
    fx: Fixture, capsys
) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    edited = TOY.replace("tier: 2", "tier: 4")
    write(fx.main, HANDOFF_REL, edited)
    code, out = land_now(fx, capsys)
    assert code == 1, out
    assert "lint" in out and "tier must be the integer 2 or 3" in out
    assert "VALUE = 1" in git(fx.main, "show", "HEAD:kgme/tool.py")
    assert (fx.main / HANDOFF_REL).read_text() == edited
    assert git(fx.main, "ls-files", HANDOFF_REL) == HANDOFF_REL
    assert not (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).exists()
    assert subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=fx.main).returncode == 0
    write(fx.main, HANDOFF_REL, TOY)
    again, said = land_now(fx, capsys)
    assert again == 0, said
    done = f"docs/handoff/done/{Path(HANDOFF_REL).name}"
    assert "status: done" in git(fx.main, "show", f"HEAD:{done}")
    assert land_outcomes(fx) == ["error", "ok"]


def test_a_diff_that_adds_its_own_report_is_named_by_the_done_handoff(fx: Fixture, capsys) -> None:
    build(fx, "kgme/tool.py", "VALUE = 1\n")
    own = "docs/audit/2026-12-14-toy.md"
    report = (
        f"---\nid: AUDIT-0950\ntype: report\nhandoff: {HANDOFF}\n"
        "created: 2026-12-14T11:00:00-08:00\n---\n\n# The toy\n"
    )
    build(fx, own, report)
    code, out = land_now(fx, capsys)
    assert code == 0, out
    text = (fx.main / "docs" / "handoff" / "done" / Path(HANDOFF_REL).name).read_text()
    assert f"report: {own}" in text
    assert "completed: 2026-12-14T10:02:00-08:00" in text
