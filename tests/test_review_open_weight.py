import sys
from pathlib import Path

import pytest

from kgme import config, crew, crew_io, loop, nous_review, review, review_io, review_run
from tests import test_land as toy
from tests import test_land_two as two

pytestmark = pytest.mark.blocking

fx = toy.fx
CODE = "kgme/tool.py"
NAMES = ("deepseek-v4.1-flash:cloud", "nous:deepseek/deepseek-v9", "codellama")
UNITS = (f"{toy.HANDOFF}:plan", toy.UNIT, f"{toy.HANDOFF}:integration")
PLAN = f"# Plan: {toy.HANDOFF}\n\n## Task: build\noutputs: `{CODE}`\nacceptance: `true`\nBuild.\n"
JOINED = (
    "codellama", "deephermes", "chatglm", "nous:nousresearch/deephermes-4", "acme/CodeLlama-70b",
    "nous:z-ai/chatglm4:free", "codeqwen1.5",
)  # fmt: skip
CLOSED = (
    "claude-fable-5-2", "claude-sonnet-5-6", "claude-opus-5-6", "openai/gpt-6.3-astra",
    "gpt-5.6-sol",
)  # fmt: skip


@pytest.fixture
def started(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    models: list[str] = []

    def reviewer(prompt: str, model: str, root: Path, out: Path, stream: Path):
        models.append(model)
        review_io.write_text(stream, two.reply())
        return 0, two.reply(), ""

    def attempt(model: str, *rest: object) -> tuple[int, str, str]:
        models.append(model)
        return 0, two.reply(), ""

    settings = {
        **fx.settings,
        "models": {"builder": toy.BUILDER, "reviewer": toy.REVIEWER, "arbiter": "a"},
        "hooks": {"read_only_tools": [], "human_paths": [], "blocklist": []},
    }
    fx.settings = settings
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_io, "run_reviewer", reviewer)
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: (0, "1 passed\n", "a" * 40))
    monkeypatch.setattr(nous_review, "read_text_to_send", lambda *a, **k: "text")
    monkeypatch.setattr(nous_review, "run_attempt", attempt)
    return models


def cycles(fx: toy.Fixture, unit: str) -> list[dict]:
    found = review_io.read_handoff_events(unit, toy.dirs(fx))
    return [e for e in found if (e["key"] or "").startswith("review:")]


def files(fx: toy.Fixture) -> list[Path]:
    return sorted(p for p in fx.main.rglob("*") if ".git" not in p.parts)


def staged(fx: toy.Fixture) -> str:
    toy.write(fx.tree, CODE, "VALUE = 1\n")
    toy.git(fx.tree, "add", "--", CODE)
    return review_io.read_staged_patch(fx.tree)


@pytest.mark.parametrize("dry", [False, True])
@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("unit", UNITS)
def test_a_cycle_never_starts_an_open_weight_reviewer(
    fx: toy.Fixture, capsys, started: list[str], unit: str, name: str, dry: bool
) -> None:
    diff, places = staged(fx), two.places_for(fx)
    before = files(fx)
    code = review_run.run_cycle(
        unit, name, "", diff, places, dry, backoff=(), is_plan=unit.endswith(":plan")
    )
    assert code == 3
    assert f"{name} {review.NEVER_REVIEWS}" in capsys.readouterr().out
    assert started == [] and files(fx) == before
    assert review_io.read_handoff_events(unit, places.dirs) == []


@pytest.mark.parametrize("name", NAMES)
def test_a_crew_plan_stops_after_one_plan(
    fx: toy.Fixture, capsys, started: list[str], name: str
) -> None:
    asked: list[int] = []

    def planner(request: str, number: int) -> str:
        asked.append(number)
        return f"{PLAN}\nPlan {number}.\n"

    toy.write(fx.main, "control/review/plan-prompt.md", "$HANDOFF $CYCLE\n")
    places = two.places_for(fx)
    folder = places.scratch / "crew" / "R"
    tasks, telemetry = crew_io.run_plan_loop(
        toy.HANDOFF, fx.main, fx.settings, places, "R", None, planner, name, [], None, folder
    )
    assert tasks is None and telemetry["stopped"]
    assert asked == [1] and started == [] and cycles(fx, UNITS[0]) == []
    assert review.NEVER_REVIEWS in capsys.readouterr().out


@pytest.mark.parametrize("name", NAMES)
def test_a_crew_task_ends_its_loop_after_one_builder(
    fx: toy.Fixture, capsys, monkeypatch, started: list[str], name: str
) -> None:
    staged(fx)
    places = two.places_for(fx)
    task = crew.Task(toy.HANDOFF, "build", (CODE,), "true", "codex", "gpt-6-astra")
    monkeypatch.setattr(loop, "start_caffeinate", lambda: None)
    monkeypatch.setattr(loop, "read_versions", lambda: {"claude": "0", "codex": "0"})
    monkeypatch.setattr(loop, "read_group", lambda: [])
    turns: list[str] = []

    def supervise(_run: object) -> tuple[str, str]:
        turns.append(name)
        if len(turns) > 1:
            pytest.fail("a second builder started")
        return crew_io.run_codex_cycle(fx.main, fx.settings, places, task, fx.tree, name)

    code = loop.run_loop(
        [toy.UNIT], fx.tree, places, [], None, argv_for=lambda *a: [sys.executable, "-c", ""],
        poll=0.01, grace=0.1, after_exit=supervise,
    )  # fmt: skip
    assert code == 1 and turns == [name] and started == [] and cycles(fx, toy.UNIT) == []
    recorded = review_io.read_handoff_events(toy.UNIT, places.dirs)
    assert f"loop {toy.UNIT} halted" in recorded[-1]["summary"]
    assert review.NEVER_REVIEWS in capsys.readouterr().out
    assert toy.git(fx.tree, "log", "--format=%s", "-1") == "seed"


@pytest.mark.parametrize("name", NAMES)
def test_a_crew_integration_is_refused_and_leaves_no_tree(
    fx: toy.Fixture, capsys, started: list[str], name: str
) -> None:
    diff, head = staged(fx), toy.git(fx.main, "rev-parse", "HEAD")
    trees = toy.git(fx.main, "worktree", "list")
    places = two.places_for(fx)
    assert crew_io.run_integration_review(fx.main, head, UNITS[2], name, diff, places) == 3
    assert started == [] and review_io.read_handoff_events(UNITS[2], places.dirs) == []
    assert toy.git(fx.main, "worktree", "list") == trees
    assert review.NEVER_REVIEWS in capsys.readouterr().out


def test_a_closed_reviewer_still_runs(fx: toy.Fixture, started: list[str]) -> None:
    diff, places = staged(fx), two.places_for(fx)
    assert review_run.run_cycle(toy.UNIT, toy.REVIEWER, "", diff, places, False, backoff=()) == 0
    assert started == [toy.REVIEWER] and len(cycles(fx, toy.UNIT)) == 2


@pytest.mark.parametrize("name", JOINED)
def test_a_family_at_the_end_of_a_longer_word_is_open_weight(name: str) -> None:
    assert review.is_open_weight(name)


@pytest.mark.parametrize("name", [*CLOSED, *(f"nous:{name}" for name in CLOSED)])
def test_the_closed_names_are_never_caught(name: str) -> None:
    assert not review.is_open_weight(name)
