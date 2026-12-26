---
id: AUDIT-0443
type: report
status: final
handoff: HANDOFF-0157:line
author: codex
source: inferred
sources: ["HANDOFF-0157:line", "staged diff sha256 b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065"]
tier: 2
created: 2026-12-25T18:51:20-08:00
period: 2026-12-25
review_cycle: 3
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0157:line, cycle 3

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | The `Makefile` change is in the patch, one line and nothing else. The line matches `CHECK_LINE` in `tests/test_smoke.py`, the report's quote and the line in AUDIT-0410 (`docs/audit/2026-12-25-a-shorter-gate.md:60`). | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | The report says runs 2 and 3 are pending and are the conductor's. Run 1 carries its seconds and load, with their source and the limit on what the builder could check. | None in this diff. Acceptance item 2 stays the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322 | The expected tallies now come from serial pytest's last line. The deselected `agents` test is asserted separately, and the collected count is checked against the runner's header. | None. |
| F4 | advisory | tests/test_gate_run.py:1 | The file is 438 lines, against ADR-015's guide of about 300. Left open by the conductor's ruling. | At the weekly review, move the check-line and gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper is now `run_check_line`, following the effects naming rule. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | The report records that a test, a helper name and the report changed after run 1, while the `Makefile` and runner did not. So run 1 was not on the same tree that runs 2 and 3 will see, as acceptance item 1 requires. Run 1's own test tally is also not quoted, so "the same number of tests each time" has no run 1 figure. | The conductor either counts the gate on the final tree as the first of three, or records why run 1 still counts. Either way, quote each run's tally line in the gate notes. |
| F7 | cosmetic | docs/audit/2026-12-25-check-line-switch.md:8 | The report names AUDIT-0435 as the source of run 1 and of the later edits, but `sources:` does not list it. | Add `"AUDIT-0435"` to `sources:`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | The `Makefile` change is in the patch, one line and nothing else. The line matches `CHECK_LINE` in `tests/test_smoke.py`, the report's quote and the line in AUDIT-0410 (`docs/audit/2026-12-25-a-shorter-gate.md:60`). | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | The report says runs 2 and 3 are pending and are the conductor's. Run 1 carries its seconds and load, with their source and the limit on what the builder could check. | None in this diff. Acceptance item 2 stays the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322 | The expected tallies now come from serial pytest's last line. The deselected `agents` test is asserted separately, and the collected count is checked against the runner's header. | None. |
| F4 | advisory | tests/test_gate_run.py:1 | The file is 438 lines, against ADR-015's guide of about 300. Left open by the conductor's ruling. | At the weekly review, move the check-line and gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper is now `run_check_line`, following the effects naming rule. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | The report records that a test, a helper name and the report changed after run 1, while the `Makefile` and runner did not. So run 1 was not on the same tree that runs 2 and 3 will see, as acceptance item 1 requires. Run 1's own test tally is also not quoted, so "the same number of tests each time" has no run 1 figure. | The conductor either counts the gate on the final tree as the first of three, or records why run 1 still counts. Either way, quote each run's tally line in the gate notes. |
| F7 | cosmetic | docs/audit/2026-12-25-check-line-switch.md:8 | The report names AUDIT-0435 as the source of run 1 and of the later edits, but `sources:` does not list it. | Add `"AUDIT-0435"` to `sources:`. |

## Verdict
PASS

## Notes
- **Patch reviewed:** sha256 prefix `b33f841068247c5b`, as recorded in the `.sha` file. I did not recompute it.
- **Nothing was run.** The red-before and green-after result, the 2,371 collected count and run 1's 534 seconds are the builder's or the ledger's statements. AUDIT-0435 is not in this worktree's `docs/audit/`, so I did not check run 1 against it.
- **Test coverage, by reading:**
  - The line's arguments reach the runner with and without `--scope`.
  - A failing fixture test makes `gate_run.main` return 1, the same as serial pytest.
  - `agents` and `test_design_*` tests are left out.
  - The smoke test pins the `Makefile` line exactly.
  - The 7 new cases match the report's count, and each depends on the new line, so they would fail on the old one.
- **One limit of the fixture runs:** the `diff`-scope cases use a fixture directory with no git repository, so they fall back to the full suite. They show that the flag is accepted, not that it narrows anything. Narrowing is the runner's own behaviour, which this task does not change.
- **Acceptance item 1** is still open: it needs live runs 2 and 3, which the report states plainly. It is not a defect in this task's diff.
- **Docstrings:** I did not ask for any. The AUDIT-0425 notes record that ADR-034 strikes ADR-015's docstring clauses; I did not open ADR-034 itself.
