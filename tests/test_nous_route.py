import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

from kgme import cli, config, land, land_io, ledger, nous_review, review, review_io, review_run
from tests import test_land as toy
from tests import test_land_two as two

fx = toy.fx
UNIT, REVIEWER = toy.UNIT, toy.REVIEWER
MODEL, NEXT = "acme/frontier-9", "other/frontier-8"
NOUS = f"nous:{MODEL}"
GUARD, PLAIN = two.GUARD, "kgme/tool.py"
PASS, BLOCK = two.reply(), two.reply("F1")
STUB = """#!{python}
import json, pathlib, sys
argv = sys.argv[1:]
folder = pathlib.Path({folder!r})
with open(folder / "sent.jsonl", "a") as handle:
    text = pathlib.Path(argv[argv.index("--query-file") + 1]).read_text()
    handle.write(json.dumps({{"model": argv[argv.index("-m") + 1], "text": text}}) + "\\n")
reply = (folder / "reply.md").read_text()
print(json.dumps({{"type": "system", "subtype": "init", "model": argv[argv.index("-m") + 1]}}))
print(json.dumps({{"type": "text", "text": reply}}))
print(json.dumps({{"type": "result", "exit_code": 0, "text": reply, "tokens": {{"total": 7}}}}))
sys.exit(int((folder / "code").read_text()))
"""


class Hermes:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        folder.mkdir()
        script = folder / "hermes"
        script.write_text(STUB.format(python=sys.executable, folder=str(folder)))
        script.chmod(0o755)
        self.says(PASS)

    def says(self, reply: str, code: int = 0) -> None:
        (self.folder / "reply.md").write_text(reply)
        (self.folder / "code").write_text(str(code))

    def sent(self) -> list[dict]:
        path = self.folder / "sent.jsonl"
        return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


@pytest.fixture
def hermes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Hermes:
    made = Hermes(tmp_path / "bin")
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setenv("PATH", f"{made.folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    return made


def configure(fx: toy.Fixture, monkeypatch: pytest.MonkeyPatch, listed: object = None) -> dict:
    models = {"reviewer": REVIEWER, "arbiter": "a"}
    if listed is not None:
        models["nous_reviewers"] = listed
    settings = {**fx.settings, "models": models, "providers": {"nous": "code"}}
    monkeypatch.setattr(config, "read_config", lambda *a, **k: settings)
    return settings


def stage(fx: toy.Fixture, rel: str, text: str = "VALUE = 1\n") -> str:
    toy.write(fx.tree, rel, text)
    toy.git(fx.tree, "add", "--", rel)
    return review_io.read_staged_patch(fx.tree)


def commit(fx: toy.Fixture, rel: str) -> None:
    toy.git(fx.tree, "commit", "--quiet", "--only", rel, "-m", "crew: build")


def judge(fx: toy.Fixture, reviewer: str, patch: str, second: bool = False, words: str = "") -> int:
    fx.audits += 1
    summary = review.gate_summary(UNIT, 0, 0, "a" * 32)
    toy.note(fx, "note", f"gate:{UNIT}:{fx.audits}", summary)
    return review_run.run_cycle(
        UNIT, reviewer, words, patch, two.places_for(fx), False, backoff=(0, 0), second=second
    )


def history(fx: toy.Fixture) -> list[dict]:
    return review_io.read_handoff_events(UNIT, toy.dirs(fx))


UNLISTED = {
    "missing": None, "empty": [], "another": [NEXT], "a string": MODEL, "a prefix": ["z-ai/glm"],
    "the route in the name": [NOUS], "another case": [MODEL.upper()], "no string": [1],
}  # fmt: skip


@pytest.mark.blocking
@pytest.mark.parametrize("listed", UNLISTED.values(), ids=UNLISTED.keys())
def test_the_pass_of_a_model_that_is_not_listed_lands_nothing(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, listed: object
) -> None:
    configure(fx, monkeypatch, listed)
    patch = stage(fx, PLAIN)
    assert judge(fx, NOUS, patch) == 1
    assert "NOT COUNTED" in capsys.readouterr().out
    commit(fx, PLAIN)
    found = history(fx)
    assert not any(land.is_pass(e) for e in found)
    assert land.passes(found, {UNIT: (toy.BUILDER,)}) == []
    assert review.reviewers_of(found, review_io.sha256_text(patch)) == []
    assert review.loop_state(found).cycles == 0
    assert not any(" PASS " in f" {e['summary']} " for e in found)
    (noted,) = [e for e in found if (e["key"] or "").startswith("uncounted:")]
    assert noted["kind"] == "note" and MODEL in noted["summary"]
    assert ledger.open_intents(f"review:{UNIT}", toy.dirs(fx)) == []
    (audit,) = (fx.main / "docs" / "audit").glob("AUDIT-*.md")
    assert "verdict: UNCOUNTED" in audit.read_text()
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "no PASS on record" in out, out
    assert toy.state(fx) == before


@pytest.mark.blocking
def test_an_uncounted_pass_does_not_close_the_open_block(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    configure(fx, monkeypatch)
    patch = stage(fx, PLAIN)
    hermes.says(BLOCK)
    assert judge(fx, NOUS, patch) == 1
    hermes.says(PASS)
    assert judge(fx, NOUS, patch, words="F1 fixed.") == 1
    assert review.loop_state(history(fx)).open_ids == ("F1",)
    digest = review_io.sha256_text(patch)[:16]
    assert NOUS in land.standing_blocks(history(fx))[digest]


@pytest.mark.blocking
@pytest.mark.parametrize("listed", [None, [MODEL]])
def test_the_block_of_any_nous_model_stands(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, listed: object
) -> None:
    configure(fx, monkeypatch, listed)
    toy.build(fx, PLAIN, "VALUE = 1\n")
    hermes.says(BLOCK)
    assert judge(fx, NOUS, two.patch_of(fx), second=True) == 1
    assert "BLOCK: " in capsys.readouterr().out
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and "is BLOCK" in out and NOUS in out, out


@pytest.mark.blocking
def test_a_listed_pass_lands_ordinary_code(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    configure(fx, monkeypatch, [MODEL])
    patch = stage(fx, PLAIN)
    assert judge(fx, NOUS, patch) == 0
    commit(fx, PLAIN)
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out


@pytest.mark.blocking
def test_a_listed_nous_pass_beside_a_claude_pass_lands_safety_code(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    configure(fx, monkeypatch, [MODEL])
    toy.build(fx, GUARD, "LIMIT = 1\n")
    assert toy.land_now(fx, capsys)[0] == land_io.PROTECTED
    assert judge(fx, NOUS, two.patch_of(fx), second=True) == 0
    code, out = toy.land_now(fx, capsys)
    assert code == 0, out
    (sheet,) = two.sheets(fx)
    assert f"{NOUS} (saw the patch, not the tree)" in sheet.read_text()
    assert f"- {REVIEWER}: PASS" in sheet.read_text()


@pytest.mark.blocking
def test_two_nous_passes_do_not_land_safety_code(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    configure(fx, monkeypatch, [MODEL, NEXT])
    patch = stage(fx, GUARD)
    assert judge(fx, NOUS, patch) == 0
    assert judge(fx, f"nous:{NEXT}", patch, second=True) == 0
    commit(fx, GUARD)
    before = toy.state(fx)
    code, out = toy.land_now(fx, capsys)
    assert code == land_io.PROTECTED and "saw the tree" in out, out
    assert toy.state(fx) == before


@pytest.mark.blocking
def test_one_model_by_two_routes_is_one_model(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    again = "nous:anthropic/claude-fable-5.2"
    configure(fx, monkeypatch, ["anthropic/claude-fable-5.2"])
    toy.build(fx, GUARD, "LIMIT = 1\n")
    assert judge(fx, again, two.patch_of(fx), second=True) == 2
    assert "already passed" in capsys.readouterr().out and hermes.sent() == []
    assert judge(fx, again, two.patch_of(fx), words="none") in (0, 3)
    assert toy.land_now(fx, capsys)[0] == land_io.PROTECTED


def routed(fx: toy.Fixture, route: str, reviewer: str) -> None:
    digest = review_io.sha256_text(two.patch_of(fx))[:16]
    fx.audits += 1
    key = f"review:{UNIT}:{digest}"
    toy.note(fx, "note", f"gate:{UNIT}:{fx.audits}", review.gate_summary(UNIT, 0, 0, "a" * 32))
    words = f"review:{UNIT} cycle 1{route} sha={digest} reviewer={reviewer} ruled=-"
    intent = toy.note(fx, "intent", key, words)
    summary = review.summary_line(UNIT, 1, "PASS", digest, [], f"AUDIT-{fx.audits:04d}")
    toy.note(fx, "outcome", key, summary, status="ok", ref=intent)


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("first", "other", "lands"),
    [
        (" route=nous", " route=nous", False),
        (" route=nous", " route=claude", True),
        ("", " route=nous", True),
        ("", "", True),
        (" route=claude", " route=other", False),
        (" route=nou…", " route=claude", False),
    ],
)
def test_the_route_is_read_from_the_ledger_and_not_from_the_name(
    fx: toy.Fixture, capsys, first: str, other: str, lands: bool
) -> None:
    toy.write(fx.tree, GUARD, "LIMIT = 1\n")
    toy.git(fx.tree, "add", "--", GUARD)
    commit(fx, GUARD)
    routed(fx, first, "one-model")
    routed(fx, other, "two-model")
    code, out = toy.land_now(fx, capsys)
    assert (code == 0) is lands, out


SPELLINGS = [
    "anthropic/claude-opus-5.5", "Claude-Opus-5.5", "anthropic/claude-5.5-opus",
    "claude_opus_5_5", "anthropic/claude-opus-55:free", "anthropic/claude-opus-latest",
    "claude-opus-5-5-20251101",
]  # fmt: skip


@pytest.mark.blocking
@pytest.mark.parametrize("spelling", SPELLINGS)
def test_the_builder_under_another_spelling_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, spelling: str
) -> None:
    configure(fx, monkeypatch, [spelling])
    patch = stage(fx, PLAIN)
    assert judge(fx, f"nous:{spelling}", patch) == 0
    commit(fx, PLAIN)
    code, out = toy.land_now(fx, capsys)
    assert code == 2 and f"is the builder {toy.BUILDER}" in out, out


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("claude-fable-5-1", "claude-fable-5-2"), ("claude-opus-5-5", "claude-sonnet-5-5"),
        ("claude-opus-5", "claude-opus-4-5"), ("gpt-6-astra", "gpt-5.6-sol"),
        (NOUS, f"nous:{NEXT}"), ("claude-fable-5-2", "nous:anthropic/claude-opus-5.5"),
        ("nous:hermes-4-70b", "nous:hermes-4-405b"),
    ],
)  # fmt: skip
def test_two_models_stay_two(one: str, other: str) -> None:
    assert not review.same_model(one, other) and not review.same_model(other, one)


def command(fx: toy.Fixture, monkeypatch, reviewer: str, patch: str, *more: str) -> int:
    places = two.places_for(fx)
    toy.write(fx.main, "logs/scratch/x.patch", patch)
    monkeypatch.setattr(review_run, "read_places", lambda *a, **k: places)
    monkeypatch.setattr(review_io, "run_make_check", lambda *a, **k: pytest.fail("a gate ran"))
    named = str(fx.main / "logs/scratch/x.patch")
    return cli.main(["review", "--handoff", UNIT, "--reviewer", reviewer, "--patch", named, *more])


@pytest.mark.blocking
@pytest.mark.parametrize("spelling", SPELLINGS)
def test_the_command_refuses_the_builder_before_its_gate(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, spelling: str
) -> None:
    configure(fx, monkeypatch, [spelling])
    patch = stage(fx, PLAIN)
    assert command(fx, monkeypatch, f"nous:{spelling}", patch) == 2
    assert "is the builder" in capsys.readouterr().err
    assert hermes.sent() == [] and history(fx) == []


@pytest.mark.blocking
@pytest.mark.parametrize("name", [
    "nous:", "nous", "NOUS:-t", "nous:a b", "nous:" + "x" * 60, "nous :acme/far-9", " nous:far-9",
])  # fmt: skip
def test_a_name_that_is_no_model_is_refused_before_anything(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, name: str
) -> None:
    configure(fx, monkeypatch, [name.partition(":")[2]])
    patch = stage(fx, PLAIN)
    assert command(fx, monkeypatch, name, patch) == 2
    assert judge(fx, name, patch) == 2
    assert hermes.sent() == [] and [e["kind"] for e in history(fx)] == ["note"]


@pytest.mark.blocking
@pytest.mark.parametrize("found", ["none", "", "secret", None])
def test_a_class_that_is_not_known_sends_nothing(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, found: object
) -> None:
    settings = configure(fx, monkeypatch, [MODEL])
    settings["providers"] = {} if found is None else {"nous": found}
    assert judge(fx, NOUS, stage(fx, PLAIN)) == 2
    assert hermes.sent() == [] and [e["kind"] for e in history(fx)] == ["note"]


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("reply", "code"), [(PASS, 1), ("PASS\n", 0), (BLOCK.replace("BLOCK 1", "PASS"), 0)]
)
def test_three_failed_sends_end_the_cycle_and_are_no_pass(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, reply: str, code: int
) -> None:
    configure(fx, monkeypatch, [MODEL])
    monkeypatch.setattr(review_run.time, "sleep", lambda seconds: None)
    hermes.says(reply, code)
    patch = stage(fx, PLAIN)
    assert judge(fx, NOUS, patch) == 1
    assert len(hermes.sent()) == 3
    kinds = [(e["status"], e["class"]) for e in history(fx) if e["kind"] == "outcome"]
    assert kinds == [("error", "transient")] * 3 + [("error", "blocking")]
    assert "exhausted" in history(fx)[-1]["summary"]
    assert not list((fx.main / "docs" / "audit").glob("*.md"))
    commit(fx, PLAIN)
    assert toy.land_now(fx, capsys)[0] == 2


@pytest.mark.blocking
def test_the_audit_names_the_model_the_route_and_what_was_seen(
    fx: toy.Fixture, hermes: Hermes, monkeypatch
) -> None:
    configure(fx, monkeypatch, [MODEL])
    assert judge(fx, NOUS, stage(fx, PLAIN)) == 0
    (audit,) = (fx.main / "docs" / "audit").glob("AUDIT-*.md")
    text = audit.read_text()
    assert f"reviewer: {NOUS}\n" in text and "verdict: PASS\n" in text
    assert "route `nous`" in text and "saw the patch and the handoff, not the tree" in text
    assert "codex exec" not in text
    (intent,) = [e for e in history(fx) if e["kind"] == "intent"]
    assert " route=nous " in intent["summary"] and f"reviewer={NOUS} " in intent["summary"]


@pytest.mark.blocking
@pytest.mark.parametrize(("reviewer", "route"), [(REVIEWER, "claude"), (two.OTHER, "codex")])
def test_a_reviewer_of_the_tree_records_its_own_route(
    fx: toy.Fixture, monkeypatch, reviewer: str, route: str
) -> None:
    configure(fx, monkeypatch)
    two.replying(monkeypatch, {"text": PASS})
    assert judge(fx, reviewer, stage(fx, PLAIN)) == 0
    (intent,) = [e for e in history(fx) if e["kind"] == "intent"]
    assert review.route_of(intent["summary"]) == route and review.saw_tree(route)


@pytest.mark.blocking
def test_a_later_cycle_sends_the_findings_and_the_dispositions(
    fx: toy.Fixture, hermes: Hermes, monkeypatch
) -> None:
    configure(fx, monkeypatch, [MODEL])
    prompt = "cycle $CYCLE of $HANDOFF\n$PRIOR_FINDINGS\n$DISPOSITIONS\n"
    real = two.places_for

    def places_for(fixture: toy.Fixture) -> review_io.Places:
        places = real(fixture)
        places.prompt_path.write_text(prompt)
        return places

    monkeypatch.setattr(two, "places_for", places_for)
    hermes.says(BLOCK)
    first = stage(fx, PLAIN)
    assert judge(fx, NOUS, first) == 1
    second = stage(fx, PLAIN, "VALUE = 2\n")
    hermes.says(PASS)
    assert judge(fx, NOUS, second) == 2
    assert judge(fx, NOUS, second, words="F1 is mended.") == 0
    one, later = (s["text"] for s in hermes.sent())
    assert "cycle 1 of HANDOFF-0900" in one and "wrong" not in one
    assert "cycle 2 of HANDOFF-0900" in later and "F1 is mended." in later
    assert "| F1 | blocking | a.py:1 | wrong | fix |" in later
    assert later.endswith(second) and toy.TOY in later and "`build`" in later
    assert str(fx.main) not in later


def keep(fx: toy.Fixture, rel: str) -> None:
    toy.write(fx.main, rel, "")


HELD = ("memory/notes/his-own-words.md", "logs/ledger/2001-01.jsonl", "memory/files/a b.md")
WAYS = {
    "a string": "OPEN = 'X'\n", "a sentence": "see X.\n", "a line": "at X:12\n",
    "an absolute path": "/Users/x/brain/X\n", "after an escape": 'T = "a\\nX\\n"\n',
    "a question": "is it X?\n", "a shout": "X!\n", "in italics": "_X_\n", "a setting": "X=1\n",
    "a query": "X&a=X~\n", "an ellipsis": "X…\n", "more letters": "Xx\n",
}  # fmt: skip


@pytest.mark.blocking
@pytest.mark.parametrize("rel", HELD)
@pytest.mark.parametrize("way", WAYS)
def test_a_patch_that_names_a_kept_file_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys, way: str, rel: str
) -> None:
    configure(fx, monkeypatch, [MODEL])
    keep(fx, rel)
    patch = stage(fx, PLAIN, WAYS[way].replace("X", rel))
    assert command(fx, monkeypatch, NOUS, patch) == 2
    assert rel in capsys.readouterr().err
    assert judge(fx, NOUS, patch) == 2
    assert hermes.sent() == [] and [e["kind"] for e in history(fx)] == ["note"]


@pytest.mark.blocking
@pytest.mark.parametrize("rel", ["memory/notes/a.md", "logs/ledger/2001-02.jsonl"])
def test_a_patch_of_the_vault_or_the_logs_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, rel: str
) -> None:
    configure(fx, monkeypatch, [MODEL])
    patch = stage(fx, rel)
    assert command(fx, monkeypatch, NOUS, patch) == 2
    assert hermes.sent() == []


MENTIONS = [
    "ROOTS = ('memory/', 'logs/')\n",
    "LEDGER = 'logs/ledger'\n",
    "GLOB = 'memory/**/*.md'\n",
    "TOY = 'memory/notes/a.md'\n",
    "NAME = 'logs/ledger/YYYY-MM.jsonl'\n",
    "import in_memory\n",
]


@pytest.mark.blocking
@pytest.mark.parametrize("line", MENTIONS)
def test_a_mention_that_names_no_kept_file_is_sent(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, line: str
) -> None:
    configure(fx, monkeypatch, [MODEL])
    keep(fx, "memory/notes/his-own-words.md")
    keep(fx, "logs/ledger/2001-01.jsonl")
    assert judge(fx, NOUS, stage(fx, PLAIN, line)) == 0
    assert len(hermes.sent()) == 1


@pytest.mark.blocking
@pytest.mark.parametrize(
    "line", ['P = ROOT / "memory" / "notes" / "kept.md"\n', "P = 'memory//notes/./kept.md'\n"]
)
def test_a_name_in_another_form_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, line: str
) -> None:
    configure(fx, monkeypatch, [MODEL])
    keep(fx, "memory/notes/kept.md")
    assert judge(fx, NOUS, stage(fx, PLAIN, line)) == 2
    assert hermes.sent() == []


@pytest.mark.blocking
@pytest.mark.parametrize("name", ["gone.md", "gone away.md", "gone-é.md"])
@pytest.mark.parametrize("act", ["rm", "mv"])
def test_a_name_gone_from_the_disk_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, name: str, act: str
) -> None:
    configure(fx, monkeypatch, [MODEL])
    rel = f"memory/notes/{name}"
    two.seed(fx, {rel: "his words\n"})
    toy.git(fx.main, act, "--", rel, *(["memory/moved.md"] if act == "mv" else []))
    toy.git(fx.main, "commit", "--quiet", "-m", "gone")
    assert not (fx.main / rel).exists()
    assert judge(fx, NOUS, stage(fx, PLAIN, f"was it {rel}?\n")) == 2
    assert hermes.sent() == []


@pytest.mark.blocking
def test_names_that_git_cannot_check_are_refused(tmp_path: Path) -> None:
    assert "could not be checked" in nous_review.read_gone(tmp_path, ["memory/a.md"])


@pytest.mark.blocking
def test_a_handoff_or_a_disposition_that_names_a_kept_file_is_refused(
    fx: toy.Fixture, hermes: Hermes, monkeypatch
) -> None:
    configure(fx, monkeypatch, [MODEL])
    keep(fx, "memory/notes/kept.md")
    patch = stage(fx, PLAIN)
    assert judge(fx, NOUS, patch, words="as memory/notes/kept.md says") == 2
    toy.write(fx.main, toy.HANDOFF_REL, toy.TOY + "\nHis words: `memory/notes/kept.md`.\n")
    assert judge(fx, NOUS, patch) == 2
    assert hermes.sent() == []


@pytest.mark.blocking
def test_a_dry_run_shows_what_would_go_and_sends_nothing(
    fx: toy.Fixture, hermes: Hermes, monkeypatch, capsys
) -> None:
    configure(fx, monkeypatch, [MODEL])
    patch = stage(fx, PLAIN)
    assert command(fx, monkeypatch, NOUS, patch, "--dry-run") == 0
    assert patch in capsys.readouterr().out
    assert hermes.sent() == [] and history(fx) == []


@pytest.mark.blocking
def test_a_send_refused_inside_an_attempt_is_a_failed_attempt(
    fx: toy.Fixture, hermes: Hermes, monkeypatch
) -> None:
    configure(fx, monkeypatch, [MODEL])
    asked = nous_review.Asked()
    places = two.places_for(fx)
    code, text, why = nous_review.run_attempt(MODEL, UNIT, "no diff\n", places, asked)
    assert (code, text) == (1, "") and "diff --git" in why
    assert hermes.sent() == []
