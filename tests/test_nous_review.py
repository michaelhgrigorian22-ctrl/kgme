import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from kgme import diff_lane, ledger, nous_review, review_parse

MODEL = "glm-9"
UNIT = "HANDOFF-0999"
TOY = f"---\nid: {UNIT}\nstatus: open\n---\n\n# Toy\n"
PATCH = (
    "diff --git a/kgme/x.py b/kgme/x.py\n--- a/kgme/x.py\n+++ b/kgme/x.py\n@@ -1 +1 @@\n-a\n+b\n"
)
HEAD = "| id | class | file:line | finding | fix |\n|---|---|---|---|---|\n"
ROW = "| F1 | blocking | kgme/x.py:1 | wrong | mend |\n"
RULES = "Review $HANDOFF from $PATCH_PATH, sha $SHA.\n\n$PRIOR_FINDINGS $DISPOSITIONS\n"


def reply(table: str, verdict: str) -> str:
    return f"## Findings\n{table}\n## Verdict\n{verdict}\n\n## Notes\nnone\n"


CLEAN = reply(HEAD + "| (none) | | | | |\n", "PASS")


class Sender:
    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.calls: list[tuple[str, str]] = []

    def __call__(self, model: str, text: str) -> str:
        self.calls.append((model, text))
        return self.answer


@pytest.fixture
def places(tmp_path: Path, monkeypatch) -> SimpleNamespace:
    folder = tmp_path / "docs" / "handoff"
    folder.mkdir(parents=True)
    (folder / "toy.md").write_text(TOY)
    rules = tmp_path / "prompt.md"
    rules.write_text(RULES)
    settings = {"providers": {"nous": "code"}, "paths": {"tier1_paths": []}}
    monkeypatch.setattr(diff_lane.config, "read_config", lambda *a, **k: settings)
    dirs = ledger.Dirs(tmp_path / "logs" / "ledger", tmp_path / "logs" / "trace", ())
    return SimpleNamespace(
        handoff_dir=folder, prompt_path=rules, dirs=dirs, root=tmp_path, tree=tmp_path
    )


def prepare(monkeypatch, places: SimpleNamespace, answer: str, patch: str = PATCH):
    send = Sender(answer)
    monkeypatch.setattr(nous_review.nous_send, "send", send)
    return send, lambda: nous_review.review(MODEL, UNIT, patch, places)


def recorded(places: SimpleNamespace) -> list[dict]:
    found = []
    for path in sorted(places.dirs.ledger.rglob("*.jsonl")):
        found += [json.loads(line) for line in path.read_text().splitlines()]
    return found


@pytest.mark.blocking
def test_a_clean_reply_is_the_parsed_review_and_its_text(monkeypatch, places) -> None:
    send, go = prepare(monkeypatch, places, CLEAN)
    parsed, text = go()
    assert text == CLEAN and parsed == review_parse.parse_review(CLEAN)
    assert parsed.verdict_word == "PASS" and parsed.findings == []
    assert [e["status"] for e in recorded(places)] == [None, "ok"]
    assert [model for model, _ in send.calls] == [MODEL]


@pytest.mark.blocking
def test_a_block_keeps_its_rows(monkeypatch, places) -> None:
    _, go = prepare(monkeypatch, places, reply(HEAD + ROW, "BLOCK, 1 blocking"))
    parsed, _ = go()
    assert parsed.verdict_word == "BLOCK"
    assert review_parse.open_blocking(parsed.findings) == ["F1"]


@pytest.mark.blocking
def test_the_text_sent_is_the_rules_the_handoff_and_the_patch(monkeypatch, places) -> None:
    send, go = prepare(monkeypatch, places, CLEAN)
    go()
    text = send.calls[0][1]
    rules = nous_review.build_rules(RULES, UNIT, PATCH)
    assert text == diff_lane.build_input(diff_lane.INSTRUCTION, TOY, rules + PATCH)
    assert f"Review {UNIT} from the patch below" in rules and "$" not in rules
    assert str(places.root) not in text
    digests = {e["payload_sha256"] for e in recorded(places)}
    assert digests == {nous_review.review_io.sha256_text(text)}


@pytest.mark.blocking
def test_the_loops_own_prompt_can_be_carried() -> None:
    prompt = Path(__file__).resolve().parents[1] / "control" / "review" / "prompt.md"
    rules = nous_review.build_rules(prompt.read_text(), UNIT, PATCH)
    assert diff_lane.patch_paths(rules + PATCH) == diff_lane.patch_paths(PATCH)
    for name in ("HANDOFF", "PATCH_PATH", "SHA", "CYCLE", "PRIOR_FINDINGS", "DISPOSITIONS"):
        assert f"${name}" not in rules


UNREADABLE = {
    "PASS with no table": "## Findings\nnone\n## Verdict\nPASS\n",
    "PASS alone": "VERDICT: PASS\n",
    "PASS above a blocking row": reply(HEAD + ROW, "PASS"),
    "PASS above a row with no class": reply(HEAD + ROW.replace("blocking", "bad"), "PASS"),
    "PASS above a row with another id": reply(HEAD + ROW.replace("F1", "1"), "PASS"),
    "PASS above a short row": reply(HEAD + "| F1 | blocking | wrong |\n", "PASS"),
    "BLOCK with no blocking row": reply(HEAD, "BLOCK"),
    "PASS above a blocking row with no leading pipe": reply(HEAD + ROW[2:], "PASS"),
    "PASS above a row with no pipe at either end": reply(HEAD + ROW[2:-3] + "\n", "PASS"),
    "PASS above a finding that is no row": reply(HEAD + "- **F1** blocking: wrong\n", "PASS"),
    "PASS above a second findings section": CLEAN + reply(HEAD + ROW, "BLOCK"),
    "PASS above a blocking row in another section": f"{CLEAN}\n## More\n{HEAD}{ROW}",
    "a verdict of two words": reply(HEAD, "PASS, or BLOCK if F1 is real"),
    "a table with no verdict": f"## Findings\n{HEAD}{ROW}",
    "nothing": "",
}


@pytest.mark.blocking
@pytest.mark.parametrize("answer", UNREADABLE.values(), ids=UNREADABLE.keys())
def test_an_unreadable_reply_is_a_failed_attempt(monkeypatch, places, answer: str) -> None:
    send, go = prepare(monkeypatch, places, answer)
    with pytest.raises(nous_review.UnreadableReply):
        go()
    assert len(send.calls) == 1
    assert [e["status"] for e in recorded(places)] == [None, "error"]


@pytest.mark.blocking
@pytest.mark.parametrize("path", ["memory/notes/a.md", "logs/ledger/2026-12.jsonl"])
def test_a_patch_that_names_the_vault_or_the_logs_sends_nothing(
    monkeypatch, places, path: str
) -> None:
    patch = PATCH + PATCH.replace("kgme/x.py", path)
    send, go = prepare(monkeypatch, places, CLEAN, patch)
    with pytest.raises(ValueError):
        go()
    assert send.calls == [] and recorded(places) == []


@pytest.mark.blocking
@pytest.mark.parametrize("patch", ["", " \n", "no diff here\n"])
def test_a_patch_that_is_no_diff_sends_nothing(monkeypatch, places, patch: str) -> None:
    send, go = prepare(monkeypatch, places, CLEAN, patch)
    with pytest.raises(ValueError):
        go()
    assert send.calls == [] and recorded(places) == []


@pytest.mark.blocking
def test_a_provider_of_class_none_sends_nothing(monkeypatch, places) -> None:
    send, go = prepare(monkeypatch, places, CLEAN)
    settings = {"providers": {"nous": "none"}, "paths": {"tier1_paths": []}}
    monkeypatch.setattr(diff_lane.config, "read_config", lambda *a, **k: settings)
    with pytest.raises(ValueError):
        go()
    assert send.calls == [] and recorded(places) == []


@pytest.mark.blocking
@pytest.mark.parametrize("rule", ["|---|---|---|---|---|", "---|---|---|---|---", "| :-- | --: |"])
def test_the_header_the_rule_line_and_the_none_row_are_no_findings(rule: str) -> None:
    head = f"| id | class | file:line | finding | fix |\n{rule}\n"
    assert nous_review.count_rows(reply(head + "| (none) | | | | |\n", "PASS")) == 0
    assert nous_review.count_rows(reply(head + ROW + ROW[2:], "BLOCK")) == 2


@pytest.mark.blocking
def test_a_task_suffix_is_taken_off_before_the_handoff_is_looked_up(monkeypatch, places) -> None:
    send = Sender(CLEAN)
    monkeypatch.setattr(nous_review.nous_send, "send", send)
    nous_review.review(MODEL, f"{UNIT}:send", PATCH, places)
    assert TOY in send.calls[0][1] and "`send`" in send.calls[0][1]


@pytest.mark.blocking
def test_the_ledger_and_the_console_never_hold_the_text(monkeypatch, places, capfd) -> None:
    _, go = prepare(monkeypatch, places, CLEAN, PATCH.replace("+b", "+SENTINEL"))
    go()
    assert "SENTINEL" not in json.dumps(recorded(places))
    assert capfd.readouterr() == ("", "")
