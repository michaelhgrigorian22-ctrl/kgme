import pytest

from kgme.checks import acceptance
from kgme.checks.acceptance import Result
from kgme.checks.change import Finding


def said(findings: list[Finding]) -> list[str]:
    return [f.text for f in findings]


HANDOFF = """# A handoff

## Acceptance test
1. `make check` passes.
2. `kgme land` twice exits 3, and `kgme status` prints `PASS`.
3. One real landing goes through from his go. (judge: conductor)

## Decisions
- `git push` passes.
"""
GREEN = [
    Result(1, "make check", 0),
    Result(2, "kgme land", 3),
    Result(2, "kgme status", 0, "HANDOFF-9001 PASS\n"),
]


def section(*lines: str) -> str:
    return "\n".join(["## Acceptance test", *lines, ""])


def closed(handoff: str, results: list[Result]) -> list[str]:
    return said(acceptance.check_close(handoff, results))


@pytest.mark.blocking
def test_the_lines_carry_their_commands_expectations_and_judge() -> None:
    lines = acceptance.parse_acceptance(HANDOFF)
    assert [line.number for line in lines] == [1, 2, 3]
    assert [[c.text for c in line.commands] for line in lines] == [
        ["make check"],
        ["kgme land", "kgme status"],
        [],
    ]
    assert [(c.exit, c.prints) for c in lines[1].commands] == [(3, None), (0, "PASS")]
    assert [line.judge for line in lines] == [None, None, "conductor"]


@pytest.mark.blocking
def test_a_close_with_every_line_green_or_judged_passes() -> None:
    assert acceptance.check_close(HANDOFF, GREEN) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "results, expected",
    [
        (GREEN[1:], "`make check` has no result"),
        ([Result(1, "make check", 2), *GREEN[1:]], "`make check` exited 2, expected 0"),
        ([Result(1, "make check", None), *GREEN[1:]], "`make check` did not finish"),
        ([GREEN[0], Result(2, "kgme land", 0), GREEN[2]], "`kgme land` exited 0, expected 3"),
        ([*GREEN[:2], Result(2, "kgme status", 0, "BLOCK")], "`kgme status` did not print `PASS`"),
        ([*GREEN, Result(1, "make check", 1)], "`make check` exited 1, expected 0"),
        ([*GREEN[1:], Result(3, "make check", 0)], "`make check` has no result"),
        ([*GREEN, Result(3, "one landing", 1)], "its judge recorded a failure"),
    ],
)
def test_a_close_is_refused_for_a_missing_or_failed_result(
    results: list[Result], expected: str
) -> None:
    assert closed(HANDOFF, results) == [expected]


@pytest.mark.blocking
@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize(
    "line, expected",
    [
        ("1. The report quotes both cases.", acceptance.NO_JUDGE),
        ("1. The report quotes `kgme/land.py`.", acceptance.NO_JUDGE),
        ("1. A cold reader follows it. (judge: )", acceptance.NO_JUDGE),
        ("1. `kgme status` shows the last three merges.", acceptance.NO_EXPECTATION),
        ("1. `make check | tail` passes.", "`make check | tail` needs a shell"),
        ("1. `make 'check` passes.", "`make 'check` cannot be split: No closing quotation"),
        ("1. `` passes.", acceptance.NO_JUDGE),
    ],
)
def test_a_line_code_cannot_decide_and_nobody_judges_is_refused(line: str, expected: str) -> None:
    assert expected in closed(section(line), [])


@pytest.mark.blocking
@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize("handoff", ["", "# A handoff\n", section(), section("```", "", "```")])
def test_a_handoff_with_no_acceptance_line_is_refused(handoff: str) -> None:
    assert closed(handoff, []) == [acceptance.NO_LINES]


@pytest.mark.blocking
def test_a_line_runs_over_its_nested_and_wrapped_text() -> None:
    text = section("1. Both pass:", "   - `make check`", "   - `uv run", "     pytest`", "", "Rest")
    first, second = acceptance.parse_acceptance(text)
    assert [(c.text, c.expected) for c in first.commands] == [
        ("make check", True),
        ("uv run pytest", True),
    ]
    assert (second.text, second.commands) == ("Rest", ())


@pytest.mark.blocking
def test_a_heading_inside_a_fence_does_not_end_the_section() -> None:
    text = section("```", "## not a heading", "```", "1. `make check` passes.")
    assert [c.text for line in acceptance.parse_acceptance(text) for c in line.commands] == [
        "make check"
    ]


@pytest.mark.blocking
def test_every_acceptance_section_counts() -> None:
    text = section("1. `make check` passes.") + section("1. `git status` passes.")
    assert closed(text, [Result(1, "make check", 0)]) == ["`git status` has no result"]
