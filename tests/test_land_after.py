import argparse
import fcntl
import functools
import os
from pathlib import Path

import pytest

from kgme import (
    cli,
    config,
    crew_io,
    land,
    land_io,
    loop,
    merge_rules,
    paths,
    review_io,
    review_run,
)
from tests import test_land as toy

pytestmark = pytest.mark.blocking

fx = toy.fx
HANDOFF, BUILDER = toy.HANDOFF, toy.BUILDER
MAKEFILE = "check:\n\ttrue\n"


def with_make(fx: toy.Fixture) -> None:
    toy.write(fx.main, "Makefile", MAKEFILE)
    toy.git(fx.main, "add", "--", "Makefile")
    toy.git(fx.main, "commit", "--quiet", "-m", "a check")
    toy.git(fx.main, "push", "--quiet")


def as_cli(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "read_config", lambda *a, **k: fx.settings)
    monkeypatch.setattr(paths, "root", lambda *a, **k: fx.main)


def crew_args(action: str | None = None) -> argparse.Namespace:
    return argparse.Namespace(action=action, handoff=HANDOFF, stall_minutes=1, fresh=False)


def free(lock: Path) -> bool:
    held = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False
    finally:
        os.close(held)


def recording(monkeypatch: pytest.MonkeyPatch, answer) -> list[tuple]:
    calls: list[tuple] = []

    def fake(base: Path, settings: dict, handoff: str, branch: str = "", check: str = "") -> int:
        calls.append((handoff, branch, free(merge_rules.read_merge_lock(base))))
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(land_io, "run_land", fake)
    return calls


def test_a_crew_that_ends_on_pass_lands_its_integration(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_make(fx)
    as_cli(fx, monkeypatch)

    def crew(args, main: Path, settings: dict) -> int:
        patch = toy.integrate(fx, {"a": BUILDER})
        toy.reviewed(fx, f"{HANDOFF}:integration", patch)
        return 0

    monkeypatch.setattr(crew_io, "run_crew_command", crew)
    capsys.readouterr()
    code = cli.run_crew(crew_args())
    out = "".join(capsys.readouterr())
    assert code == 0, out
    assert toy.is_on_main(fx, toy.git(fx.main, "rev-parse", toy.INTEGRATION))
    assert "waiting for the merge lock" not in out
    assert (fx.main / "docs" / "handoff" / "done" / Path(toy.HANDOFF_REL).name).exists()


def test_a_crew_whose_landing_is_refused_still_ends_ok(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    as_cli(fx, monkeypatch)
    monkeypatch.setattr(crew_io, "run_crew_command", lambda *a: 0)
    toy.integrate(fx, {"a": BUILDER})
    before = toy.state(fx)
    capsys.readouterr()
    code = cli.run_crew(crew_args())
    out = "".join(capsys.readouterr())
    assert code == 0, out
    assert "kgme land: refused:" in out and "not landed (exit 2)" in out
    assert toy.state(fx) == before


def test_a_crew_whose_diff_is_protected_prints_the_approve_line_and_ends_ok(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_make(fx)
    as_cli(fx, monkeypatch)
    trial = fx.main.parent / "trial"
    toy.git(fx.main, "worktree", "add", "--quiet", "-b", toy.INTEGRATION, str(trial), "main")
    toy.write(trial, "kgme.toml", "[paths]\nvault = 'x'\n")
    toy.git(trial, "add", "--", "kgme.toml")
    toy.git(trial, "commit", "--quiet", "-m", f"crew: toml ({HANDOFF})")
    toy.git(fx.main, "worktree", "remove", "--force", str(trial))
    toy.started(fx, f"{HANDOFF}:toml", BUILDER)
    head = toy.git(fx.main, "rev-parse", toy.INTEGRATION)
    base = toy.git(fx.main, "merge-base", "main", head)
    toy.reviewed(fx, f"{HANDOFF}:integration", toy.git_raw(fx.main, "diff", base, head))
    monkeypatch.setattr(crew_io, "run_crew_command", lambda *a: 0)
    before = toy.state(fx)
    capsys.readouterr()
    code = cli.run_crew(crew_args())
    out = "".join(capsys.readouterr())
    assert code == 0, out
    assert land.approve_line(head) in out and "not landed (exit 3)" in out
    assert toy.state(fx) == before


@pytest.mark.parametrize("answer", [0, 2, 3, RuntimeError("boom")])
def test_a_finished_crew_calls_land_once_with_the_lock_free_and_keeps_its_code(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch, answer
) -> None:
    as_cli(fx, monkeypatch)
    calls = recording(monkeypatch, answer)
    monkeypatch.setattr(crew_io, "run_crew_command", lambda *a: 0)
    assert cli.run_crew(crew_args()) == 0
    assert calls == [(HANDOFF, "", True)]
    if isinstance(answer, Exception):
        assert "not landed: RuntimeError: boom" in capsys.readouterr().err


@pytest.mark.parametrize(("crew_code", "action"), [(1, None), (2, None), (0, "check-plan")])
def test_a_crew_that_does_not_end_on_pass_lands_nothing(
    fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch, crew_code: int, action: str | None
) -> None:
    as_cli(fx, monkeypatch)
    calls = recording(monkeypatch, 0)
    monkeypatch.setattr(crew_io, "run_crew_command", lambda *a: crew_code)
    assert cli.run_crew(crew_args(action)) == crew_code
    assert calls == []


def loop_places(fx: toy.Fixture) -> review_io.Places:
    return review_io.Places(
        dirs=toy.dirs(fx),
        audit_dir=fx.main / "docs" / "audit",
        scratch=fx.main / "logs" / "scratch",
        payloads=fx.main / "logs" / "scratch" / "payloads",
        handoff_dir=fx.main / "docs" / "handoff",
        prompt_path=fx.main / "prompt.md",
        root=fx.main,
    )


def test_a_loop_that_ends_on_pass_lands_its_branch(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(loop, "read_versions", lambda: {"claude": "1", "codex": "1"})
    monkeypatch.setattr(loop, "start_caffeinate", lambda: None)
    monkeypatch.setattr(loop, "read_group", lambda: [])
    tree = fx.main.parent / "loop"
    toy.git(fx.main, "worktree", "add", "--quiet", "-b", toy.LOOP_BRANCH, str(tree), "main")

    def built(run: loop.Run) -> tuple[str, str]:
        toy.write(tree, "kgme/tool.py", "VALUE = 1\n")
        toy.git(tree, "add", "--", "kgme/tool.py")
        toy.reviewed(fx, HANDOFF, review_io.read_staged_patch(tree))
        toy.git(tree, "commit", "--quiet", "--only", "kgme/tool.py", "-m", f"loop ({HANDOFF})")
        return "done", ""

    landing = functools.partial(
        land_io.run_after, fx.main, fx.settings, branch=toy.LOOP_BRANCH, check="true"
    )
    code = loop.run_loop(
        [HANDOFF], tree, loop_places(fx), [], None, lambda h, w: ["/bin/sh", "-c", "exit 0"],
        poll=0.1, grace=1.0, model=BUILDER, after_exit=built, land=landing,
    )  # fmt: skip
    out = "".join(capsys.readouterr())
    assert code == 0, out
    assert (fx.main / "kgme" / "tool.py").read_text() == "VALUE = 1\n"
    assert (fx.main / "docs" / "handoff" / "done" / Path(toy.HANDOFF_REL).name).exists()


@pytest.mark.parametrize(
    ("unit", "status", "commit", "landed"),
    [(HANDOFF, "ready", "abc123", [HANDOFF]), (HANDOFF, "closed", "abc123", [HANDOFF]),
     (HANDOFF, "ready", None, []), (HANDOFF, "ended", "abc123", []),
     (HANDOFF, "halted", "abc123", []), (HANDOFF, "stalled", "abc123", []),
     (f"{HANDOFF}:build", "ready", "abc123", [])],
)  # fmt: skip
def test_only_a_whole_handoff_that_ended_on_pass_with_a_commit_is_landed(
    fx: toy.Fixture, unit: str, status: str, commit: str | None, landed: list[str]
) -> None:
    calls: list[str] = []
    loop.run_landings([loop.Run(unit, "r1", status=status, commit=commit)], calls.append)
    assert calls == landed


def test_a_workspace_holding_an_uncommitted_reviewed_diff_is_never_landed_or_removed(
    fx: toy.Fixture, capsys
) -> None:
    toy.build(fx, "kgme/tool.py", "VALUE = 1\n")
    toy.write(fx.tree, "kgme/more.py", "MORE = 1\n")
    toy.git(fx.tree, "add", "--", "kgme/more.py")
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2, out
    assert f"workspace {toy.NAME} holds uncommitted changes" in out
    assert toy.state(fx) == before
    assert (fx.main / toy.HANDOFF_REL).exists()
    assert (fx.tree / "kgme" / "more.py").read_text() == "MORE = 1\n"
    assert "kgme/more.py" in toy.git(fx.tree, "diff", "--cached", "--name-only")


@pytest.mark.parametrize(("branch", "landed"), [(toy.LOOP_BRANCH, True), ("main", False)])
def test_kgme_loop_lands_on_its_workspace_branch(
    fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch, branch: str, landed: bool
) -> None:
    as_cli(fx, monkeypatch)
    calls = recording(monkeypatch, 3)
    tree = fx.main.parent / "loop"
    if branch == "main":
        tree = fx.main
    else:
        toy.git(fx.main, "worktree", "add", "--quiet", "-b", branch, str(tree), "main")
    seen: dict = {}

    def fake_loop(queue, workspace, places, *rest, **more) -> int:
        seen.update(more)
        if more.get("land") is not None:
            more["land"](HANDOFF)
        return 0

    monkeypatch.setattr(loop, "run_loop", fake_loop)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: loop_places(fx))
    fx.settings["models"] = {"builder": BUILDER}
    args = argparse.Namespace(queue=HANDOFF, workspace=str(tree), stall_minutes=1)
    assert cli.run_loop(args) == 0
    assert calls == ([(HANDOFF, branch, True)] if landed else [])
