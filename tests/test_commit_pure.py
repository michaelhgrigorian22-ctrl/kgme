import pytest

from kgme import commit

pytestmark = pytest.mark.blocking


def test_the_allowlist_is_the_conductors_paths_minus_the_top_of_handoff() -> None:
    for allowed in ("docs/STATUS.md", "docs/adr/ADR-099-x.md", "docs/readers/x.md",
                    "docs/handoff/proposed/x.md"):  # fmt: skip
        assert commit.allowed(allowed), allowed
    for refused in ("docs/handoff/x.md", "docs/handoff/done/x.md", "docs/adr", "docs/adr/",
                    "/docs/adr/x.md", "docs/adr/../../kgme/x.py", "docs/STATUS.md/x",
                    "logs/ledger/2026-11.jsonl", "memory/notes/x.md", "CLAUDE.md"):  # fmt: skip
        assert not commit.allowed(refused), refused


def test_the_scans_read_only_added_lines() -> None:
    hidden = "hidden" + chr(0x200B)
    diff = f"--- a/x\n+++ b/x\n@@ -1 +1 @@\n-{hidden}\n+clean\n"
    assert commit.check_scans(diff) == []
    assert commit.check_scans(diff.replace("+clean", "+" + hidden))[0].startswith("(d)")


def test_the_scans_read_lines_beginning_with_plus_after_the_hunk_header() -> None:
    hidden = "x" + chr(0x200B)
    tracked = f"diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+++ {hidden}\n"
    assert commit.check_scans(tracked)[0].startswith("(d)")
    assert commit.check_scans(commit.untracked_diff("x", f"++ {hidden}\n"))[0].startswith("(d)")


def test_the_scans_split_lines_on_newline_only() -> None:
    hidden = "x" + chr(0x200B)
    diff = f"diff --git a/x b/x\n@@ -1 +1 @@\n+a{chr(0x2028)}{hidden}\n"
    assert commit.check_scans(diff)[0].startswith("(d)")
    assert commit.line_breaks("a\r\nb\n") == ()
    assert commit.line_breaks(f"a\rb{chr(0x2028)}") == ("U+000D", "U+2028")


def test_a_path_spelled_unlike_its_name_in_the_repository_blocks_on_b() -> None:
    tracked = {"docs/adr/ADR-001.md"}
    assert commit.respelled("docs/adr/adr-001.md", tracked) == "docs/adr/ADR-001.md"
    assert commit.respelled("docs/adr/ADR-001.md", tracked) is None
    assert commit.respelled("docs/adr/new.md", tracked) is None
    entry = commit.Entry("docs/adr/adr-001.md", False, True, False, True, {}, {}, None,
                         "docs/adr/ADR-001.md")  # fmt: skip
    assert commit.check_pathspec((entry,), False)[0].startswith("(b)")


def adr_entry(committed: dict | None, working: dict | None) -> commit.Entry:
    return commit.Entry("docs/adr/ADR-099-x.md", committed is not None, working is not None,
                        False, True, committed or {}, working or {}, None)  # fmt: skip


@pytest.mark.parametrize(("committed", "working"), [
    ({"status": "superseded"}, {"status": "superseded"}),
    ({"status": "accepted"}, {"status": "proposed"}),
    ({}, {"status": "proposed"}),
    ({"status": "proposed"}, {"status": "accepted"}),
    (None, {"status": "superseded"}),
    (None, {}),
    ({"status": "superseded"}, None),
])  # fmt: skip
def test_an_adr_side_that_does_not_read_proposed_blocks_on_e(committed, working) -> None:
    failed = commit.check_approved((adr_entry(committed, working),))
    assert failed and all(line.startswith("(e)") for line in failed), failed


@pytest.mark.parametrize(("committed", "working"), [
    ({"status": "proposed"}, {"status": "proposed"}),
    (None, {"status": "proposed"}),
    ({"status": "proposed"}, None),
])  # fmt: skip
def test_an_adr_whose_every_side_reads_proposed_passes_e(committed, working) -> None:
    assert commit.check_approved((adr_entry(committed, working),)) == []


def test_the_committed_text_holds_the_line_boundary_rule_on_d() -> None:
    entry = commit.Entry("docs/readers/x.md", True, True, False, True, {}, {}, None,
                         committed_breaks=("U+000D",))  # fmt: skip
    failed = commit.check_breaks((entry,))
    assert failed and failed[0].startswith("(d)") and "U+000D" in failed[0]


@pytest.mark.parametrize(("landed", "shown"), [
    (None, ""),
    ({"commit": "abc1234", "pushed": True}, " abc1234, pushed yes"),
    ({"commit": "abc1234", "pushed": None}, " abc1234, pushed unknown"),
    ({"commit": None, "pushed": False}, " with its sha unread, pushed not yet"),
])  # fmt: skip
def test_a_landing_reads_its_sha_and_push_or_says_they_are_unread(landed, shown) -> None:
    assert commit.landing(landed) == shown


def test_the_short_outcome_names_the_sha_and_stays_fixed() -> None:
    assert commit.short_summary("commit", "abc1234") == (
        "kgme commit commit: the full outcome was refused; landed abc1234"
    )
    assert commit.short_summary("check", None) == "kgme commit check: the full outcome was refused"
