import subprocess
from pathlib import Path

import pytest
from roletools import make_run_settings, role_text, write_repo

from kgme import (
    approve,
    atlas_read,
    cli,
    ledger,
    paths,
    roles_io,
    roles_run,
    rules,
    rules_io,
    session_read,
)
from kgme import commit_io as committing
from tests import test_land as toy
from tests import test_yes as said

pytestmark = pytest.mark.blocking

PAGE = """---
id: READER-RULES
modified: 2026-01-01T09:00:00-08:00
---

# The rules in force

One line per rule.

## data
- `data.acme` Acme sees nothing. (ADR-001)
- `data.tiers` Tier 1 stays local (always). (ADR-002, ADR-003)

## code
- `code.names` Names are long. (ADR-004)

## Replaced wording
- `code.names` `names are short`
"""
STALE = ["acme sees nothing"]
NEW = "Acme is open for reviews."
QUOTE = "acme is clear for reviews"


@pytest.fixture
def base(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in approve.AGENT_MARKERS:
        monkeypatch.delenv(name, raising=False)
    for name, value in toy.GIT_ENV.items():
        monkeypatch.setenv(name, value)
    origin, main = tmp_path / "origin.git", (tmp_path / "brain").resolve()
    toy.git(tmp_path, "init", "--quiet", "--bare", "--initial-branch=main", str(origin))
    toy.write(main, ".gitignore", "logs/\n")
    toy.write(main, rules.PAGE, PAGE)
    toy.write(main, "skills/toy/SKILL.md", "# Toy\n\nAcme sees nothing.\n")
    toy.write(main, "docs/adr/ADR-001-x.md", "Acme sees nothing.\n")
    toy.git(main, "init", "--quiet", "--initial-branch=main")
    toy.git(main, "add", "--all")
    toy.git(main, "commit", "--quiet", "--message", "seed")
    toy.git(main, "remote", "add", "origin", str(origin))
    toy.git(main, "push", "--quiet", "--set-upstream", "origin", "main")
    (tmp_path / "home/.hermes/profiles").mkdir(parents=True)
    return main


def change(base: Path, key: str, text: str, word: str | None = None, stale=STALE) -> int:
    settings = toy.make_settings(base.parent)
    return rules_io.run_set(base, settings, key, text, word, stale, base.parent / "home", said.NOW)


def recorded(base: Path) -> list[dict]:
    dirs = ledger.read_base_dirs(toy.make_settings(base.parent), base)
    return ledger.read(dirs, stream="ledger")


def assert_untouched(base: Path) -> None:
    assert (base / rules.PAGE).read_text() == PAGE
    assert toy.git(base, "rev-list", "--count", "HEAD") == "1"
    assert toy.git(base, "status", "--porcelain") == ""


def test_the_page_reads_back_as_it_was_written() -> None:
    page = rules.parse(PAGE)
    assert rules.render(page) == PAGE
    assert page.topics == ("data", "code")
    assert page.rule("data.tiers").text == "Tier 1 stays local (always)."
    assert "Replaced" not in rules.carried(page) and "short" not in rules.carried(page)


@pytest.mark.parametrize(
    "old,new",
    [("- `data.acme`", "- data.acme"), ("`data.tiers`", "`data.acme`"), (" (ADR-004)", ""),
     ("`code.names` Names", "`data.names` Names"), ("## code", "## data"),
     ("`names are short`", "`(`")],
)  # fmt: skip
def test_a_page_with_a_broken_line_is_refused(old: str, new: str) -> None:
    with pytest.raises(ValueError):
        rules.parse(PAGE.replace(old, new, 1))


def test_list_prints_by_topic(base: Path, capsys, monkeypatch) -> None:
    assert cli.main(["rule", "--base", str(base), "list"]) == 0
    whole = capsys.readouterr().out
    assert whole.startswith("## data\n- `data.acme`") and "## code" in whole
    assert "names are short" not in whole
    assert rules_io.run_list(base, ["code"]) == 0
    assert "data.acme" not in capsys.readouterr().out
    assert rules_io.run_list(base, ["nope"]) == 2


def test_a_quoted_rule_replaces_the_line_in_one_commit_and_one_event(base: Path) -> None:
    said.say(base.parent / "home", f"ok so {QUOTE}, code only")
    toy.write(base, "other.txt", "staged by somebody else\n")
    toy.git(base, "add", "other.txt")
    assert change(base, "data.acme", NEW, QUOTE) == 0
    events = recorded(base)
    assert [e["kind"] for e in events] == ["approval"]
    assert QUOTE in events[0]["summary"] and "code only" not in str(events)
    page = rules.parse((base / rules.PAGE).read_text())
    rule = page.rule("data.acme")
    assert rule.text == NEW and events[0]["id"] in rule.source
    assert [item.key for item in page.replaced] == ["code.names", "data.acme"]
    assert "modified: 2026-12-23T12:00:00-08:00" in page.head
    assert toy.git(base, "show", "--name-only", "--format=", "HEAD") == rules.PAGE
    assert toy.git(base, "status", "--porcelain") == "A  other.txt"


def test_a_held_rule_without_his_quote_writes_nothing(base: Path, capsys) -> None:
    said.say(base.parent / "home", "good morning")
    assert change(base, "data.acme", NEW) == 2
    assert "give --word" in capsys.readouterr().err
    assert change(base, "data.acme", NEW, QUOTE) == 2
    assert change(base, "data.acme", NEW, "g") == 2
    assert recorded(base) == []
    assert_untouched(base)


@pytest.mark.parametrize(
    "key,text",
    [("code.names", "Names go to OpenAI."), ("code.new", "The budget is 90 dollars."),
     ("code.new", "Deleting his files is fine."), ("code.provider", "Any will do."),
     ("code.new", "Every worker reads `memory/`."), ("data.new", "Anything at all.")],
)  # fmt: skip
def test_a_held_subject_is_held_under_any_key(base: Path, key: str, text: str) -> None:
    assert change(base, key, text, stale=["names were long"]) == 2
    assert_untouched(base)


def test_an_ordinary_rule_needs_no_quote_and_a_new_key_joins_its_topic(base: Path) -> None:
    assert change(base, "code.names", "Names are plain.", stale=["names are long"]) == 0
    assert change(base, "code.files", "Files are small.", stale=[]) == 0
    page = rules.parse((base / rules.PAGE).read_text())
    assert [r.key for r in page.rules if r.topic == "code"] == ["code.names", "code.files"]
    assert [e["kind"] for e in recorded(base)] == ["note", "note"]


def test_one_message_changes_a_rule_once(base: Path) -> None:
    said.say(base.parent / "home", QUOTE)
    assert change(base, "data.acme", NEW, QUOTE) == 0
    assert change(base, "data.acme", "Acme sees all.", QUOTE, ["open for reviews"]) == 2
    assert change(base, "data.tiers", "Tier 1 stays home.", QUOTE, ["stays local"]) == 0


@pytest.mark.parametrize("pattern", ["acme is open", "names are long", "(", "for reviews|x"])
def test_a_pattern_that_matches_a_rule_in_force_is_refused(base: Path, pattern: str) -> None:
    said.say(base.parent / "home", QUOTE)
    assert change(base, "data.acme", NEW, QUOTE, [pattern]) == 2
    assert_untouched(base)


def test_wording_that_was_replaced_cannot_come_back_under_another_key() -> None:
    page = rules.parse(PAGE)
    assert "code.names" in rules.set_problem(page, "code.files", "Names are short here.", [])
    assert rules.set_problem(page, "code.names", "Names are short.", ["names are long"]) == ""
    back = rules.with_rule(page, rules.Rule("code.names", "Names are short.", "X"), ["are long"])
    assert [item.pattern for item in back.replaced] == ["are long"]


@pytest.mark.parametrize(
    "key,text,stale",
    [("code", "x y", []), ("nope.x", "x y", []), ("code.x", "two\nlines", []),
     ("code.names", "Names are plain.", []), ("code.names", "Names are long.", ["old words"]),
     ("code.x", "y" * rules.CAP, []), ("code.x", "zero\u200bwidth", [])],
)  # fmt: skip
def test_a_malformed_change_writes_nothing(base: Path, key: str, text: str, stale: list) -> None:
    assert change(base, key, text, stale=stale) == 2
    assert recorded(base) == []
    assert_untouched(base)


def test_a_builder_a_workspace_and_a_dirty_page_are_refused(base: Path, monkeypatch) -> None:
    monkeypatch.setenv("CLAUDECODE", "1")
    assert change(base, "code.files", "Files are small.", stale=[]) == 2
    monkeypatch.delenv("CLAUDECODE")
    tree = base.parent / "tree"
    toy.git(base, "worktree", "add", "--quiet", "-b", "side", str(tree))
    assert change(tree, "code.files", "Files are small.", stale=[]) == 2
    (base / rules.PAGE).write_text(PAGE + "\n")
    assert change(base, "code.files", "Files are small.", stale=[]) == 2
    assert recorded(base) == []


def test_a_commit_that_fails_puts_the_page_back_and_says_so(base: Path, monkeypatch) -> None:
    def fail(*_: object) -> None:
        toy.git(base, "add", rules.PAGE)
        raise subprocess.CalledProcessError(1, "git", stderr="index.lock")

    said.say(base.parent / "home", QUOTE)
    with monkeypatch.context() as patched:
        patched.setattr(committing, "write_commit", fail)
        assert change(base, "data.acme", NEW, QUOTE) == 2
    assert_untouched(base)
    first, second = recorded(base)
    assert second["kind"] == "correction" and second["ref"] == first["id"]
    assert change(base, "data.acme", NEW, QUOTE) == 0, "the same words still count"


def test_check_fails_on_a_stale_skill_and_not_on_an_adr(base: Path, capsys) -> None:
    assert rules_io.run_check(base) == 0
    said.say(base.parent / "home", QUOTE)
    assert change(base, "data.acme", NEW, QUOTE) == 0
    capsys.readouterr()
    assert cli.main(["rule", "--base", str(base), "check"]) == 1
    out = capsys.readouterr().out
    assert "skills/toy/SKILL.md:3: stale-rule: data.acme" in out and "ADR-001" not in out
    toy.write(base, "skills/toy/SKILL.md", "# Toy\n\nAcme reviews.\n")
    assert rules_io.run_check(base) == 0
    (base / rules.PAGE).unlink()
    assert rules_io.run_check(base) == 2


SLICED = {
    "kgme/aa.py": "A = 1\n",
    "docs/adr/ADR-001-x.md": "---\nid: ADR-001\nstatus: accepted\n---\n\nSee `kgme/aa.py`.\n",
    "docs/adr/ADR-0010-y.md": "---\nid: ADR-0010\nstatus: accepted\n---\n\nSee `kgme/aa.py`.\n",
    "docs/audit/a.md": "---\nid: AUDIT-0001\n---\n\nSee `kgme/aa.py`.\n",
    "docs/audit/plain.md": "See `kgme/aa.py`.\n",
    "docs/handoff/done/h2.md": "---\nid: HANDOFF-0002\nstatus: done\n---\n\nSee `kgme/aa.py`.\n",
    "docs/handoff/h3.md": "---\nid: HANDOFF-0003\nstatus: open\n---\n\nSee `kgme/aa.py`.\n",
    "docs/readers/r.md": "See `kgme/aa.py`.\n",
}
SETTINGS = {"paths": {"tier1_paths": ["elsewhere/tier1"]}}


def sliced(tree: Path, why: str = "", around: tuple = ()) -> str:
    text = f"---\nid: HANDOFF-0001\nstatus: open\n---\n\n{why}\n\n## Outputs\n"
    text += "`kgme/aa.py`, a report under `docs/audit/`\n"
    for rel, held in {**SLICED, "docs/handoff/h1.md": text}.items():
        toy.write(tree, rel, held)
    handoff = None if around else "HANDOFF-0001"
    return atlas_read.read_slice(tree, SETTINGS, handoff, list(around), 9000).text


def test_a_slice_leaves_history_out_and_keeps_what_is_live(tmp_path: Path) -> None:
    text = sliced(tmp_path)
    for gone in ("docs/adr/", "docs/audit/a", "docs/audit/plain", "docs/handoff/done"):
        assert gone not in text, gone
    for kept in ("docs/handoff/h3.md", "docs/readers/r.md", "## kgme/aa.py (seed)"):
        assert kept in text, kept
    alone = sliced(tmp_path, around=("kgme/aa.py",))
    assert "docs/adr/" not in alone and "docs/readers/r.md" in alone


def test_a_slice_holds_the_history_its_handoff_names_and_no_other(tmp_path: Path) -> None:
    text = sliced(tmp_path, "Amends ADR-001, after HANDOFF-0002 and AUDIT-0001.")
    for named in ("docs/adr/ADR-001-x.md", "docs/handoff/done/h2.md", "docs/audit/a.md"):
        assert named in text, named
    assert "ADR-0010" not in text and "docs/audit/plain.md" not in text
    by_path = sliced(tmp_path, "Read `docs/adr/ADR-0010-y.md`.")
    assert "docs/adr/ADR-0010-y.md" in by_path and "ADR-001-x" not in by_path


def write_role(tmp_path: Path, page: str | None, **fields: object) -> Path:
    base = write_repo(tmp_path, {"build/reader": role_text("build", "reader", **fields)})
    if page is not None:
        toy.write(base, rules.PAGE, page)
        toy.git(base, "add", rules.PAGE)
        toy.git(base, "-c", "user.name=t", "-c", "user.email=t@l", "commit", "-qm", "rules")
    return base


def launched(base: Path, monkeypatch: pytest.MonkeyPatch, topics: object = None) -> tuple:
    if topics is not None:
        held = roles_run.read_runnable

        def named(*args: object) -> tuple:
            data, why = held(*args)
            return {**data, "rules": topics}, why

        monkeypatch.setattr(roles_run, "read_runnable", named)
    calls: list[list[str]] = []
    dirs = ledger.read_test_dirs(make_run_settings(), base)
    code = roles_run.run_agent(
        base, make_run_settings(), "build.reader", "x", dirs=dirs,
        run_child=lambda argv, env: calls.append(argv) or 0,
    )  # fmt: skip
    if not calls:
        return code, ""
    return code, Path(calls[0][calls[0].index(roles_run.PROMPT_FLAG) + 1]).read_text()


def test_a_role_that_names_no_topic_gets_the_whole_page(tmp_path: Path, monkeypatch) -> None:
    code, prompt = launched(write_role(tmp_path, PAGE), monkeypatch)
    assert code == 0
    assert "`data.acme`" in prompt and "`code.names`" in prompt and "are short" not in prompt
    assert prompt.index("# The rules in force") < prompt.index("# Role: build.reader")


def test_a_role_gets_only_the_topics_it_names(tmp_path: Path, monkeypatch) -> None:
    code, prompt = launched(write_role(tmp_path, PAGE), monkeypatch, ["code"])
    assert code == 0 and "`code.names`" in prompt and "`data.acme`" not in prompt


@pytest.mark.parametrize("topics", [["nope"], "code", [1]])
def test_a_role_with_a_topic_that_is_not_there_never_starts(
    tmp_path: Path, monkeypatch, topics: object
) -> None:
    assert launched(write_role(tmp_path, PAGE), monkeypatch, topics) == (2, "")


def test_a_checkout_without_the_page_still_launches(tmp_path: Path, monkeypatch) -> None:
    code, prompt = launched(write_role(tmp_path, None), monkeypatch)
    assert code == 0 and "# The rules in force" not in prompt


def test_a_loose_launch_carries_the_committed_rules_after_the_constitution(tmp_path: Path) -> None:
    base = write_role(tmp_path, PAGE)
    toy.write(base, "CLAUDE.md", "# Constitution\n")
    toy.git(base, "add", "CLAUDE.md")
    toy.git(base, "-c", "user.name=t", "-c", "user.email=t@l", "commit", "-qm", "c")
    toy.write(base, rules.PAGE, PAGE.replace("Names are long", "Names are not committed"))
    text, record = session_read.read_carried_prompt(base, base, make_run_settings(), None)
    assert record["carried"][:2] == ["CLAUDE.md", rules.PAGE] and record["rules_sha256"]
    assert text.index("# Constitution") < text.index("# The rules in force")
    assert "Names are long" in text and "not committed" not in text
    opening, _ = roles_run.read_opening(base, text, ("code",))
    assert "`code.names`" in opening and "`data.acme`" not in opening
    assert opening.count("# The rules in force") == 1


@pytest.mark.parametrize("topics", [(), ("code",)])
def test_a_page_that_does_not_parse_is_not_carried(tmp_path: Path, topics: tuple) -> None:
    base = write_role(tmp_path, PAGE + "a loose line\n")
    toy.write(base, "CLAUDE.md", "# Constitution\n")
    toy.git(base, "add", "CLAUDE.md")
    toy.git(base, "-c", "user.name=t", "-c", "user.email=t@l", "commit", "-qm", "c")
    with pytest.raises(ValueError):
        rules_io.read_carried(base, topics)
    text, record = session_read.read_carried_prompt(base, base, make_run_settings(), None)
    assert "`data.acme`" not in text and rules.PAGE not in record["carried"]
    assert "ValueError" in record["rules_error"] and "rules_sha256" not in record
    opening, said = roles_run.read_opening(base, text, topics)
    assert opening == text and "ValueError" in said["rules_error"]


@pytest.mark.parametrize("topic", ["land", "review"])
def test_every_rule_of_landing_and_review_is_held(topic: str) -> None:
    assert rules.is_held(f"{topic}.green", "Green work lands itself.")


@pytest.mark.parametrize(
    "said",
    ["publish", "Publishes", "published", "publishing", "publication", "republish", "submit",
     "submits", "submitted", "submitting", "submission", "resubmit", "sign", "signs", "signed",
     "signing", "signature", "signatures", "signatory", "sign-off", "countersign"],
)  # fmt: skip
def test_the_acts_done_in_his_name_are_held_in_every_form(said: str) -> None:
    assert rules.is_held("code.new", f"Agents may {said} reports.")
    assert rules.is_held(f"code.{said.lower()}", "Reports are short.")


def test_a_word_that_only_looks_like_one_is_not_held() -> None:
    assert not rules.is_held("code.new", "A signal is designed, assigned and public.")


def test_a_role_may_name_its_topics(tmp_path: Path) -> None:
    base = write_role(tmp_path, PAGE, rules=["code"])
    found = [f.line() for f in roles_io.read_findings(base, make_run_settings())]
    assert not [line for line in found if "not in the registry" in line]


def test_the_command_acts_on_this_checkout_by_default(base: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(paths, "root", lambda: base)
    assert cli.main(["rule", "list", "--topic", "code"]) == 0
    assert capsys.readouterr().out == "## code\n- `code.names` Names are long. (ADR-004)\n"
