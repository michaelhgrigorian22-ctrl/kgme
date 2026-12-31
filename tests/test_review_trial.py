from pathlib import Path

import pytest

from kgme import cli, ledger, nous_review, review_io, review_run, review_text, review_trial
from kgme.review_parse import Finding
from tests import test_land as toy
from tests import test_land_two as two
from tests import test_nous_route as route

fx, hermes = toy.fx, route.hermes
UNIT, NOUS, MODEL = toy.UNIT, route.NOUS, route.MODEL
FOUND = [
    Finding("F1", "blocking", False, "kgme/tool.py:1", "the recorded fault", "mend it"),
    Finding("F2", "advisory", False, "kgme/tool.py:2", "a small thing", "or not"),
    Finding("F3", "blocking", True, "kgme/tool.py:3", "an old fault", "done"),
]


def kept(fx: toy.Fixture, number: int, text: str = "VALUE = 1\n", rel: str = "kgme/tool.py") -> str:
    patch = route.stage(fx, rel, text)
    where = f"logs/scratch/evidence/{UNIT}/{number}/review.patch"
    toy.write(fx.main, where, patch)
    sha = review_io.sha256_text(patch)
    body = review_text.audit_text(number, UNIT, 1, sha, "gpt-6-astra", FOUND, "BLOCK", "raw")
    toy.write(fx.main, f"docs/audit/AUDIT-{number:04d}-review-toy-cycle-1.md", body)
    return f'[[case]]\nhandoff = "{UNIT}"\npatch = "{where}"\naudit = "AUDIT-{number:04d}"\n'


def trial(fx: toy.Fixture, monkeypatch, cases: str, reviewer: str = NOUS) -> int:
    places = two.places_for(fx)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(cli, "read_reviewer_refusal", lambda *a: None)
    toy.write(fx.main, "logs/scratch/cases.toml", cases)
    named = str(fx.main / "logs/scratch/cases.toml")
    return cli.main(["review", "trial", "--reviewer", reviewer, "--cases", named])


def files(folder: Path) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


@pytest.mark.blocking
def test_a_trial_prints_both_lists_and_leaves_the_loop_as_it_was(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch, [MODEL])
    cases = kept(fx, 11) + kept(fx, 12, "VALUE = 2\n")
    toy.build(fx, "kgme/more.py", "MORE = 1\n")
    before = route.history(fx)
    audits = files(fx.main / "docs" / "audit")
    scratch = files(fx.main / "logs" / "scratch" / "evidence")
    hermes.says(route.BLOCK)
    capsys.readouterr()
    assert trial(fx, monkeypatch, cases) == 0
    out = capsys.readouterr().out
    assert len(hermes.sent()) == 2
    assert route.history(fx) == before
    assert files(fx.main / "docs" / "audit") == audits
    assert files(fx.main / "logs" / "scratch" / "evidence") == scratch
    assert not list((fx.main / "logs" / "scratch").glob("review-*"))
    jobs = {e["job"] for e in ledger.read(toy.dirs(fx), stream="ledger")}
    assert jobs == {f"review:{UNIT}", "diff-lane"}
    assert out.count("the recorded fault") == 2 and "a small thing" not in out
    assert "an old fault" not in out
    assert out.count("F1 [blocking] a.py:1: wrong") == 2
    assert out.count("1 call, 7 tokens") == 2 and "2 calls, 14 tokens" in out
    assert "the conductor judges" in out
    assert "the recorded fault" not in "".join(s["text"] for s in hermes.sent())


@pytest.mark.blocking
def test_a_trial_never_retries_and_says_what_failed(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch)
    hermes.says("PASS\n")
    assert trial(fx, monkeypatch, kept(fx, 1)) == 1
    out = capsys.readouterr().out
    assert len(hermes.sent()) == 1
    assert "no answer: UnreadableReply" in out


@pytest.mark.blocking
def test_a_trial_stops_at_its_cap(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    assert review_trial.MAX_CALLS == 30
    route.configure(fx, monkeypatch)
    calls: list[str] = []

    def answer(case, reviewer, places):
        calls.append(case.unit)
        return review_trial.Answer([], "", 1, 0.1)

    monkeypatch.setattr(review_trial, "run_case", answer)
    assert trial(fx, monkeypatch, kept(fx, 1) * 32) == 1
    assert len(calls) == 30
    assert "stopped at 30 calls; 2 cases not sent" in capsys.readouterr().out


@pytest.mark.blocking
@pytest.mark.parametrize("reviewer", [NOUS, toy.REVIEWER])
@pytest.mark.parametrize(
    ("rel", "text"),
    [("memory/notes/a.md", "x\n"), ("logs/a.jsonl", "x\n"),
     ("kgme/tool.py", "P = 'memory/notes/kept.md'\n")],
)  # fmt: skip
def test_one_refused_patch_stops_the_trial_before_any_send(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys, reviewer: str, rel: str, text: str
) -> None:
    route.configure(fx, monkeypatch)
    route.keep(fx, "memory/notes/kept.md")
    monkeypatch.setattr(review_io, "run_reviewer", lambda *a, **k: pytest.fail("it ran"))
    assert trial(fx, monkeypatch, kept(fx, 1) + kept(fx, 2, text, rel), reviewer) == 2
    assert hermes.sent() == [] and "case 2" in capsys.readouterr().err


@pytest.mark.blocking
def test_a_reviewer_of_the_tree_gets_the_same_text_in_an_empty_folder(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch)
    cases = kept(fx, 1)
    assert trial(fx, monkeypatch, cases) == 0
    seen = {}

    def reviewer(prompt: str, model: str, root: Path, out: Path, stream: Path):
        seen.update(prompt=prompt, model=model, root=root, files=[p.name for p in root.iterdir()])
        return 0, route.BLOCK, ""

    monkeypatch.setattr(review_io, "run_reviewer", reviewer)
    assert trial(fx, monkeypatch, cases, toy.REVIEWER) == 0
    assert seen["prompt"] == hermes.sent()[0]["text"] and seen["model"] == toy.REVIEWER
    assert not seen["root"].is_relative_to(fx.main) and seen["files"] == [".git"]
    assert not seen["root"].exists()
    assert "1 call, tokens not reported" in capsys.readouterr().out


NEW = "Judge anew, $HANDOFF.\n$PRIOR_FINDINGS\n$DISPOSITIONS\n"
LIVE_WORDS = "The live words.\n$PRIOR_FINDINGS\n$DISPOSITIONS\n"


def listen(monkeypatch, then=lambda: None) -> list[str]:
    heard: list[str] = []

    def reviewer(prompt: str, model: str, root: Path, out: Path, stream: Path):
        heard.append(prompt)
        then()
        return 0, route.BLOCK, ""

    monkeypatch.setattr(review_io, "run_reviewer", reviewer)
    return heard


def live(fx: toy.Fixture, monkeypatch) -> review_io.Places:
    places = two.places_for(fx)
    places.prompt_path.write_text(LIVE_WORDS)
    monkeypatch.setattr(two, "places_for", lambda fx: places)
    return places


def line_of(path: Path, text: str) -> str:
    return f"prompt: {path}, sha256 {review_io.sha256_text(text)[:16]}"


@pytest.mark.blocking
@pytest.mark.parametrize("absolute", [False, True])
@pytest.mark.parametrize("reviewer", [NOUS, toy.REVIEWER])
def test_a_named_prompt_is_the_one_sent(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys, reviewer: str, absolute: bool
) -> None:
    route.configure(fx, monkeypatch)
    live(fx, monkeypatch)
    hermes.says(route.BLOCK)
    heard = listen(monkeypatch)
    path = fx.main / "logs/scratch/prompts/new.md"
    toy.write(fx.main, "logs/scratch/prompts/new.md", NEW)
    named = str(path) if absolute else "prompts/new.md"
    assert trial(fx, monkeypatch, f'prompt = "{named}"\n' + kept(fx, 1), reviewer) == 0
    (text,) = heard or [s["text"] for s in hermes.sent()]
    assert "Judge anew, HANDOFF-0900." in text and "The live words." not in text
    out = capsys.readouterr().out.splitlines()
    assert out[0] == line_of(path, NEW) and out.count(out[0]) == 2
    totals = next(n for n, line in enumerate(out) if line.startswith(f"{reviewer}: 1 call"))
    assert out[totals + 1] == (
        f"1 finding raised, 1 called blocking, {len(route.BLOCK)} characters in the replies"
    )
    assert out[totals + 2] == out[0]


@pytest.mark.blocking
@pytest.mark.parametrize("reviewer", [NOUS, toy.REVIEWER])
def test_without_a_prompt_the_live_one_is_sent_byte_for_byte(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys, reviewer: str
) -> None:
    route.configure(fx, monkeypatch)
    places, cases = live(fx, monkeypatch), kept(fx, 1)
    patch = (fx.main / f"logs/scratch/evidence/{UNIT}/1/review.patch").read_text()
    rules = nous_review.read_rules(UNIT, patch, places, nous_review.Asked())
    expected = nous_review.check_text(UNIT.partition(":")[0], rules, patch, places)
    heard = listen(monkeypatch)
    assert trial(fx, monkeypatch, cases, reviewer) == 0
    assert (heard or [s["text"] for s in hermes.sent()]) == [expected]
    assert capsys.readouterr().out.splitlines()[0] == line_of(places.prompt_path, LIVE_WORDS)


@pytest.mark.blocking
def test_a_prompt_changed_during_the_trial_changes_nothing_sent(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch)
    toy.write(fx.main, "logs/scratch/new.md", NEW)
    path = fx.main / "logs/scratch/new.md"
    heard = listen(monkeypatch, lambda: path.write_text("other words"))
    cases = 'prompt = "new.md"\n' + kept(fx, 1) * 2
    assert trial(fx, monkeypatch, cases, toy.REVIEWER) == 0
    assert len(heard) == 2 and heard[0] == heard[1]
    assert capsys.readouterr().out.splitlines()[0] == line_of(path, NEW)


@pytest.mark.blocking
def test_an_unreadable_reply_still_counts_its_characters(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch)
    hermes.says("no review")
    assert trial(fx, monkeypatch, kept(fx, 1)) == 1
    counted = "0 findings raised, 0 called blocking, 9 characters in the replies"
    assert counted in capsys.readouterr().out.splitlines()


REFUSED = {
    "missing": ('prompt = "gone.md"\n', "is missing"),
    "a link": ('prompt = "link.md"\n', "is a link"),
    "a folder": ('prompt = "prompts"\n', "is no regular file"),
    "empty": ('prompt = "empty.md"\n', "is empty"),
    "not UTF-8": ('prompt = "latin.md"\n', "is not UTF-8"),
    "no findings": ('prompt = "no-findings.md"\n', "does not hold $PRIOR_FINDINGS"),
    "no dispositions": ('prompt = "no-dispositions.md"\n', "does not hold $DISPOSITIONS"),
    "a longer name": ('prompt = "longer.md"\n', "does not hold $PRIOR_FINDINGS"),
    "no text": ("prompt = 1\n", "prompt must be a path"),
    "no name": ('prompt = ""\n', "prompt must be a path"),
    "an unknown key": ('promt = "new.md"\n', "unknown key promt"),
}


@pytest.mark.blocking
@pytest.mark.parametrize("reviewer", [NOUS, toy.REVIEWER])
@pytest.mark.parametrize("fault", REFUSED)
def test_a_bad_prompt_is_refused_before_any_send(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys, fault: str, reviewer: str
) -> None:
    route.configure(fx, monkeypatch)
    monkeypatch.setattr(review_io, "run_reviewer", lambda *a, **k: pytest.fail("it ran"))
    texts = {
        "new": NEW, "empty": " \n", "prompts/new": NEW,
        "no-findings": "$DISPOSITIONS", "no-dispositions": "$PRIOR_FINDINGS",
        "longer": "$PRIOR_FINDINGS_OLD $DISPOSITIONS",
    }  # fmt: skip
    for name, text in texts.items():
        toy.write(fx.main, f"logs/scratch/{name}.md", text)
    (fx.main / "logs/scratch/link.md").symlink_to(fx.main / "logs/scratch/new.md")
    (fx.main / "logs/scratch/latin.md").write_bytes(NEW.encode() + b"\xe9")
    line, reason = REFUSED[fault]
    assert trial(fx, monkeypatch, line + kept(fx, 1), reviewer) == 2
    said = capsys.readouterr()
    assert hermes.sent() == [] and said.out == ""
    assert said.err.startswith("kgme review trial: ") and reason in said.err


BAD = {
    "no case": "",
    "no TOML": "[[case\n",
    "another key": "CASE\nnotes = 'x'\n",
    "no audit": "CASE-audit",
    "a list": "case = 'x'\n",
    "another handoff": ("HANDOFF-0900:build", "HANDOFF-0901:build"),
    "another audit": ("AUDIT-0001", "AUDIT-0002"),
    "no audit id": ("AUDIT-0001", "../x"),
    "outside": ("logs/scratch/evidence", "../outside"),
    "no file": ("review.patch", "gone.patch"),
    "another patch": ("logs/scratch/evidence/HANDOFF-0900:build/1/review.patch", "README.md"),
}


@pytest.mark.blocking
@pytest.mark.parametrize("fault", BAD)
def test_a_case_the_record_does_not_hold_is_refused(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys, fault: str
) -> None:
    route.configure(fx, monkeypatch)
    good, change = kept(fx, 1), BAD[fault]
    if isinstance(change, tuple):
        cases = good.replace(*change)
    elif change == "CASE-audit":
        cases = good.replace('audit = "AUDIT-0001"\n', "")
    else:
        cases = change.replace("CASE\n", good)
    assert cases != good
    assert trial(fx, monkeypatch, cases) == 2
    assert hermes.sent() == [] and capsys.readouterr().err.startswith("kgme review trial: ")


@pytest.mark.blocking
def test_the_command_also_answers_under_its_file_name(
    fx: toy.Fixture, hermes: route.Hermes, monkeypatch, capsys
) -> None:
    route.configure(fx, monkeypatch)
    assert trial(fx, monkeypatch, kept(fx, 1)) == 0
    first = capsys.readouterr().out.splitlines()[0]
    named = str(fx.main / "logs/scratch/cases.toml")
    assert cli.main(["review-trial", "--reviewer", NOUS, "--cases", named]) == 0
    assert capsys.readouterr().out.splitlines()[0] == first
