import dataclasses
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest

from kgme import config, crew_io, events, ledger, loop, review, review_io, workspace
from tests import test_crew_run as crews
from tests import test_land_two as two
from tests import test_review_pair as pairs

pytestmark = pytest.mark.blocking

fx, bench = pairs.fx, pairs.bench
ONE, TWO, BLOCK = pairs.ONE, pairs.TWO, pairs.BLOCK
UNIT = "HANDOFF-0901:build"
OLD, NEW = "a" * 16, "b" * 16
GENERAL = "without a final PASS on a green gate"
DEAD = "dead"
NOTED = "## Findings\n| id | class | file:line | finding | fix |\n|---|---|---|---|---|\n"
NOTED += "| F1 | advisory | b.py:2 | small | fix |\n\n## Verdict\nPASS\n\n## Notes\nnone\n"


def event(kind: str, key: str, summary: str, unit: str = UNIT, **more) -> dict:
    return events.make_event(
        source="kgme", actor="kgme.review", kind=kind, job=f"review:{unit}", key=key,
        summary=summary, **more,
    )  # fmt: skip


def gated(code: int = 0, unit: str = UNIT) -> dict:
    said = review.gate_summary(unit, code, code, "c" * 40)
    return event("note", f"gate:{unit}:1", said, unit)


def asked(model: str, sha: str = NEW, tokens: str = "", unit: str = UNIT) -> dict:
    line = f"{review.intent_line(unit, 1, sha, model)}{tokens} ruled=-"
    return event("intent", f"review:{unit}:{sha}", line, unit)


def ended(intent: dict, word: str, sha: str = NEW, unit: str = UNIT) -> dict:
    if word == DEAD:
        said = f"review:{unit} cycle 1 tooling exhausted"
        more = {"status": "error", "class_": "blocking"}
    else:
        said = review.summary_line(unit, 1, word, sha, [], "AUDIT-0001")
        more = {"status": "ok"}
    return event("outcome", f"review:{unit}:{sha}", said, unit, ref=intent["id"], **more)


def single(model: str, word: str, sha: str = NEW, tokens: str = "") -> list[dict]:
    intent = asked(model, sha, tokens)
    return [intent, ended(intent, word, sha)]


def pair(first: str, last: str, sha: str = NEW, unit: str = UNIT) -> list[dict]:
    gate = gated(unit=unit)
    tokens = review.gate_token(gate["id"]) + review.PAIR_TOKEN
    one, other = asked(ONE, sha, tokens, unit), asked(TWO, sha, tokens, unit)
    return [gate, one, other, ended(one, first, sha, unit), ended(other, last, sha, unit)]


def statuses(after: list[dict], before: tuple = ()) -> list[str]:
    more = (list(before),) if before else ()
    return [loop.close_status(after, commit, True, *more) for commit in (None, "abc1234")]


class Gone:
    pid = 0

    def poll(self) -> int:
        return 0


def still(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loop, "start_caffeinate", lambda: None)
    monkeypatch.setattr(loop, "read_versions", lambda: {"claude": "none", "codex": "none"})
    monkeypatch.setattr(loop, "read_group", lambda: [])


def renewed(built: list[dict]) -> list[dict]:
    fresh = {one["id"]: events.new_ulid() for one in built}
    made = []
    for one in built:
        summary = one["summary"]
        for old, new in fresh.items():
            summary = summary.replace(old, new)
        ref = fresh.get(one["ref"] or "", one["ref"])
        made.append({**one, "id": fresh[one["id"]], "ref": ref, "summary": summary})
    return made


def closing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, built: list[dict], before: tuple = ()
) -> str:
    still(monkeypatch)
    folder = tmp_path / "handoff"
    folder.mkdir()
    handoff = UNIT.partition(":")[0]
    (folder / "toy.md").write_text(crews.HANDOFF_TEXT.replace(crews.HANDOFF, handoff))
    places = review_io.Places(
        dirs=ledger.Dirs(tmp_path / "ledger", tmp_path / "trace", ()), audit_dir=tmp_path,
        scratch=tmp_path / "scratch", payloads=tmp_path / "logs" / "scratch" / "payloads",
        handoff_dir=folder, prompt_path=tmp_path / "none", root=tmp_path,
    )  # fmt: skip
    monkeypatch.setattr(review_io, "read_handoff_path", lambda *a: folder / "toy.md")
    for one in before:
        ledger.append(one, places.dirs)

    def start(*_given) -> Gone:
        for one in renewed(built):
            ledger.append(one, places.dirs)
        return Gone()

    monkeypatch.setattr(loop, "start_builder", start)
    loop.run_loop([UNIT], tmp_path, places, [], None, argv_for=lambda *a: [], poll=0)
    return review_io.read_handoff_events(UNIT, places.dirs)[-1]["summary"]


@pytest.mark.parametrize("words", [("PASS", "BLOCK"), ("BLOCK", "PASS")])
def test_a_pair_that_disagrees_is_ended_and_the_reason_names_the_blocker(
    tmp_path: Path, monkeypatch, words: tuple[str, str]
) -> None:
    assert statuses(pair(*words)) == ["ended", "ended"]
    said = closing(tmp_path, monkeypatch, pair(*words))
    blocker = ONE if words[0] == "BLOCK" else TWO
    assert " ended: " in said and f"the last verdict of {blocker}" in said and GENERAL not in said


def test_a_pair_that_agrees_is_ready_and_closed_with_a_commit() -> None:
    assert statuses(pair("PASS", "PASS")) == ["ready", "closed"]


@pytest.mark.parametrize("words", [("PASS", DEAD), (DEAD, "PASS")])
def test_a_pair_that_lost_a_reviewer_is_ended_until_a_second_pass(
    tmp_path: Path, monkeypatch, words: tuple[str, str]
) -> None:
    half = pair(*words)
    lost, kept = (ONE, TWO) if words[0] == DEAD else (TWO, ONE)
    assert statuses(half) == ["ended", "ended"]
    whole = [*half, *single(lost, "PASS", tokens=review.SECOND_TOKEN)]
    assert statuses(whole) == ["ready", "closed"]
    assert statuses([*half, *single(kept, "PASS")]) == ["ended", "ended"]
    said = closing(tmp_path, monkeypatch, half)
    assert " ended: " in said and f"no verdict of {lost}" in said and GENERAL not in said


def test_a_block_then_a_fix_then_a_pass_on_the_new_diff_is_ready() -> None:
    fixed = [gated(), *single(TWO, "PASS")]
    assert statuses([gated(), *single(ONE, "BLOCK", OLD), *fixed]) == ["ready", "closed"]
    assert statuses([*pair("PASS", "BLOCK", OLD), *fixed]) == ["ready", "closed"]
    assert statuses([*pair("PASS", DEAD, OLD), *fixed]) == ["ready", "closed"]


SINGLE = {
    "a pass": ([(ONE, "PASS")], ["ready", "closed"]),
    "a block": ([(ONE, "BLOCK")], ["ended", "ended"]),
    "no verdict": ([(ONE, DEAD)], ["ended", "ended"]),
    "a pass, then a red gate": ([(ONE, "PASS"), None], ["ended", "ended"]),
    "a pass, then no verdict": ([(ONE, "PASS"), (TWO, DEAD)], ["ended", "ended"]),
    "a block it takes back": ([(ONE, "BLOCK"), (ONE, "PASS")], ["ready", "closed"]),
}


@pytest.mark.parametrize("case", SINGLE)
def test_a_single_review_ends_as_before(tmp_path: Path, monkeypatch, case: str) -> None:
    steps, expected = SINGLE[case]
    history = [gated()]
    for step in steps:
        history += [gated(1)] if step is None else single(*step)
    assert statuses(history) == expected
    if expected[0] == "ended":
        assert GENERAL in closing(tmp_path, monkeypatch, history)


def test_a_block_or_a_lost_reviewer_of_an_earlier_run_still_counts(
    tmp_path: Path, monkeypatch
) -> None:
    now = [gated(), *single(TWO, "PASS")]
    blocked = [gated(), *single(ONE, "BLOCK")]
    ruled = event("note", "ruling:F1=advisory", "ruled F1=advisory")
    said = closing(tmp_path, monkeypatch, now, (*blocked, ruled))
    assert " ended: " in said and f"the last verdict of {ONE}" in said
    assert statuses(now, tuple(pair(DEAD, DEAD))) == ["ended", "ended"]
    assert statuses(now, tuple(pair("PASS", DEAD))) == ["ready", "closed"]


@pytest.mark.parametrize("later", ["a red gate", "a block on a new diff"])
def test_the_reason_is_of_the_last_diff_and_not_of_one_already_left(
    tmp_path: Path, monkeypatch, later: str
) -> None:
    tail = [gated(1)] if later == "a red gate" else [gated(), *single(ONE, "BLOCK")]
    said = closing(tmp_path, monkeypatch, [*pair("BLOCK", "PASS", OLD), *tail])
    assert " ended: " in said and GENERAL in said


def test_a_crew_task_whose_pair_disagreed_is_quarantined(tmp_path: Path, monkeypatch) -> None:
    still(monkeypatch)
    handoff = crews.unit_id("PD")
    main, settings, places = crews.fixture_main(tmp_path, handoff)
    dirs = ledger.Dirs(tmp_path / "ledger", tmp_path / "trace", ())
    places = dataclasses.replace(places, dirs=dirs)
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    two.replying(monkeypatch, {"text": pairs.PASS})
    plan = crews.PLAN_GOOD.replace(crews.HANDOFF, handoff).partition("\n## Task: c")[0]
    words = {"a": ("BLOCK", "PASS"), "b": ("PASS", "PASS")}

    def start(argv, where: Path, out: Path, env, request: str = "") -> Gone:
        name = where.name[-1]
        (where / f"kgme/toy_{name}.py").write_text(f'NAME = "{name}"\n')
        for one in pair(*words[name], unit=f"{handoff}:{name}"):
            ledger.append(one, dirs)
        for args in (["add", "--", "kgme"], ["commit", "-q", "-m", f"crew: {name} ({handoff})"]):
            subprocess.run([*crews.GIT, *args], cwd=where, check=True, timeout=30)
        return Gone()

    monkeypatch.setattr(loop, "start_builder", start)
    crew_io.run_crew(
        handoff, main, settings, places, [], None, planner=lambda *a: plan,
        merge_gate=crews.stub_gate(), stall=timedelta(seconds=5),
    )  # fmt: skip
    noted = [e for e in ledger.read(dirs, stream="ledger") if e["job"] == f"crew:{handoff}"]
    keys = [e["key"] for e in noted]
    assert "task:b:integrated" in keys and "task:a:integrated" not in keys
    assert "quarantine:a" in keys and "quarantine:b" not in keys
    pen = tmp_path / "work" / workspace.QUARANTINE / workspace.workspace_name(handoff, "a")
    assert pen.is_dir()


def test_a_reviewer_name_that_writes_a_gate_is_refused_and_nothing_is_written(
    bench: pairs.Bench, capsys
) -> None:
    bench.stage()
    named = f"{ONE} gate=x"
    bench.replies[named] = pairs.PASS
    assert bench.run("--skip-check", model=named) == 2
    assert review.NOT_RECORDED in capsys.readouterr().out
    assert bench.asked == [] and bench.history() == [] and bench.audits() == {}
    assert not (bench.places.scratch / "evidence").exists()


def lone(bench: pairs.Bench) -> None:
    bench.stage()
    bench.codes[TWO] = 1
    bench.replies[ONE] = NOTED
    assert bench.pair() == 1
    bench.codes = {}


def test_a_new_finding_of_a_second_never_takes_the_id_of_the_first_audit(
    bench: pairs.Bench,
) -> None:
    lone(bench)
    bench.replies[TWO] = BLOCK
    assert bench.run("--second", model=TWO) == 1
    assert bench.state().open_ids == ("F2",)
    assert pairs.ids_in(bench.audits()[TWO]) == ["F2"] and "F1 is F2" in bench.audits()[TWO]


def test_a_second_that_repeats_a_finding_of_the_first_keeps_its_id(bench: pairs.Bench) -> None:
    lone(bench)
    bench.replies[TWO] = NOTED.replace("small", "Still open. small")
    assert bench.run("--second", model=TWO) == 0
    assert pairs.ids_in(bench.audits()[TWO]) == ["F1"]


def test_a_new_finding_of_a_second_is_not_covered_by_an_old_ruling(bench: pairs.Bench) -> None:
    bench.stage()
    bench.replies[ONE] = BLOCK
    assert bench.run() == 1
    assert review_io.write_ruling(pairs.UNIT, "F1", "advisory", "r", "a", bench.places)
    bench.stage("LIMIT = 2\n")
    bench.replies = {ONE: pairs.PASS, TWO: BLOCK}
    assert bench.run(*bench.answer()) == 0
    assert bench.run("--second", model=TWO) == 1
    assert bench.state().open_ids == ("F2",)
