from pathlib import Path

import pytest

from kgme import cli, ledger, review_io, review_run, review_text, review_trial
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
