---
id: AUDIT-0457
type: report
status: final
handoff: HANDOFF-0158:wired
author: codex
source: inferred
sources: ["HANDOFF-0158:wired", "staged diff sha256 b48d96c7e2f34fc7647fc5caa568538d08340c0ed19d0c050af7eb24447e59ee"]
tier: 2
created: 2026-12-25T21:21:57-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1, F2]
---

# Review of HANDOFF-0158:wired, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `b48d96c7e2f34fc7647fc5caa568538d08340c0ed19d0c050af7eb24447e59ee`. Verdict **BLOCK**: blocking 2, transient 0, cosmetic 1, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | What item 1 says checks 2, 4, 6, 7 and 8 run and "a finding prints its file, line and reason, and no reviewer starts". `ADVISORY = (comments.CHECK, situations.CHECK)` makes checks 7 and 8 warn only, so a diff that adds a comment or an uncovered situation still reaches the reviewer. `test_the_two_checks_with_false_alarms_warn_and_the_reviewer_starts` pins this. ADR-034 §6 also says the gate refuses an added comment. The report gives the reasons (32 of 33 and at least 3 of 25 false alarms; toy crews outside Outputs go red). The dispositions carry a conductor ruling for items 4 to 7 only, none for this. | Either make 7 and 8 refuse as item 1 says, or record a conductor ruling that downgrades them and cite it in the dispositions and the report. |
| F2 | blocking | kgme/checks/change.py:108 | `class_of` marks a finding on a line the diff did not touch as advisory, and `check_changes` (before_review.py:44) then never refuses it. Such a finding only survives `new_spots` when no matching one existed before, so it is always caused by the diff and never one of the 238 old calls item 2 protects. Deleting the line that reads an exit code, or the intent beside an outcome, now passes checks 2 and 6 with a stdout warning the reviewer never sees. `test_a_call_broken_by_a_deleted_line_is_warned_about_and_not_refused` pins it. Part one already left old findings alone through the `held` counter. Item 2's first sentence can be read literally in the builder's favour, so the arbiter may rule. | Drop `class_of` so these findings refuse as before this diff, or get a ruling that item 2 means line-touch only. |
| F3 | advisory | kgme/commands/review.py:168 | A refusal from `kgme review` or `run_cycle` writes no ledger event, so repeated refusals leave no trace and no halt measure. ADR-015 says every failure is a ledger event. Only the Codex route is bounded. | Consider one note per refusal, outside the cycle count. |
| F4 | advisory | kgme/crew_io.py:697 | The Codex refusal is recorded as a red `gate:` note through `write_gate(name, 1, "N failed", ...)`. The check-finding count and the `make check` failing count then share one series in the halt measure, and the note reads as a red `make check`. | Give the refusal its own key or summary word. |
| F5 | advisory | kgme/checks/patch.py:91 | The pure parser (`parse_patch`, `parse_section`, `parse_batch`) and the git subprocess (`read_blobs`, `read_changes`) share one module. ADR-015 wants effects quarantined from logic. | Move the two `read_*` functions to an effects module. |
| F6 | advisory | tests/test_checks_wired.py:1 | The new file is 371 lines, over ADR-015's limit of about 300. | Split the patch-parsing tests into their own file. |
| F7 | cosmetic | kgme/crew_io.py:1286 | `check-plan` parses and resolves the same plan text twice, once for the warnings and once for `check_plan`. | Bind the resolved tasks once. |
| F8 | advisory | docs/audit/2026-12-25-checks-wired-in.md:90 | The report lists `test_loop.py`, `test_loop_codex.py` and `test_crew_cost.py` as red in the sandbox, says only the first two files in the list were red before the change, and says `test_crew_plan.py` and `test_merge_gate.py` were not run. The evidence that this diff did not turn them red is the review's own gate, not the report. | State the gate result for those five files in the report once known. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | What item 1 says checks 2, 4, 6, 7 and 8 run and "a finding prints its file, line and reason, and no reviewer starts". `ADVISORY = (comments.CHECK, situations.CHECK)` makes checks 7 and 8 warn only, so a diff that adds a comment or an uncovered situation still reaches the reviewer. `test_the_two_checks_with_false_alarms_warn_and_the_reviewer_starts` pins this. ADR-034 §6 also says the gate refuses an added comment. The report gives the reasons (32 of 33 and at least 3 of 25 false alarms; toy crews outside Outputs go red). The dispositions carry a conductor ruling for items 4 to 7 only, none for this. | Either make 7 and 8 refuse as item 1 says, or record a conductor ruling that downgrades them and cite it in the dispositions and the report. |
| F2 | blocking | kgme/checks/change.py:108 | `class_of` marks a finding on a line the diff did not touch as advisory, and `check_changes` (before_review.py:44) then never refuses it. Such a finding only survives `new_spots` when no matching one existed before, so it is always caused by the diff and never one of the 238 old calls item 2 protects. Deleting the line that reads an exit code, or the intent beside an outcome, now passes checks 2 and 6 with a stdout warning the reviewer never sees. `test_a_call_broken_by_a_deleted_line_is_warned_about_and_not_refused` pins it. Part one already left old findings alone through the `held` counter. Item 2's first sentence can be read literally in the builder's favour, so the arbiter may rule. | Drop `class_of` so these findings refuse as before this diff, or get a ruling that item 2 means line-touch only. |
| F3 | advisory | kgme/commands/review.py:168 | A refusal from `kgme review` or `run_cycle` writes no ledger event, so repeated refusals leave no trace and no halt measure. ADR-015 says every failure is a ledger event. Only the Codex route is bounded. | Consider one note per refusal, outside the cycle count. |
| F4 | advisory | kgme/crew_io.py:697 | The Codex refusal is recorded as a red `gate:` note through `write_gate(name, 1, "N failed", ...)`. The check-finding count and the `make check` failing count then share one series in the halt measure, and the note reads as a red `make check`. | Give the refusal its own key or summary word. |
| F5 | advisory | kgme/checks/patch.py:91 | The pure parser (`parse_patch`, `parse_section`, `parse_batch`) and the git subprocess (`read_blobs`, `read_changes`) share one module. ADR-015 wants effects quarantined from logic. | Move the two `read_*` functions to an effects module. |
| F6 | advisory | tests/test_checks_wired.py:1 | The new file is 371 lines, over ADR-015's limit of about 300. | Split the patch-parsing tests into their own file. |
| F7 | cosmetic | kgme/crew_io.py:1286 | `check-plan` parses and resolves the same plan text twice, once for the warnings and once for `check_plan`. | Bind the resolved tasks once. |
| F8 | advisory | docs/audit/2026-12-25-checks-wired-in.md:90 | The report lists `test_loop.py`, `test_loop_codex.py` and `test_crew_cost.py` as red in the sandbox, says only the first two files in the list were red before the change, and says `test_crew_plan.py` and `test_merge_gate.py` were not run. The evidence that this diff did not turn them red is the review's own gate, not the report. | State the gate result for those five files in the report once known. |

## Verdict
BLOCK, 2 blocking findings open (F1, F2).

## Notes
- I reviewed sha256 prefix `b48d96c7e2f34fc7`. I ran no tests; the sandbox is read-only, so everything here comes from reading the patch and the staged tree.
- I could not read the crew plan, so "what it builds: (see the plan)" was judged from the handoff's What items 1, 2, 3, 8, 9 and 10. If the plan or a ruling already settles F1 or F2, the arbiter can downgrade either on that evidence.
- Items 4 to 7 are absent, as the disposition says (HANDOFF-0164), and I did not raise them.
- Items 3, 8, 9 and 10 are built and tested as the handoff asks.
- The handoff's listed tests that belong to this task each have a test: `shell=True` refused with no reviewer started on all three routes, a crashing check refuses and names itself, an old unsafe call is left alone, a plan finding is printed and the crew goes on, and a `kgme/gate.py` branch with one PASS is refused by `kgme land`.
- The patch reader refuses what it cannot parse: merge diffs, missing or ambiguous blob ids, and unexpected path prefixes are refused, not read as clean.
- No comment, docstring, TODO or `shell=True` is added. The one new subprocess takes an argument list with a timeout and `check=True`. No dependency is added.
- All touched files are in the task's Outputs.
