---
id: AUDIT-0442
type: report
status: final
handoff: HANDOFF-0157:line
author: codex
source: inferred
sources: ["HANDOFF-0157:line", "staged diff sha256 b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065"]
tier: 2
created: 2026-12-25T18:43:22-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0157:line, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | The `Makefile` hunk is now in the staged patch (first hunk, one line changed, nothing else in the file). The committed line matches `CHECK_LINE` in `tests/test_smoke.py` and the line the report quotes, character for character. | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | The report now says in its lead and under Gates that runs 2 and 3 are pending, are the conductor's, and are read in the gate notes of `HANDOFF-0157:line`. It scopes `status: final` to the change. Run 1 carries its seconds (534) and its load (about 6 to 9), with the source and the caveat that the builder could not read the ledger. | None in this diff. Acceptance item 2 stays the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322-326 | `wanted` now comes from the last line of `serial.stdout`, less `deselected` and `warning`. The one deselected `agents` test is asserted on its own at line 323, and the collected count is checked against the runner's `; N tests, ` line. | None. |
| F4 | advisory | tests/test_gate_run.py:1 | The file is 438 lines, against ADR-015's guide of about 300. `kgme/gate_run.py` is untouched at 330. Left open by the conductor's ruling. | At the weekly review, move the check-line tests and the gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper is now `run_check_line`, at its definition and both call sites. No docstring is asked for, per ADR-034. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | Acceptance item 1 asks for three passes "on the same tree". The report states that one test, one helper name and the report itself changed after run 1, so run 1 ran on a different tree from the one runs 2 and 3 will see. The report also gives the collected count (2,371) but not run 1's own tally, so "the same number of tests each time" has no run 1 figure to compare with. | The conductor either counts this cycle's gate on the final tree as the first of three, or records in the gate notes that the post-run-1 change left the `Makefile`, the runner and the test count untouched. Either way, quote each run's tally line. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | The `Makefile` hunk is now in the staged patch (first hunk, one line changed, nothing else in the file). The committed line matches `CHECK_LINE` in `tests/test_smoke.py` and the line the report quotes, character for character. | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | The report now says in its lead and under Gates that runs 2 and 3 are pending, are the conductor's, and are read in the gate notes of `HANDOFF-0157:line`. It scopes `status: final` to the change. Run 1 carries its seconds (534) and its load (about 6 to 9), with the source and the caveat that the builder could not read the ledger. | None in this diff. Acceptance item 2 stays the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322-326 | `wanted` now comes from the last line of `serial.stdout`, less `deselected` and `warning`. The one deselected `agents` test is asserted on its own at line 323, and the collected count is checked against the runner's `; N tests, ` line. | None. |
| F4 | advisory | tests/test_gate_run.py:1 | The file is 438 lines, against ADR-015's guide of about 300. `kgme/gate_run.py` is untouched at 330. Left open by the conductor's ruling. | At the weekly review, move the check-line tests and the gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper is now `run_check_line`, at its definition and both call sites. No docstring is asked for, per ADR-034. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | Acceptance item 1 asks for three passes "on the same tree". The report states that one test, one helper name and the report itself changed after run 1, so run 1 ran on a different tree from the one runs 2 and 3 will see. The report also gives the collected count (2,371) but not run 1's own tally, so "the same number of tests each time" has no run 1 figure to compare with. | The conductor either counts this cycle's gate on the final tree as the first of three, or records in the gate notes that the post-run-1 change left the `Makefile`, the runner and the test count untouched. Either way, quote each run's tally line. |

## Verdict
PASS

## Notes
- **Reviewed:** `logs/scratch/review-handoff-0157-line.patch`, sha256 prefix `b33f841068247c5b`, which matches the `.sha` file beside it. Nothing was run; the sandbox is read-only, so the red-before and green-after of the task's check rests on the report and the gate, not on this review.
- **Scope of the diff:** four files, all inside the task's Outputs. `kgme/gate.py` and `kgme/gate_run.py` are named there but unchanged, which is consistent with What item 1.
- **What items against the diff:**
  - Item 1 holds: only the pytest line of `check` changed, and the old line is kept in the report.
  - Item 2 holds: `run_check_line` takes the arguments from `make -n check`, with and without `GATE_SCOPE`, and feeds them to `gate_run.main`.
  - Item 3 has no case: the alone list is unchanged, and the report says no test has failed only side by side.
- **Red-first tests against the diff:**
  - Arguments parse and reach pytest as given: `test_the_check_line_reaches_the_runner_as_it_was_given`, two cases.
  - A failing fixture test exits non-zero: the `red` cases of `test_the_check_line_runs_what_the_serial_line_ran_and_is_red_on_a_failure`.
  - Same number collected: on the fixture suite by the `; N tests, ` assertion against the serial count; on the real tree only by the report's 2,371 for old, new and `GATE_SCOPE=diff`, which is stated live evidence.
- **Read for traps and found none:**
  - `make -n check` does not execute the `@test` line or `uv sync`, so the helper has no side effect beyond spawning `make`.
  - The helper drops `MAKEFLAGS`, `MFLAGS`, `MAKELEVEL` and `GATE_SCOPE`, so it is stable when run inside `make check` itself.
  - `gate.pytest_args` strips a leading `--` and `pytest`, so both shapes argparse may hand over are covered.
  - The `diff` case runs in a temporary folder that is not a git repository, so `read_changed` returns nothing and the scope is the whole suite, which the count assertion needs.
- **ADR-015:** subprocesses are argument lists, with no `shell=True`, no TODO and no new dependency. New code has no comments or docstrings, which ADR-034 requires. The only standing item is file length (F4).
- **Acceptance 1:** two of three runs are pending by the conductor's ruling. That is not a defect of this diff; F6 only notes what the conductor will want when closing it.
