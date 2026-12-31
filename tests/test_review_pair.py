import dataclasses
import re
import threading
import time
from pathlib import Path

import pytest

from kgme import (
    cli,
    config,
    events,
    gate,
    land,
    ledger,
    review,
    review_io,
    review_parse,
    review_run,
)
from tests import test_land as toy
from tests import test_land_two as two

pytestmark = pytest.mark.blocking

fx = toy.fx
UNIT, ONE, TWO, GUARD = toy.UNIT, toy.REVIEWER, two.OTHER, two.GUARD
PASS, BLOCK = two.reply(), two.reply("F1")
RESOLVED = BLOCK.replace("BLOCK 1", "PASS").replace("| blocking |", "| blocking, resolved |")
WAIT = 20.0
PROMPT = "cycle $CYCLE\n$PRIOR_FINDINGS\n$DISPOSITIONS\n$PATCH_PATH\n"
HEAD = "| id | class |"


class Bench:
    def __init__(self, fx: toy.Fixture, places: review_io.Places) -> None:
        self.fx, self.places = fx, places
        self.gates: list[str] = []
        self.gate_code = 0
        self.replies: dict[str, str] = {ONE: PASS, TWO: PASS}
        self.codes: dict[str, int] = {}
        self.last_to_end = ""
        self.meeting: threading.Barrier | None = None
        self.asked: list[tuple[str, str]] = []
        self.outs: list[Path] = []

    def history(self) -> list[dict]:
        return review_io.read_handoff_events(UNIT, self.places.dirs)

    def of(self, kind: str, status: str | None = None) -> list[dict]:
        return [e for e in self.history() if e["kind"] == kind and e["status"] == status]

    def state(self) -> review.LoopState:
        return review.loop_state(self.history())

    def gate(self, root: Path, since: str | None = None, scope: str = gate.DIFF):
        self.gates.append(scope)
        said = "2 failed\n" if self.gate_code else "1 passed\n"
        return self.gate_code, said, review_io.run_tree_snapshot(root)

    def reviewer(self, prompt: str, model: str, root: Path, out: Path, stream: Path):
        self.asked.append((model, prompt))
        self.outs += [out, stream]
        if self.meeting is not None:
            self.meeting.wait(WAIT)
        ends = time.monotonic() + WAIT
        while model == self.last_to_end and not self.of("outcome", "ok"):
            assert time.monotonic() < ends, "the other review never ended"
            time.sleep(0.01)
        review_io.write_text(stream, f"stream of {model}")
        code = self.codes.get(model, 0)
        return code, "" if code else self.replies[model], ""

    def stage(self, text: str = "LIMIT = 1\n") -> None:
        toy.write(self.fx.tree, GUARD, text)
        toy.git(self.fx.tree, "add", "--", GUARD)

    def run(self, *more: str, model: str = ONE) -> int:
        return cli.main(["review", "--handoff", UNIT, "--reviewer", model, *more])

    def pair(self, *more: str) -> int:
        return self.run("--also", TWO, *more)

    def answer(self) -> list[str]:
        toy.write(self.fx.main, "logs/scratch/answer.md", "All answered.")
        return ["--dispositions", str(self.fx.main / "logs/scratch/answer.md")]

    def land(self, capsys) -> tuple[int, str]:
        toy.git(self.fx.tree, "commit", "--quiet", "--only", GUARD, "-m", "crew: build")
        return toy.land_now(self.fx, capsys)

    def audits(self) -> dict[str, str]:
        texts = [p.read_text() for p in sorted(self.places.audit_dir.glob("AUDIT-*.md"))]
        return {re.search(r"^reviewer: (\S+)$", t, re.M)[1]: t for t in texts}

    def reviewer_of(self, outcome: dict) -> str:
        (asked,) = [e for e in self.of("intent") if e["id"] == outcome["ref"]]
        return review.REVIEWER_TOKEN.search(asked["summary"])["model"]


@pytest.fixture
def bench(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch) -> Bench:
    places = dataclasses.replace(two.places_for(fx), workspace=fx.tree)
    places.prompt_path.write_text(PROMPT)
    settings = {**fx.settings, "models": {"reviewer": ONE, "arbiter": "a"}}
    made = Bench(fx, places)
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(review_run, "_jittered", lambda seconds: 0)
    monkeypatch.setattr(cli, "read_reviewer_refusal", lambda *a: None)
    monkeypatch.setattr(cli, "read_task_contract", lambda *a: "")
    monkeypatch.setattr(review_io, "run_make_check", made.gate)
    monkeypatch.setattr(review_io, "run_reviewer", made.reviewer)
    return made


def ids_in(text: str) -> list[str]:
    return [f.id for f in review_parse.parse_findings(text)]


def test_one_check_two_intents_that_name_it_and_both_passes_land(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.pair() == 0
    out = capsys.readouterr().out
    assert out.count("PASS: ") == 2 and out.count(HEAD) == 2
    assert bench.gates == [gate.FULL]
    (noted,) = [e for e in bench.of("note") if gate.is_gate(e)]
    intents = bench.of("intent")
    assert [review.named_gate(e["summary"]) for e in intents] == [noted["id"]] * 2
    outcomes = bench.of("outcome", "ok")
    assert {bench.reviewer_of(e) for e in outcomes} == {ONE, TWO}
    assert intents[1]["parent"] == intents[0]["id"]
    assert len(bench.audits()) == 2 and len(set(bench.outs)) == 4
    streams = {(bench.places.root / e["payload_ref"]).read_text() for e in outcomes}
    assert streams == {f"stream of {ONE}", f"stream of {TWO}"}
    patches = {prompt.splitlines()[-1] for _, prompt in bench.asked}
    assert len(patches) == 2
    for named in patches:
        assert (bench.fx.tree / named).read_text().startswith("diff --git")
    code, said = bench.land(capsys)
    assert code == 0, said


def test_the_reviewers_overlap_in_time(bench: Bench) -> None:
    bench.stage()
    bench.meeting = threading.Barrier(2)
    assert bench.pair() == 0
    assert len(bench.asked) == 2


def test_second_reuses_the_green_check_of_the_same_tree(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run() == 0
    (noted,) = [e for e in bench.of("note") if gate.is_gate(e)]
    capsys.readouterr()
    assert bench.run("--second", model=TWO) == 0
    assert noted["id"] in capsys.readouterr().out
    assert len(bench.gates) == 1
    assert [review.named_gate(e["summary"]) for e in bench.of("intent")] == [noted["id"]] * 2
    code, said = bench.land(capsys)
    assert code == 0, said


def test_one_changed_byte_after_the_gate_runs_the_check(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run() == 0
    toy.write(bench.fx.tree, "README.md", "seed!\n")
    assert bench.run("--second", model=TWO) == 0
    assert len(bench.gates) == 2
    toy.git(bench.fx.tree, "checkout", "--quiet", "--", "README.md")
    code, said = bench.land(capsys)
    assert code == 0, said


@pytest.mark.parametrize("later", ["red", "narrow", "no tree"])
def test_a_later_gate_that_is_not_full_and_green_is_not_reused(bench: Bench, later: str) -> None:
    bench.stage()
    assert bench.run() == 0
    tree = "" if later == "no tree" else review_io.run_tree_snapshot(bench.fx.tree)
    code = int(later == "red")
    tail = " scope=documents seconds=3" if later == "narrow" else ""
    toy.note(bench.fx, "note", f"gate:{UNIT}:2", review.gate_summary(UNIT, code, code, tree) + tail)
    assert bench.run("--second", model=TWO) == 0
    assert len(bench.gates) == 2


def test_a_tree_that_cannot_be_read_runs_the_check(bench: Bench, monkeypatch) -> None:
    bench.stage()
    assert bench.run() == 0
    monkeypatch.setattr(review_io, "run_tree_snapshot", lambda root: "")
    assert bench.run("--second", model=TWO) == 0
    assert len(bench.gates) == 2


def test_second_that_skips_the_check_leans_on_no_gate(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run() == 0
    assert bench.run("--second", "--skip-check", model=TWO) == 0
    assert review.named_gate(bench.of("intent")[-1]["summary"]) is None
    code, said = bench.land(capsys)
    assert code == 3, said


def note_gate(code: int = 0, unit: str = UNIT, tail: str = "", tree: str = "a" * 40) -> dict:
    return events.make_event(
        source="kgme", actor="kgme.review", kind="note", job=f"review:{unit}", key=f"gate:{unit}:1",
        summary=review.gate_summary(unit, code, code, tree) + tail,
    )  # fmt: skip


def passed(model: str, named: str | None) -> list[dict]:
    token = "" if named is None else f" gate={named}"
    key = f"review:{UNIT}:{'b' * 16}"
    asked = events.make_event(
        source="kgme", actor="kgme.review", kind="intent", job=f"review:{UNIT}", key=key,
        summary=f"{review.intent_line(UNIT, 1, 'b' * 16, model)}{token} ruled=-",
    )  # fmt: skip
    said = events.make_event(
        source="kgme", actor="kgme.review", kind="outcome", job=f"review:{UNIT}", key=key,
        summary=review.summary_line(UNIT, 1, "PASS", "b" * 16, [], "AUDIT-0001"),
        status="ok", ref=asked["id"],
    )  # fmt: skip
    return [asked, said]


def counted(history: list[dict]) -> list[bool]:
    return [not p.reason for p in land.passes(history, {UNIT: (toy.BUILDER,)})]


def test_a_pass_counts_only_on_the_latest_gate_and_only_when_it_names_it() -> None:
    green = note_gate()
    first = passed(ONE, green["id"])
    assert counted([green, *first, *passed(TWO, green["id"])]) == [True, True]
    red = note_gate(1)
    assert counted([green, *first, red, *passed(TWO, green["id"])]) == [True, False]
    again = note_gate()
    after = [green, *first, red, again]
    assert counted([*after, *passed(TWO, green["id"])]) == [True, False]
    assert counted([*after, *passed(TWO, again["id"])]) == [True, True]


NOT_ONE = {
    "red": {"code": 1},
    "documents": {"tail": " scope=documents seconds=1"},
    "narrow": {"tail": " check=lint"},
    "no tree": {"tree": ""},
    "another unit": {"unit": f"{toy.HANDOFF}:other"},
}


@pytest.mark.parametrize("case", NOT_ONE)
def test_a_pass_on_a_gate_that_is_no_full_green_one_of_its_unit_is_none(case: str) -> None:
    made = note_gate(**NOT_ONE[case])
    assert counted([made, *passed(ONE, made["id"])]) == [False]


def test_a_gate_that_comes_after_or_is_not_named_whole_is_none() -> None:
    made = note_gate()
    assert counted([made, *passed(ONE, "")]) == [False]
    assert counted([made, *passed(ONE, made["id"][:20])]) == [False]
    asked, said = passed(ONE, "later")
    late = note_gate()
    asked["summary"] = asked["summary"].replace("later", late["id"])
    said["id"] = events.new_ulid()
    assert counted([asked, late, said]) == [False]


def test_old_records_are_judged_as_before() -> None:
    red = note_gate(1)
    assert counted([red, *passed(ONE, None)]) == [False]
    green = note_gate()
    first, other = passed(ONE, None), passed(TWO, None)
    assert counted([green, *first, *other]) == [True, False]
    between = note_gate()
    assert counted([green, *first, between, *passed(TWO, None)]) == [True, True]
    narrow = note_gate(tail=" scope=documents seconds=1")
    assert counted([narrow, *passed(ONE, None)]) == [True]


def old(model: str, word: str, ids: str, audit: int, second: bool = False) -> list[dict]:
    asked, said = passed(model, None)
    asked["summary"] += review.SECOND_TOKEN if second else ""
    said["summary"] = (
        f"review:{UNIT} cycle {audit} {word} sha={'b' * 16} blocking={ids} transient=0 cosmetic=0 "
        f"advisory=0 audit=AUDIT-{audit:04d}"
    )
    return [asked, said]


def test_old_cycles_are_counted_as_before() -> None:
    history = [*old(ONE, "BLOCK", "F1", 1), *old(TWO, "PASS", "-", 2, second=True)]
    state = review.loop_state(history)
    assert (state.cycles, state.open_ids, state.halt) == (2, (), False)
    assert state.last_audit == "AUDIT-0002"
    assert review.loop_state([*history, *old(ONE, "PASS", "-", 3)]).halt


@pytest.mark.parametrize("blocker", [ONE, TWO])
@pytest.mark.parametrize("last", [ONE, TWO])
def test_a_block_from_either_stands_in_both_orders_of_ending(
    bench: Bench, capsys, blocker: str, last: str
) -> None:
    bench.stage()
    bench.replies[blocker] = BLOCK
    bench.last_to_end = last
    assert bench.pair() == 1
    out = capsys.readouterr().out
    assert "PASS: " in out and "BLOCK: " in out and out.count(HEAD) == 2
    assert bench.reviewer_of(bench.of("outcome", "ok")[-1]) == last
    state = bench.state()
    assert (state.cycles, state.open_ids, state.halt) == (1, ("F1",), False)
    sha = review_io.sha256_text(review_io.read_staged_patch(bench.fx.tree))
    assert "blocks on F1" in review.second_refusal(bench.history(), sha, "third-model")
    code, said = bench.land(capsys)
    assert code == 2 and blocker in said and "is BLOCK" in said, said


@pytest.mark.parametrize("last", [ONE, TWO])
def test_two_blocks_on_f1_are_two_findings(bench: Bench, last: str) -> None:
    bench.stage()
    words = {ONE: "of one", TWO: "of two"}
    bench.replies = {model: BLOCK.replace("wrong", said) for model, said in words.items()}
    bench.last_to_end = last
    assert bench.pair() == 1
    first = TWO if last == ONE else ONE
    audits = bench.audits()
    assert ids_in(audits[first]) == ["F1"] and ids_in(audits[last]) == ["F2"]
    assert "open_blocking: [F2]" in audits[last] and "F1 is F2" in audits[last]
    assert bench.state().open_ids == ("F1", "F2")
    for finding, model in (("F1", first), ("F2", last)):
        found, why = review_run.read_evidence(bench.places, UNIT, bench.history(), finding)
        assert found is not None, why
        assert found[2].startswith(f"| {finding} |") and words[model] in found[2]
    for finding in ("F1", "F2"):
        assert review_io.write_ruling(UNIT, finding, "advisory", "r", "a", bench.places)
    assert bench.state().rulings == {"F1": "advisory", "F2": "advisory"}
    bench.stage("LIMIT = 2\n")
    bench.replies = {ONE: PASS, TWO: PASS}
    assert bench.pair(*bench.answer()) == 0
    for _, prompt in bench.asked[-2:]:
        assert "cycle 2" in prompt and "of one" in prompt and "of two" in prompt
        assert prompt.count(HEAD) == 1


@pytest.mark.parametrize("last", [ONE, TWO])
def test_a_finding_one_calls_resolved_and_the_other_open_stays_open(
    bench: Bench, last: str
) -> None:
    bench.stage()
    bench.replies[ONE] = BLOCK
    assert bench.pair() == 1
    bench.stage("LIMIT = 2\n")
    bench.replies = {ONE: RESOLVED, TWO: BLOCK.replace("wrong", "still wrong")}
    bench.last_to_end = last
    assert bench.pair(*bench.answer()) == 1
    state = bench.state()
    assert (state.cycles, state.open_ids, state.to_arbiters) == (2, ("F1",), ("F1",))
    table = review_io.read_audit_table(bench.places.audit_dir, state.last_audit or "")
    assert "still wrong" in table and "resolved" not in table
    found, _ = review_run.read_evidence(bench.places, UNIT, bench.history(), "F1")
    assert found is not None and "still wrong" in found[2]


def test_a_new_finding_never_takes_the_id_of_a_ruled_one(bench: Bench) -> None:
    bench.stage()
    bench.replies[ONE] = BLOCK
    assert bench.pair() == 1
    assert review_io.write_ruling(UNIT, "F1", "advisory", "r", "a", bench.places)
    bench.stage("LIMIT = 2\n")
    bench.replies[ONE] = PASS
    assert bench.pair(*bench.answer()) == 0
    bench.stage("LIMIT = 3\n")
    bench.replies[TWO] = BLOCK
    assert bench.pair(*bench.answer()) == 1
    assert bench.state().open_ids == ("F2",)


@pytest.mark.parametrize("dead", [ONE, TWO])
def test_one_reviewer_dies_and_second_finishes_with_no_check(
    bench: Bench, capsys, dead: str
) -> None:
    bench.stage()
    bench.codes[dead] = 1
    assert bench.pair() == 1
    assert f"--second --reviewer {dead}" in capsys.readouterr().out
    assert len(bench.of("outcome", "ok")) == 1 and bench.state().cycles == 1
    assert len(bench.of("outcome", "error")) == 4
    assert ledger.open_intents(f"review:{UNIT}", bench.places.dirs) == []
    bench.codes = {}
    assert bench.run("--second", model=dead) == 0
    assert len(bench.gates) == 1
    code, said = bench.land(capsys)
    assert code == 0, said


def test_a_crash_of_one_leaves_the_result_of_the_other(bench: Bench, monkeypatch) -> None:
    bench.stage()

    def crash(prompt: str, model: str, *rest: Path):
        if model == ONE:
            raise OSError("no disk")
        return bench.reviewer(prompt, model, *rest)

    monkeypatch.setattr(review_io, "run_reviewer", crash)
    with pytest.raises(OSError, match="no disk"):
        bench.pair()
    (kept,) = bench.of("outcome", "ok")
    assert " PASS " in kept["summary"]


def test_a_pair_is_one_cycle_and_the_same_diff_again_halts_once(bench: Bench, capsys) -> None:
    bench.stage()
    bench.replies = {ONE: BLOCK, TWO: BLOCK}
    assert bench.pair() == 1
    state = bench.state()
    assert (state.cycles, state.since_override, state.halt) == (1, 1, False)
    assert set(state.runs.values()) == {1} and state.to_arbiters == ()
    assert bench.pair(*bench.answer()) == 3
    assert capsys.readouterr().out.count("ESCALATION") == 1
    halts = [e for e in bench.of("note") if (e["key"] or "").startswith("halt:")]
    assert len(halts) == 1 and bench.state().active_halt


def test_a_red_check_starts_no_reviewer(bench: Bench) -> None:
    bench.stage()
    bench.gate_code = 1
    assert bench.pair() == 2
    assert bench.asked == [] and bench.of("intent") == []


def test_a_check_with_no_known_tree_starts_no_pair(bench: Bench, capsys, monkeypatch) -> None:
    bench.stage()
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: (0, "1 passed\n", ""))
    assert bench.pair() == 2
    assert "no full green check" in capsys.readouterr().err
    assert bench.asked == [] and bench.of("intent") == []


def test_a_check_of_another_tree_by_another_session_starts_no_pair(
    bench: Bench, capsys, monkeypatch
) -> None:
    bench.stage()
    real = review_run.write_gate

    def crossed(*given) -> int:
        code = real(*given)
        toy.note(bench.fx, "note", f"gate:{UNIT}:9", review.gate_summary(UNIT, 0, 0, "c" * 40))
        return code

    monkeypatch.setattr(review_run, "write_gate", crossed)
    assert bench.pair() == 2
    assert "no full green check" in capsys.readouterr().err
    assert bench.asked == [] and bench.of("intent") == []


def test_a_check_that_turns_red_before_the_send_stops_the_cycle(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run() == 0
    (noted,) = [e for e in bench.of("note") if gate.is_gate(e)]
    toy.note(bench.fx, "note", f"gate:{UNIT}:2", review.gate_summary(UNIT, 1, 1, "a" * 40))
    patch = review_io.read_staged_patch(bench.fx.tree)
    given = (UNIT, TWO, "", patch, bench.places, False)
    assert review_run.run_cycle(*given, second=True, gate_id=noted["id"]) == 2
    assert "no longer the last" in capsys.readouterr().out and len(bench.asked) == 1


REFUSED = {
    "the builder": (["--also", toy.BUILDER], "is the builder"),
    "the builder by another name": (["--also", "anthropic/claude-opus-5.5"], "is the builder"),
    "an open-weight model": (["--also", "glm-5"], "open-weight"),
    "the other one": (["--also", "Claude-Fable-5.2"], "one model"),
    "no name": (["--also", ""], "one model"),
    "a second": (["--also", TWO, "--second"], "--second"),
    "no check": (["--also", TWO, "--skip-check"], "--skip-check"),
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_pair_is_refused_before_its_check(bench: Bench, capsys, case: str) -> None:
    more, why = REFUSED[case]
    bench.stage()
    assert bench.run(*more) == 2
    assert why in capsys.readouterr().err
    assert bench.gates == [] and bench.asked == [] and bench.history() == []


def test_the_first_of_a_pair_is_held_to_the_same_rules(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run("--also", TWO, model=toy.BUILDER) == 2
    assert "is the builder" in capsys.readouterr().err and bench.gates == []


def test_a_diff_that_has_a_pass_takes_second_and_not_a_pair(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.run() == 0
    assert bench.pair(*bench.answer()) == 2
    assert "--second" in capsys.readouterr().err and len(bench.gates) == 1


def test_a_dry_pair_prints_both_and_writes_nothing(bench: Bench, capsys) -> None:
    bench.stage()
    assert bench.pair("--dry-run") == 0
    out = capsys.readouterr().out
    assert out.count("nothing written") == 2 and ONE in out and TWO in out
    assert bench.gates == [] and bench.asked == [] and bench.history() == []


def test_the_new_code_is_protected() -> None:
    assert land.protected(["kgme/review_pair.py"]) == ["kgme/review_pair.py"]
