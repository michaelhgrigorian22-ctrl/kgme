---
id: AUDIT-0425
type: report
status: final
handoff: HANDOFF-0145:gate
author: codex
source: inferred
sources: ["HANDOFF-0145:gate", "staged diff sha256 e60dd6f9c99a72f82bd2e7b47ea2fead9f0537913d297d70fbf228998c6105aa"]
tier: 2
created: 2026-12-25T15:52:18-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0145:gate, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `e60dd6f9c99a72f82bd2e7b47ea2fead9f0537913d297d70fbf228998c6105aa`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | `kgme/gate.py:218`, `kgme/gate.py:231`, `kgme/gate.py:238` | Verified. A narrow gate's note now ends ` scope=documents seconds=N`, which `land.green_before` (`kgme/land.py:169-183`) does not refuse. `gate.full_gate` and `gate.last_seconds` skip any note with `check=` or `scope=`. `test_a_pass_after_a_documents_gate_can_land` and `test_the_gate_note_carries_its_seconds_and_a_narrow_gate_is_never_reused` cover both sides. Landing (`kgme/land_io.py:208`) and the trial (`kgme/crew_io.py:466`) strip `GATE_SCOPE`, so both still run the whole suite. | None. |
| F2 | advisory | `kgme/crew_io.py:842`, `docs/audit/2026-12-25-a-shorter-gate.md:95` | The report now states the gap: a stop at width 2 or more closes the other loops as ended or halted, class blocking, and the resume reads the workspace record. That is the half of the fix the finding allowed. It is still read from the code, with no real `run_loop` test, as the report says. | Test one stop at width 2 with a real `run_loop` in a follow-up. |
| F3 | advisory, resolved | `kgme/gate_run.py:50`, `kgme/gate_run.py:175` | Verified. Each worker polls its parent pid every second and kills its own group once the runner is gone. `test_a_stopped_run_leaves_no_worker` runs with SIGTERM and SIGKILL. | None. |
| F4 | advisory, resolved | `kgme/gate.py:238` | Verified. `last_seconds` requires ` gate green ` and no narrow token. `test_a_red_gate_is_no_measure_of_the_check` covers it. | None. |
| F5 | advisory, resolved | `kgme/crew.py:38` | Verified. `room_wait_minutes` defaults to 60, equal to the window, so a gate written before the wait began is stale by the last poll. The test pins only the two defaults; a config that sets the window above the wait brings the old behaviour back, and the report tells the reader to keep it at least as long. | None. |
| F6 | advisory, resolved | `kgme/crew_io.py:1020` | Verified. The stop is `class_="blocking"`, its line says "wait exhausted", and `test_with_memory_under_the_limit_no_task_starts_and_the_reason_is_printed` asserts both. | None. |
| F7 | advisory, resolved | `tests/test_gate_run.py:142` | Verified. The hung-test timeout is 20 s. | None. |
| F8 | advisory | `kgme/gate_run.py:41`, `kgme/gate_run.py:330`, `kgme/crew_io.py:1298`, `kgme/crew.py:461` | Unchanged in code, and now named in the report's Gaps with the sizes. `gate_run.py` grew from 314 to 330 lines and still holds the plugin, the runner and the module-level `RECORD`. The Outputs name no file for a split and `docs/DEBT.md` is outside them, so the disposition holds for this task. | A follow-up handoff that names the plugin's module and lists the sizes in `docs/DEBT.md`. |
| F9 | cosmetic, resolved | `kgme/gate_run.py:147`, `kgme/crew_io.py:793`, `kgme/crew_io.py:842` | Verified. `run_worker_kill`, `run_admission` and `run_builds_stop` carry the prefix, and the hooks and `supervise` are typed. `Any` on the hooks is acceptable given the toolbox lint. | None. |
| F10 | cosmetic, resolved | `docs/audit/2026-12-25-a-shorter-gate.md:46` | Verified against the table. 1,057/442 is 2.4 and 1,315/291 is 4.5; 9.6 minutes over those is 4.0 and 2.1. The report says the slow end sits on the target. | None. |
| F11 | advisory | `kgme/gate_run.py:314`, `docs/audit/2026-12-25-a-shorter-gate.md:44` | No test drives `gate_run.main` with the check line's own arguments, and the report says `python -m kgme.gate_run` was never started as a command. The test covers `gate.pytest_args` only. So the `argparse` remainder after `--`, with and without `--scope`, and the doubled `-q` are unproven for the exact line the conductor is to paste. Read from the code, the line parses. | Add a test that calls `main`'s parser with the line's arguments for both scopes, or treat the conductor's first run as that proof and say so in the report. |
| F12 | advisory | `kgme/crew_io.py:852-856`, `kgme/crew_io.py:823` | Two edges of the width path. First, the stop kills only builders whose group is already in the workspace record, so a builder started in the instant before the stop survives it. The kills also run one after another, with up to 10 s grace each, before the 30 s join starts. Second, `run_builds` raises the first build's error and drops the others with no ledger event. | Re-read the records after the join and kill what appeared. Write the other errors to the ledger or attach them to the one raised. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | `kgme/gate.py:218`, `kgme/gate.py:231`, `kgme/gate.py:238` | Verified. A narrow gate's note now ends ` scope=documents seconds=N`, which `land.green_before` (`kgme/land.py:169-183`) does not refuse. `gate.full_gate` and `gate.last_seconds` skip any note with `check=` or `scope=`. `test_a_pass_after_a_documents_gate_can_land` and `test_the_gate_note_carries_its_seconds_and_a_narrow_gate_is_never_reused` cover both sides. Landing (`kgme/land_io.py:208`) and the trial (`kgme/crew_io.py:466`) strip `GATE_SCOPE`, so both still run the whole suite. | None. |
| F2 | advisory | `kgme/crew_io.py:842`, `docs/audit/2026-12-25-a-shorter-gate.md:95` | The report now states the gap: a stop at width 2 or more closes the other loops as ended or halted, class blocking, and the resume reads the workspace record. That is the half of the fix the finding allowed. It is still read from the code, with no real `run_loop` test, as the report says. | Test one stop at width 2 with a real `run_loop` in a follow-up. |
| F3 | advisory, resolved | `kgme/gate_run.py:50`, `kgme/gate_run.py:175` | Verified. Each worker polls its parent pid every second and kills its own group once the runner is gone. `test_a_stopped_run_leaves_no_worker` runs with SIGTERM and SIGKILL. | None. |
| F4 | advisory, resolved | `kgme/gate.py:238` | Verified. `last_seconds` requires ` gate green ` and no narrow token. `test_a_red_gate_is_no_measure_of_the_check` covers it. | None. |
| F5 | advisory, resolved | `kgme/crew.py:38` | Verified. `room_wait_minutes` defaults to 60, equal to the window, so a gate written before the wait began is stale by the last poll. The test pins only the two defaults; a config that sets the window above the wait brings the old behaviour back, and the report tells the reader to keep it at least as long. | None. |
| F6 | advisory, resolved | `kgme/crew_io.py:1020` | Verified. The stop is `class_="blocking"`, its line says "wait exhausted", and `test_with_memory_under_the_limit_no_task_starts_and_the_reason_is_printed` asserts both. | None. |
| F7 | advisory, resolved | `tests/test_gate_run.py:142` | Verified. The hung-test timeout is 20 s. | None. |
| F8 | advisory | `kgme/gate_run.py:41`, `kgme/gate_run.py:330`, `kgme/crew_io.py:1298`, `kgme/crew.py:461` | Unchanged in code, and now named in the report's Gaps with the sizes. `gate_run.py` grew from 314 to 330 lines and still holds the plugin, the runner and the module-level `RECORD`. The Outputs name no file for a split and `docs/DEBT.md` is outside them, so the disposition holds for this task. | A follow-up handoff that names the plugin's module and lists the sizes in `docs/DEBT.md`. |
| F9 | cosmetic, resolved | `kgme/gate_run.py:147`, `kgme/crew_io.py:793`, `kgme/crew_io.py:842` | Verified. `run_worker_kill`, `run_admission` and `run_builds_stop` carry the prefix, and the hooks and `supervise` are typed. `Any` on the hooks is acceptable given the toolbox lint. | None. |
| F10 | cosmetic, resolved | `docs/audit/2026-12-25-a-shorter-gate.md:46` | Verified against the table. 1,057/442 is 2.4 and 1,315/291 is 4.5; 9.6 minutes over those is 4.0 and 2.1. The report says the slow end sits on the target. | None. |
| F11 | advisory | `kgme/gate_run.py:314`, `docs/audit/2026-12-25-a-shorter-gate.md:44` | No test drives `gate_run.main` with the check line's own arguments, and the report says `python -m kgme.gate_run` was never started as a command. The test covers `gate.pytest_args` only. So the `argparse` remainder after `--`, with and without `--scope`, and the doubled `-q` are unproven for the exact line the conductor is to paste. Read from the code, the line parses. | Add a test that calls `main`'s parser with the line's arguments for both scopes, or treat the conductor's first run as that proof and say so in the report. |
| F12 | advisory | `kgme/crew_io.py:852-856`, `kgme/crew_io.py:823` | Two edges of the width path. First, the stop kills only builders whose group is already in the workspace record, so a builder started in the instant before the stop survives it. The kills also run one after another, with up to 10 s grace each, before the 30 s join starts. Second, `run_builds` raises the first build's error and drops the others with no ledger event. | Re-read the records after the join and kill what appeared. Write the other errors to the ledger or attach them to the one raised. |

## Verdict

PASS

## Notes

- **Reviewed sha256 prefix:** `e60dd6f9c99a72f8`, matching the `.sha` file beside the patch.
- **Nothing was run.** The sandbox is read-only, so every verification above is read from the patch and from committed code. The acceptance check's red-before and green-after is the builder's statement.
- **The handoff is not where the prompt says.** It sits at `docs/handoff/2026-12-23-room-for-more-teams.md` with `status: open`, not under `done/`. I read that copy.
- **No docstrings is correct here.** `gate.py` and `gate_run.py` carry none, and neither do the new functions in `crew_io.py`. ADR-034 (accepted) strikes ADR-015's docstring clauses and tells reviewers not to ask for them, so I raised nothing. The review prompt's own wording still asks for docstrings and is out of date against ADR-034.
- **Pending by the conductor's ruling,** and left to the integration review:
  - item 1 of the handoff;
  - the three quiet-machine runs before and after (Acceptance 2);
  - the one-to-four-gates run and the ceiling it proposes (item 6);
  - item 3, which depends on the quiet timings.
- **Evidence limits the report states itself:**
  - the 128 sandbox failures have not been seen passing side by side;
  - the check line and config keys are not in this diff, because the `Makefile` and `kgme.toml` are outside the Outputs;
  - both width limits default to off.
- **Report arithmetic checked:** the table's totals (1,799, 1,844, 1,847, 1,852), the added-test counts (45, 48, 53), the 165 s of deadline waits and the file sizes (330, 461, 1,298) all agree with the tree.
- **Scope choice errs toward the full suite.** It reads `git status`, so a workspace with nothing uncommitted and any non-document file both run everything.
