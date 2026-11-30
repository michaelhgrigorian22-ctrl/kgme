"""The integration review reads the crew's own diff, from the merge base (HANDOFF-0103 part 2).

Purpose: when `main` gains commits during a crew run (the ledger commits of `kgme sync`), a
two-dot diff from the moved trunk shows them as reverted, and the integration review blocks
on deletions the branch never made (AUDIT-0194 F1). From the merge base, the patch and the
screen's changed paths hold only the crew's own changes; with no trunk movement they are the
same as before.
Inputs: `tests/test_crew_run.py`'s fixture repository, stubs and toy reviewer.
Outputs: pytest assertions.
Side effects: repositories, worktrees and streams under `tmp_path` only.
"""

import dataclasses
import subprocess
from pathlib import Path

import pytest

from kgme import crew_io, ledger, workspace
from tests.test_crew_run import (
    GIT,
    HANDOFF,
    PLAN_GOOD,
    bin_with_fake_codex,
    fixture_main,
    stub_gate,
    stub_task,
    unit_id,
)

MOVED = "logs/ledger/2026-11.jsonl"


def run_toy_crew(tmp_path: Path, monkeypatch, capsys, tag: str, move_trunk: bool):
    """One toy crew to `awaiting approval`, its streams under `tmp_path`; with `move_trunk`,
    `main` gains a ledger commit while task a builds. Returns the main checkout, the patch the
    integration review was given, the screen, and the integration head."""
    monkeypatch.setenv("PATH", bin_with_fake_codex(tmp_path))
    h = unit_id(tag)
    main, settings, places = fixture_main(tmp_path, h)
    dirs = ledger.read_test_dirs(settings)
    places = dataclasses.replace(
        places, dirs=ledger.Dirs(tmp_path / "ledger", tmp_path / "trace", dirs.read_only_tools)
    )
    build = stub_task({"c": "halted"})

    def run_task(main_, settings_, places_, task, ws, *rest):
        result = build(main_, settings_, places_, task, ws, *rest)
        if move_trunk and task.name == "a":
            (main / MOVED).parent.mkdir(parents=True, exist_ok=True)
            (main / MOVED).write_text('{"v":1}\n')
            subprocess.run([*GIT, "add", "--", MOVED], cwd=main, check=True)
            subprocess.run([*GIT, "commit", "-q", "-m", "ledger: 1 event"], cwd=main, check=True)
        return result

    given: list[str] = []
    real = crew_io.run_integration_review

    def spy(main_, head, int_unit, reviewer, patch, places_):
        given.append(patch)
        return real(main_, head, int_unit, reviewer, patch, places_)

    monkeypatch.setattr(crew_io, "run_integration_review", spy)
    code = crew_io.run_crew(
        h, main, settings, places, [], None, planner=lambda r, c: PLAN_GOOD.replace(HANDOFF, h),
        run_task=run_task, merge_gate=stub_gate(),
    )  # fmt: skip
    screen = capsys.readouterr().out
    assert code == 0, screen
    assert len(given) == 1, screen
    head = subprocess.run(
        ["git", "rev-parse", workspace.integration_branch(h)],
        cwd=main, capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    return main, given[0], screen, head


@pytest.mark.blocking
def test_a_trunk_commit_during_the_run_is_not_in_the_integration_diff(
    tmp_path, monkeypatch, capsys
) -> None:
    main, patch, screen, head = run_toy_crew(tmp_path, monkeypatch, capsys, "M", True)
    trunk_files = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "main"], cwd=main, capture_output=True, text=True
    ).stdout.split()
    assert MOVED in trunk_files, "the trunk did move"
    assert "kgme/toy_a.py" in patch and "kgme/toy_b.py" in patch
    assert MOVED not in patch, "a trunk commit is not shown as reverted"
    assert MOVED not in screen and "kgme/toy_a.py" in screen, screen


@pytest.mark.blocking
def test_with_no_trunk_movement_the_integration_diff_is_the_two_dot_diff(
    tmp_path, monkeypatch, capsys
) -> None:
    main, patch, _, head = run_toy_crew(tmp_path, monkeypatch, capsys, "N", False)
    two_dot = subprocess.run(
        ["git", "diff", "--no-renames", "main", head], cwd=main, capture_output=True, text=True
    ).stdout
    assert patch == two_dot and "kgme/toy_a.py" in patch
