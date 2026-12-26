import pytest

from kgme.checks.stale_rule import Replaced, check_stale_rules, is_booted, pattern_problem

pytestmark = pytest.mark.blocking

OLD = "Send nothing through Acme."
RULE = Replaced("data.acme", "nothing through acme")


def handoff(status: str) -> str:
    return f"---\nid: HANDOFF-9001\nstatus: {status}\n---\n\n{OLD}\n"


def rows(path: str, text: str, *replaced: Replaced) -> list[str]:
    return [f.row() for f in check_stale_rules([(path, text)], replaced or (RULE,))]


@pytest.mark.parametrize(
    "path",
    ["CLAUDE.md", "README.md", "kgme.toml", "docs/readers/x.md", "skills/a/SKILL.md",
     "skills/a/lessons.md", "roles/build/builder.toml", "control/hermes/kgme-conductor/SOUL.md"],
)  # fmt: skip
def test_old_wording_in_a_boot_file_names_the_file_the_line_and_the_key(path: str) -> None:
    found = rows(path, f"# Title\n\n- {OLD}\n")
    assert found == [f"{path}:3: stale-rule: data.acme: replaced wording: nothing through Acme"]


@pytest.mark.parametrize(
    "path",
    ["docs/adr/ADR-001-x.md", "docs/audit/2026-01-01-x.md", "docs/handoff/done/x.md",
     "docs/handoff/archive/x.md", "docs/handoff/proposed/x.md", "docs/archive/charter-v0.1.md",
     "memory/notes/x.md", "logs/ledger/2026-01.jsonl", "docs/rules.md", "kgme/x.py"],
)  # fmt: skip
def test_history_and_the_page_itself_are_never_searched(path: str) -> None:
    assert rows(path, OLD) == [] and rows(path, handoff("open")) == []


def test_a_handoff_is_searched_only_while_it_is_open() -> None:
    assert len(rows("docs/handoff/x.md", handoff("open"))) == 1
    assert rows("docs/handoff/x.md", handoff("done")) == []
    assert len(rows("docs/handoff/x.md", OLD)) == 1, "one that cannot be read is searched"
    assert len(rows("docs/handoff/track/x.md", handoff("open"))) == 1


def test_wording_wrapped_over_lines_is_found_at_its_first_line() -> None:
    assert rows("kgme.toml", "a = 1\n# send nothing\n#   through ACME\n") == [
        "kgme.toml:2: stale-rule: data.acme: replaced wording: nothing # through ACME"
    ]


def test_every_hit_of_every_pattern_is_listed_in_order() -> None:
    text = "acme is out\nfine\nnothing through acme, acme is out\n"
    found = rows("CLAUDE.md", text, RULE, Replaced("data.acme", "acme is (out|shut)"))
    assert [row.split(":")[1] for row in found] == ["1", "3", "3"]
    assert check_stale_rules([("CLAUDE.md", text)], []) == []


@pytest.mark.parametrize("pattern", ["", "abc", "(open", "a|b|", ".*.*", "tick`ed", "two\nrows"])
def test_a_pattern_that_cannot_be_searched_for_is_refused(pattern: str) -> None:
    assert pattern_problem(pattern)


@pytest.mark.parametrize(
    "pattern",
    ["work ?on", "work *on", "work +on", "work {0,1}on", "work {2}on", "work[ -]on", "work [oi]n",
     "wor[kd] on", "work[^ ]on", "work[] ]on"],
)  # fmt: skip
def test_a_quantifier_or_a_class_that_touches_a_space_is_refused(pattern: str) -> None:
    assert "space" in pattern_problem(pattern)


@pytest.mark.parametrize(
    "pattern,said",
    [(r'nous\S? (is out|= "none")', "Nous is out"),
     (r"provider but Anthropic|content (goes through it|through Nous)|work (runs )?on (the )?"
      ".anthropic.", "work on 'anthropic'"),
     (r"work \[on\] it", "work [on] it"), ("limit = {none}", "limit = {none}"),
     ("(work )?on call", "on call"), ("wor[kd]s on", "words on")],
)  # fmt: skip
def test_a_pattern_whose_spaces_stand_alone_still_matches(pattern: str, said: str) -> None:
    assert pattern_problem(pattern) == ""
    assert rows("CLAUDE.md", said, Replaced("data.acme", pattern))


def test_a_plain_phrase_and_an_expression_are_patterns() -> None:
    assert pattern_problem("nothing through acme") == ""
    assert pattern_problem('acme = "(none|diff)"') == ""


def test_only_text_an_agent_reads_is_booted() -> None:
    assert is_booted("skills/a/references/notes.md")
    assert not is_booted("skills/a/scripts/run.py") and not is_booted("skills/a/logo.png")
