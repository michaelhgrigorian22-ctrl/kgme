"""The oracle for HANDOFF-0079 §5's report (task report).

Purpose: the report is checked against the code as it landed and against the handoff, so it
cannot drift from either: the tool lists equal `CODE_TOOLS` and `PLAIN_TOOLS`, every alias has
a `file:line`, every red run is a `N failed` line or an owned command, every live fact is a
measured value with its source or an `owner:` and a backticked command, the key rule stays
unverified until a measured result is recorded, Michou's part keeps the handoff's steps verbatim
and opens with the plan's step 0, and the gated follow-up names its gate and Outputs.
Inputs: `docs/audit/handoff-0079-desktop-fence.md`, the handoff (open or done), and
`kgme.hermes_fence_policy`.
Outputs: pytest assertions.
Side effects: none.
"""

import re
from pathlib import Path

import pytest

from kgme import hermes_fence_policy as policy

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs/audit/handoff-0079-desktop-fence.md"
HANDOFF_NAME = "2026-11-27-desktop-fence-build.md"
HANDOFF_DIRS = ("docs/handoff", "docs/handoff/done")
FILE_LINE = re.compile(r"[\w./~-]+\.\w+:\d+")
BACKTICKED = re.compile(r"`[^`]+`")
OWNED = re.compile(r"owner:\s*\w+")
MEASURED = re.compile(r"measured:.+source:", re.S)
FAILED = re.compile(r"\b\d+ failed\b")
MS = r"\d+(?:\.\d+)?\s*ms"


def read_report() -> str:
    """Effect: the report's text."""
    return REPORT.read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    """The body of `## heading` (up to the next `## `)."""
    match = re.search(rf"^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"no section '## {heading}'"
    return match.group(1)


def rows(body: str) -> list[str]:
    """The table rows of a section, header and rule excluded."""
    lines = [line for line in body.splitlines() if line.startswith("|")]
    return [line for line in lines[2:] if not re.match(r"^\|[\s|:-]+\|$", line)]


def backticked_names(line: str) -> list[str]:
    """Pure: the backticked names on a line, in order."""
    return [name.strip("`") for name in BACKTICKED.findall(line)]


def owned_or_measured(row: str) -> bool:
    """Pure: a row records a measured value with its source, or an owner and a command."""
    return bool(MEASURED.search(row)) or bool(OWNED.search(row) and BACKTICKED.search(row))


def read_handoff() -> str:
    """Effect: the handoff's text, open or done."""
    for folder in HANDOFF_DIRS:
        path = ROOT / folder / HANDOFF_NAME
        if path.exists():
            return path.read_text(encoding="utf-8")
    pytest.fail(f"{HANDOFF_NAME} is in neither {HANDOFF_DIRS}")


@pytest.mark.blocking
def test_frontmatter_names_the_handoff_and_an_audit_id() -> None:
    head = read_report().split("---", 2)[1]
    assert re.search(r"^id: AUDIT-\d{4}$", head, re.M)
    assert re.search(r"^handoff: HANDOFF-0079$", head, re.M)
    assert re.search(r"^type: report$", head, re.M)


@pytest.mark.blocking
def test_the_lists_equal_the_code() -> None:
    body = section(read_report(), "The lists as they landed")
    code = next(line for line in body.splitlines() if line.startswith("- `CODE_TOOLS`"))
    plain = next(line for line in body.splitlines() if line.startswith("- `PLAIN_TOOLS`"))
    assert backticked_names(code.split(":", 1)[1]) == list(policy.CODE_TOOLS)
    assert backticked_names(plain.split(":", 1)[1]) == list(policy.PLAIN_TOOLS)


@pytest.mark.blocking
def test_every_alias_has_a_file_line() -> None:
    table = rows(section(read_report(), "The lists as they landed"))
    for sent, target in policy.ALIASES.items():
        found = [row for row in table if f"`{sent}`" in row and f"`{target}`" in row]
        assert found, sent
        assert FILE_LINE.search(found[0]), sent
    strip = [row for row in table if "`mcp__" in row]
    assert strip and all(FILE_LINE.search(row) for row in strip)


@pytest.mark.blocking
def test_red_runs_are_failed_lines_or_owned_commands() -> None:
    table = rows(section(read_report(), "Red runs"))
    assert table
    for row in table:
        assert FAILED.search(row) or (OWNED.search(row) and BACKTICKED.search(row)), row
    assert any(FAILED.search(row) for row in table), "no red run was measured"


@pytest.mark.blocking
def test_latency_is_p50_and_p95_in_ms_over_20_calls_or_owned() -> None:
    body = section(read_report(), "Live facts")
    row = next(row for row in rows(body) if "latency" in row.lower())
    measured = re.search(rf"p50 {MS}", row) and re.search(rf"p95 {MS}", row)
    if measured:
        assert "20 calls" in row and MEASURED.search(row)
    else:
        assert OWNED.search(row) and BACKTICKED.search(row)
        assert "p50" in row and "p95" in row and "range(20)" in row


@pytest.mark.blocking
def test_every_live_fact_is_measured_or_owned() -> None:
    table = rows(section(read_report(), "Live facts"))
    names = " ".join(table).lower()
    for fact in ("timeout", "cron", "kanban", "latency", "key rule"):
        assert fact in names, fact
    for row in table:
        assert owned_or_measured(row), row


@pytest.mark.blocking
def test_the_controls_are_labelled_with_what_a_broken_lookup_does() -> None:
    text = read_report()
    for label in ("Outside-regime allowed control", "Changed-directory check"):
        lines = [line for line in text.splitlines() if label in line]
        assert lines, label
        assert any("None" in line and "fails" in line for line in lines), label


@pytest.mark.blocking
def test_the_key_rule_stays_unverified_until_measured() -> None:
    text = read_report()
    steps = [row for row in rows(section(text, "Live facts")) if "key rule" in row.lower()]
    assert len(steps) >= 4
    if not all(MEASURED.search(row) for row in steps):
        assert re.search(r"^\*\*Key rule status: unverified", text, re.M)


@pytest.mark.blocking
def test_the_excerpt_slot_is_optional() -> None:
    # The slot exists; an empty slot fails nothing.
    assert "### Source excerpt (optional, supplied by Michou)" in read_report()


@pytest.mark.blocking
def test_upgrade_wrapper_comes_before_the_first_install() -> None:
    text = read_report()
    step0 = next(
        i for i, line in enumerate(text.splitlines())
        if "kgme fence upgrade-wrapper" in line and "owner: michou" in line
    )  # fmt: skip
    first_install = next(
        i for i, line in enumerate(text.splitlines()) if "kgme fence install" in line
    )
    assert step0 < first_install
    line = text.splitlines()[step0]
    assert "added by the plan" in line and "kgme-fence.paths" in line and "status" in line


@pytest.mark.blocking
def test_michous_steps_are_verbatim() -> None:
    part = section(read_handoff(), "Michou's part (after the code lands on `main`)")
    lines = [line for line in part.splitlines() if line.strip()]
    assert any("Keep the script and its paths file" in line for line in lines)
    mine = section(read_report(), "Michou's part")
    for line in lines:
        assert line in mine, line


@pytest.mark.blocking
def test_the_follow_up_names_its_gate_and_outputs() -> None:
    body = section(read_report(), "Gated follow-up")
    assert "TERMINAL_CWD" in body and "`BASE_TIERS`" in body and '`"terminal"`' in body
    gate = next(line for line in body.splitlines() if line.startswith("- **Gate.**"))
    assert "cron" in gate and "kanban" in gate
    outputs = next(line for line in body.splitlines() if line.startswith("- **Outputs.**"))
    assert "`kgme/hermes_plugin/__init__.py`" in outputs
    assert "`tests/test_hermes_plugin.py`" in outputs


@pytest.mark.blocking
def test_the_residuals_are_listed() -> None:
    body = section(read_report(), "Residuals").lower()
    for residual in ("without the plugin", "acp", "no_agent", "skill_manage", "run time",
                     "safe worker", "latency"):  # fmt: skip
        assert residual in body, residual
