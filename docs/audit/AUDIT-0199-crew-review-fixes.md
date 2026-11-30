---
id: AUDIT-0199
type: report
status: final
handoff: HANDOFF-0103
author: claude-code
source: inferred
sources: ["HANDOFF-0103", "AUDIT-0195"]
tier: 2
created: 2026-11-30T11:10:00-08:00
period: 2026-11-30
---

# HANDOFF-0103: two crew fixes that stopped HANDOFF-0080

Built attended at the `loose` level, in the workspace `~/Projects/KGME/work/handoff-0103-fixes` on branch `crew/HANDOFF-0103/fixes`, from `cace528`. `created:` is approximate to about ten minutes: this level has no clock command, so the time comes from the test ledger's last timestamp seen in the session (10:41) plus the work since.

## The id
The handoff says "the next free AUDIT id when the task starts". The committed audits stop at AUDIT-0186, and the handoff cites AUDIT-0192 to AUDIT-0194 in the main checkout, which this level cannot read. Cycle 1 of this handoff's review took AUDIT-0195, and each later cycle takes the next id from the main checkout's `docs/audit/`, which cannot see this file until it merges. So this report takes AUDIT-0199, leaving 0196 to 0198 for review cycles. If a fourth cycle runs before the merge, renumber this report.

## What changed
1. **The BLOCK carries its findings** (`kgme/review_run.py`). After the verdict line, a BLOCK prints the audit's Findings section, the same text `write_findings` puts in the bundle, stripped of surrounding blank lines and otherwise unchanged. A PASS still prints one line. A halt still prints its packet after the table. The `run_cycle` docstring says so (cycle 1 F2).
2. **The builder is told** (`kgme/adapters/claude.py`, `skills/kgme-builder/SKILL.md` step 4). The request no longer says the output is one line. It says the audit is outside the workspace, so a BLOCK line is followed by its findings table, the one to fix and to answer in the dispositions. The skill says the same and tells the builder not to try to read the audit.
3. **Integration diffs from the merge base** (`kgme/crew_io.py`). The integration patch and `state["diff"]` are now `git diff <merge-base main head> head`, not `git diff <main> head`. Nothing else about integration changed. Whether the head still merges onto a moved `main` stays the approval's question.

## Tests, red first
- `tests/test_review_run.py::test_a_block_prints_its_findings_table_and_a_pass_prints_one_line`: a BLOCK cycle's stdout is the verdict line followed by every line of the audit's Findings table (six rows); a PASS cycle's stdout is exactly one line.
- `tests/test_crew_integration_diff.py` (new; `test_crew_run.py` is already 534 lines). A toy crew runs to `awaiting approval`, and `main` gains a commit touching `logs/ledger/2026-11.jsonl` while task a builds. The patch given to the integration review and the screen's changed paths do not contain that path. With no trunk movement, the patch equals today's two-dot diff.
- `tests/test_adapters.py::test_the_claude_request_says_a_block_carries_its_findings_table`: the request no longer says "its output is one line" and names the findings table and the dispositions.

The new tests write their streams under `tmp_path`. The existing review and crew tests write the main checkout's `logs/ledger-test/`, which this level's sandbox refuses, so they cannot run here.

**Red, before the change:**
```
FAILED tests/test_review_run.py::test_a_block_prints_its_findings_table_and_a_pass_prints_one_line
FAILED tests/test_crew_integration_diff.py::test_a_trunk_commit_during_the_run_is_not_in_the_integration_diff
FAILED tests/test_adapters.py::test_the_claude_request_says_a_block_carries_its_findings_table
3 failed, 1 passed in 4.20s
```
Each failed for its own reason. The review test got `[]` after the verdict line. The crew test's patch held `diff --git a/logs/ledger/2026-11.jsonl ... deleted file mode 100644`, which is AUDIT-0194 F1 reproduced. The adapter request still held "its output is one line". The no-movement test passed red and green, as it should, since it guards today's behaviour.

**Green, after the change:**
```
tests/test_review_run.py::test_a_block_prints_its_findings_table_and_a_pass_prints_one_line
tests/test_crew_integration_diff.py (both)
tests/test_adapters.py::test_the_claude_request_says_a_block_carries_its_findings_table
tests/test_adapters.py::test_the_claude_adapter_launches_loose_with_the_task
tests/test_adapters.py::test_every_command_the_claude_line_names_matches_the_committed_loose_rules
6 passed in 4.30s
```

## make check
Run in the sandbox, `make check` passed `ruff check`, `ruff format --check` and `kgme lint`. It went red in pytest with 87 failed and 76 errors, all from the sandbox: the network is denied (`tests/test_server.py` cannot bind), the main checkout's test ledger cannot be written (`PermissionError` on `logs/ledger-test/`), and `ps` is refused. The gate's `make check` runs outside the sandbox in `kgme review`, and the review's verdict is the record of it. Acceptance item 1, `make check` on `main`, is checked again after the merge.

## The review
Cycle 1 (AUDIT-0195) blocked on F1, the missing report (this file), and raised F2 (cosmetic), the stale docstring, which is fixed. The cycle reproduced bug 1 live. The main checkout runs the unpatched `kgme review`, so the BLOCK came back as one line naming an audit this level cannot read. The table was read from the cycle-2 dry run's prompt (`kgme review --dry-run --dispositions ...`), which quotes the previous cycle's findings. The verdicts of later cycles are in the ledger.

## Pending: the live check
Acceptance item 3 is **pending**. The next crew run whose task review blocks should show the findings table in the builder's transcript, `builder-0.jsonl` under that run's folder in `logs/scratch/loop/`. It needs this change merged to `main`, because the builder's review runs the main checkout's code.

## Reversibility
Revert the commit(s) on `crew/HANDOFF-0103/fixes`.
