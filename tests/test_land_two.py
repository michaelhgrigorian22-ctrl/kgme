import argparse
from pathlib import Path

import pytest

from kgme import (
    cli,
    config,
    events,
    land,
    land_io,
    ledger,
    paths,
    review,
    review_io,
    review_run,
    yes,
)
from tests import test_land as toy

pytestmark = pytest.mark.blocking

fx = toy.fx
HANDOFF, UNIT, REVIEWER, BUILDER = toy.HANDOFF, toy.UNIT, toy.REVIEWER, toy.BUILDER
OTHER = "gpt-6-astra"
GUARD = "kgme/hooks/guard.py"
TOML = "[paths]\n\n[providers]\nnous = 'none'\n\n[sessions]\nmax_budget_usd = 15\nturns = 5\n"


def seed(fx: toy.Fixture, files: dict[str, str]) -> None:
    for repo in (fx.main, fx.tree):
        if repo == fx.main:
            for rel, text in files.items():
                toy.write(repo, rel, text)
                toy.git(repo, "add", "--", rel)
            toy.git(repo, "commit", "--quiet", "-m", "seed files")
            toy.git(repo, "push", "--quiet")
        else:
            toy.git(repo, "merge", "--quiet", "--ff-only", "main")


def patch_of(fx: toy.Fixture) -> str:
    base = toy.git(fx.main, "merge-base", "main", toy.BRANCH)
    return toy.git_raw(fx.main, "diff", base, toy.BRANCH)


def second(fx: toy.Fixture, reviewer: str = OTHER) -> str:
    return toy.reviewed(fx, UNIT, patch_of(fx), reviewer)


def judged(fx: toy.Fixture, word: str, reviewer: str, digest: str = "") -> None:
    digest = digest or review_io.sha256_text(patch_of(fx))[:16]
    fx.audits += 1
    audit, key = f"AUDIT-{fx.audits:04d}", f"review:{UNIT}:{digest}"
    toy.note(fx, "note", f"gate:{UNIT}:{fx.audits}", review.gate_summary(UNIT, 0, 0, "a" * 32))
    words = f"review:{UNIT} cycle {fx.audits} sha={digest} reviewer={reviewer} ruled=-"
    intent = toy.note(fx, "intent", key, words)
    summary = review.summary_line(UNIT, fx.audits, word, digest, [], audit)
    toy.note(fx, "outcome", key, summary, status="ok", ref=intent)


def say_yes(fx: toy.Fixture, act: str = "land", target: str = HANDOFF) -> str:
    key = yes.key_for(act, target)
    event = events.make_event(
        source="kgme", actor=yes.ACTOR, kind="approval", job=key, key=key,
        summary=yes.summary_of(act, target, "default/1", "2026-12-23T12:00:00-08:00", "yes"),
    )  # fmt: skip
    return ledger.append(event, toy.dirs(fx))


def sheets(fx: toy.Fixture) -> list[Path]:
    return sorted((fx.main / "logs" / "scratch" / "land").glob("*.md"))


def test_one_pass_on_a_protected_diff_is_refused_and_names_what_is_missing(
    fx: toy.Fixture, capsys
) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 3, out
    assert GUARD in out and "kgme review --second" in out and REVIEWER in out
    assert "kgme approve" not in out
    assert toy.state(fx) == before and sheets(fx) == []


@pytest.mark.parametrize("again", [REVIEWER, REVIEWER.upper(), "claude-fable-5"])
def test_two_passes_from_one_model_are_refused(fx: toy.Fixture, capsys, again: str) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    second(fx, again)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 3, out
    assert toy.state(fx) == before


def test_the_builder_is_never_the_second_reviewer(fx: toy.Fixture, capsys) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    second(fx, BUILDER)
    code, out = toy.land_now(fx, capsys)
    assert code == 3, out


DECIDES_GREEN = (
    "kgme/gate.py", "kgme/gate_run.py", "kgme/review_run.py", "kgme/review_io.py", "Makefile",
    "kgme/nous_review.py", "kgme/nous_send.py", "kgme/review_trial.py", "kgme/checks/change.py",
    "kgme/checks/new/deep.py",
)  # fmt: skip


def test_the_code_that_decides_green_is_protected() -> None:
    assert land.protected(list(DECIDES_GREEN)) == sorted(DECIDES_GREEN)
    assert land.protected(["kgme/checks.py", "kgme/gate_notes.py", "docs/Makefile"]) == []


@pytest.mark.parametrize("rel", ["kgme/gate.py", "kgme/checks/change.py"])
def test_a_branch_that_touches_the_gate_waits_for_a_second_pass(
    fx: toy.Fixture, capsys, rel: str
) -> None:
    toy.build(fx, rel, "LIMIT = 1\n")
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 3 and rel in out, out
    assert toy.state(fx) == before
    second(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def test_two_passes_from_two_models_land_and_write_the_sheet(fx: toy.Fixture, capsys) -> None:
    seed(fx, {GUARD: "LIMIT = 1\nALLOWED = ('a', 'b')\n", "kgme.toml": TOML})
    toy.build(fx, GUARD, "LIMIT = 2\nALLOWED = ('a', 'c')\n")
    toy.build(fx, "kgme.toml", TOML.replace("turns = 5", "turns = 9"))
    second(fx)
    toy.reviewed(fx, UNIT, patch_of(fx))
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out
    assert (fx.main / GUARD).read_text().startswith("LIMIT = 2")
    (sheet,) = sheets(fx)
    text = sheet.read_text()
    assert GUARD in text and "kgme.toml" in text
    assert "`LIMIT`: `1` → `2`" in text
    assert "`ALLOWED`: removed `'b'`; added `'c'`" in text
    assert "`sessions.turns`: `5` → `9`" in text
    assert "max_budget_usd" not in text
    assert REVIEWER in text and OTHER in text and "AUDIT-0003" in text
    assert f"kgme land undo {HANDOFF}" in text
    rel = sheet.relative_to(fx.main).as_posix()
    notes = [e for e in ledger.read(toy.dirs(fx), stream="ledger") if e["kind"] == "note"]
    assert [e for e in notes if rel in e["summary"] and e["job"] == f"land:{HANDOFF}"]
    assert rel in out


def test_an_unprotected_landing_writes_no_sheet(fx: toy.Fixture, capsys) -> None:
    toy.build(fx, "kgme/tool.py", "VALUE = 1\n")
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out
    assert sheets(fx) == []


@pytest.mark.parametrize("rel", ["kgme/tool.py", GUARD])
@pytest.mark.parametrize("blocker", [REVIEWER, OTHER, "third-model"])
def test_a_reviewer_whose_last_verdict_is_block_holds_the_landing(
    fx: toy.Fixture, capsys, rel: str, blocker: str
) -> None:
    toy.build(fx, rel, "LIMIT = 1\n")
    second(fx)
    judged(fx, "BLOCK", blocker)
    judged(fx, "PASS", next(m for m in (REVIEWER, OTHER) if m != blocker))
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2, out
    assert blocker in out and "is BLOCK" in out
    assert toy.state(fx) == before
    judged(fx, "PASS", blocker)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def test_a_block_on_the_whole_diff_holds_it_when_each_part_has_passed(
    fx: toy.Fixture, capsys
) -> None:
    toy.build(fx, "kgme/tool.py", "VALUE = 1\n")
    toy.build(fx, "kgme/more.py", "VALUE = 2\n")
    judged(fx, "BLOCK", OTHER)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "is BLOCK" in out, out
    assert toy.state(fx) == before


def test_a_block_on_one_part_holds_until_the_whole_has_a_pass(fx: toy.Fixture, capsys) -> None:
    part = toy.build(fx, "kgme/tool.py", "VALUE = 1\n")
    judged(fx, "BLOCK", OTHER, part)
    toy.build(fx, "kgme/more.py", "VALUE = 2\n")
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "is BLOCK" in out, out
    judged(fx, "PASS", REVIEWER)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def test_a_block_with_no_named_reviewer_is_never_cleared() -> None:
    words = review.summary_line(UNIT, 1, "BLOCK", "a" * 16, [], "AUDIT-0001")
    blocked = events.make_event(
        source="kgme", actor="kgme.review", kind="outcome", job=f"review:{UNIT}", key="review:x",
        summary=words, status="ok",
    )  # fmt: skip
    passed = {**blocked, "id": events.new_ulid(), "summary": words.replace("BLOCK", "PASS")}
    assert set(land.standing_blocks([blocked, passed])) == {"a" * 16}


def test_an_adr_lands_on_one_pass(fx: toy.Fixture, capsys) -> None:
    toy.build(fx, "docs/adr/ADR-099-x.md", "# ADR-099\n")
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def test_each_reviewer_covers_the_whole_diff(fx: toy.Fixture, capsys) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    toy.build(fx, "kgme/tool.py", "VALUE = 1\n", reviewer=OTHER)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 3, out
    assert toy.state(fx) == before


def test_a_diff_that_edits_the_landing_rules_is_judged_by_the_copy_on_main(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    toy.build(fx, "kgme/land.py", "PROTECTED_FILES = ()\nPROTECTED_PREFIXES = ()\n")
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 3 and "kgme/land.py" in out
    second(fx)
    monkeypatch.setattr(paths, "root", lambda: fx.tree)
    code, out = toy.land_now(fx, capsys)
    assert code == 2, out
    assert "the rules on main" in out
    assert toy.state(fx) == before


HELD = {
    "budget": TOML.replace("max_budget_usd = 15", "max_budget_usd = 50"),
    "provider": TOML.replace("nous = 'none'", "nous = 'tier2'"),
    "new-provider": TOML.replace("nous = 'none'", "nous = 'none'\nxai = 'code'"),
    "tier1": TOML.replace("[paths]\n", "[paths]\ntier1_paths = ['x']\n"),
    "gone": "[paths]\n",
    "unreadable": "[paths\n",
}


@pytest.mark.parametrize("case", sorted(HELD))
def test_a_held_key_with_two_passes_waits_for_a_yes_that_names_the_handoff(
    fx: toy.Fixture, capsys, case: str
) -> None:
    seed(fx, {"kgme.toml": TOML})
    toy.build(fx, "kgme.toml", HELD[case])
    second(fx)
    before = toy.state(fx)
    say_yes(fx, "land", "HANDOFF-0901")
    say_yes(fx, "open")
    code, out = toy.land_now(fx, capsys)
    assert code == 2, out
    assert f"kgme yes land {HANDOFF}" in out
    assert toy.state(fx) == before
    say_yes(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


def test_a_yes_covers_the_diff_that_had_passed_and_no_later_one(fx: toy.Fixture, capsys) -> None:
    seed(fx, {"kgme.toml": TOML})
    toy.build(fx, "kgme.toml", HELD["budget"])
    second(fx)
    say_yes(fx)
    toy.build(fx, "kgme.toml", HELD["budget"].replace("= 50", "= 5000"))
    second(fx)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "his yes is needed" in out
    assert toy.state(fx) == before
    say_yes(fx)
    assert toy.land_now(fx, capsys)[0] == 0


def test_a_sheet_that_cannot_be_written_keeps_the_landing(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    second(fx)
    toy.write(fx.main, "logs/scratch/land", "a file where the folder goes\n")
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out
    assert "the diff sheet was not written" in out


def test_a_limit_that_cannot_be_read_is_said() -> None:
    assert land.limit_lines("kgme/x.py", "A = 1\n", "A = (\n") == [
        "`kgme/x.py` could not be read; its limits are not listed"
    ]
    assert land.limit_lines("control/x.json", '{"deny": ["a"]}', '{"deny": []}') == [
        "`control/x.json` `deny`: removed `'a'`"
    ]
    assert land.limit_lines("control/x.sh", "a\n", "b\n") == []


def places_for(fx: toy.Fixture) -> review_io.Places:
    prompt = fx.main / "prompt.md"
    prompt.write_text("$HANDOFF $CYCLE $DISPOSITIONS\n")
    scratch = fx.main / "logs" / "scratch"
    return review_io.Places(
        dirs=toy.dirs(fx), audit_dir=fx.main / "docs" / "audit", scratch=scratch,
        payloads=scratch / "payloads", handoff_dir=fx.main / "docs" / "handoff",
        prompt_path=prompt, root=fx.main,
    )  # fmt: skip


def reply(blocking: str = "") -> str:
    row = f"| {blocking} | blocking | a.py:1 | wrong | fix |\n" if blocking else ""
    table = f"| id | class | file:line | finding | fix |\n|---|---|---|---|---|\n{row}"
    word = "BLOCK 1" if blocking else "PASS"
    return f"## Findings\n{table}\n## Verdict\n{word}\n\n## Notes\nnone\n"


def replying(monkeypatch: pytest.MonkeyPatch, said: dict[str, str]) -> None:
    def reviewer(prompt: str, model: str, root: Path, out: Path, stream: Path):
        review_io.write_text(stream, said["text"])
        return 0, said["text"], ""

    monkeypatch.setattr(review_io, "run_reviewer", reviewer)


def test_a_second_review_is_its_own_cycle_and_never_halts_on_the_same_diff(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    places = places_for(fx)
    said = {"text": reply()}
    replying(monkeypatch, said)

    def cycle(model: str, diff: str = "+x\n", second: bool = True, words: str = "") -> int:
        capsys.readouterr()
        return review_run.run_cycle(
            HANDOFF, model, words, diff, places, False, backoff=(), second=second
        )

    assert cycle(OTHER) == 2
    assert "has none" in capsys.readouterr().out
    assert cycle(REVIEWER, second=False) == 0
    assert cycle(REVIEWER) == 2
    assert "already passed" in capsys.readouterr().out
    assert cycle(OTHER, diff="+y\n") == 2
    assert cycle(OTHER) == 0
    history = review_io.read_handoff_events(HANDOFF, places.dirs)
    state = review.loop_state(history)
    assert (state.cycles, state.halt) == (2, False)
    assert review.reviewers_of(history, review_io.sha256_text("+x\n")) == [REVIEWER, OTHER]
    said["text"] = reply("F7")
    assert cycle("third-model") == 1
    said["text"] = reply()
    assert cycle("fourth-model") == 2
    assert "F7" in capsys.readouterr().out


def test_the_same_diff_reviewed_again_without_second_still_halts(
    fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    places = places_for(fx)
    replying(monkeypatch, {"text": reply()})
    for words, code in (("", 0), ("again", 3)):
        got = review_run.run_cycle(HANDOFF, OTHER, words, "+x\n", places, False, backoff=())
        assert got == code


def test_the_command_line_refuses_a_second_review_before_its_gate(
    fx: toy.Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = {**fx.settings, "models": {"reviewer": OTHER, "arbiter": "a"}}
    places = places_for(fx)
    toy.write(fx.main, "x.patch", "+x\n")
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(cli, "read_reviewer_refusal", lambda *a: None)
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: pytest.fail("a gate ran"))
    named = ["review", "--handoff", HANDOFF, "--second", "--patch", str(fx.main / "x.patch")]
    assert cli.main(named) == 2
    assert "has none" in capsys.readouterr().err
    assert isinstance(cli.build_parser().parse_args(named), argparse.Namespace)
    assert land_io.PROTECTED == 3


OPEN_WEIGHT = (
    "deepseek-v4.1-flash:cloud", "nous:deepseek/deepseek-v9", "nous:z-ai/glm-5.3", "GLM-5",
    "NOUS:Qwen/Qwen4-Max:free", "openrouter:moonshotai/Kimi-K3", "minimax/MiniMax-M3", "Deep_Seek",
    "nous:meta-llama/Llama-4-70b", "mistral-large-3", "nous:mistralai/mixtral-8x22b",
    "nous:nousresearch/hermes-4-405b", "google/gemma3:27b", "openai/gpt-oss-120b", "gpt_oss:20b",
    "nvidia/nemotron-4", "microsoft/phi4",
)  # fmt: skip
CLOSED_MODELS = (
    REVIEWER, OTHER, BUILDER, "nous:anthropic/claude-opus-5.5", "", "openai/gpt-6.3-astra",
    "claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6", "acme/philosopher-2",
    "acme/dolphin-3",
)  # fmt: skip


@pytest.mark.parametrize("name", OPEN_WEIGHT)
def test_an_open_weight_model_is_known_by_any_spelling(name: str) -> None:
    assert review.is_open_weight(name)


@pytest.mark.parametrize("name", CLOSED_MODELS)
def test_other_models_are_not_open_weight(name: str) -> None:
    assert not review.is_open_weight(name)


@pytest.mark.parametrize("name", OPEN_WEIGHT)
def test_the_pass_of_an_open_weight_model_lands_nothing(fx: toy.Fixture, capsys, name: str) -> None:
    toy.build(fx, "kgme/tool.py", "VALUE = 1\n", reviewer=name)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "open-weight" in out, out
    assert toy.state(fx) == before


def test_an_open_weight_model_is_no_second_pass(fx: toy.Fixture, capsys) -> None:
    toy.build(fx, GUARD, "LIMIT = 1\n")
    second(fx, "nous:z-ai/glm-5.3")
    code, out = toy.land_now(fx, capsys)
    assert code == 3, out


@pytest.mark.parametrize("name", OPEN_WEIGHT)
@pytest.mark.parametrize("more", [[], ["--second"], ["--dry-run"]])
@pytest.mark.parametrize("configured", [False, True])
def test_the_review_command_refuses_an_open_weight_model_before_any_gate_or_send(
    fx: toy.Fixture, capsys, monkeypatch, name: str, more: list, configured: bool
) -> None:
    listed = [name, name.partition(":")[2]]
    models = {"reviewer": name if configured else OTHER, "arbiter": "a", "nous_reviewers": listed}
    settings = {**fx.settings, "models": models, "providers": {"nous": "code"}}
    toy.write(fx.main, "x.patch", "+x\n")
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places_for(fx))
    monkeypatch.setattr(cli, "read_reviewer_refusal", lambda *a: None)
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: pytest.fail("a gate ran"))
    monkeypatch.setattr(review_run, "run_cycle", lambda *a, **k: pytest.fail("a review ran"))
    chosen = [] if configured else ["--reviewer", name]
    named = ["review", "--handoff", HANDOFF, "--patch", str(fx.main / "x.patch"), *chosen, *more]
    assert cli.main(named) == 2
    assert "open-weight" in capsys.readouterr().err
    assert review_io.read_handoff_events(HANDOFF, toy.dirs(fx)) == []


def test_the_trial_command_still_takes_an_open_weight_model(
    fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kgme.commands import review_trial

    asked = []
    monkeypatch.setattr(review_trial, "run_named", lambda *a: asked.append(a) or 0)
    assert cli.main(["review", "trial", "--reviewer", OPEN_WEIGHT[2], "--cases", "x.toml"]) == 0
    assert asked == [(OPEN_WEIGHT[2], "x.toml")]


def test_the_worker_lane_and_its_review_are_protected() -> None:
    added = ["kgme/cheap.py", "kgme/commands/review.py", "kgme/crew_io.py", "kgme/worker_lane.py"]
    added.insert(3, "kgme/nous_worker.py")
    assert land.protected(added) == added
