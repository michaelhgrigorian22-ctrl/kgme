---
id: AUDIT-0479
type: report
status: final
handoff: HANDOFF-0168:text
author: codex
source: inferred
sources: ["HANDOFF-0168:text", "staged diff sha256 39e9c9212be0f5729add076ed8582efe24a4d5680b3563704a8560d0650c34ce"]
tier: 2
created: 2026-12-26T00:44:38-08:00
period: 2026-12-26
review_cycle: 3
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0168:text, cycle 3

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `39e9c9212be0f5729add076ed8582efe24a4d5680b3563704a8560d0650c34ce`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222; docs/audit/2026-12-25-nous-writes-code.md:38 | The hard-link half is closed as asked. After the `fstat`, `open_plain` stats the name through the folder descriptor without following links (line 179). It requires `samestat` with the open descriptor, a regular file and `st_nlink == 1` in that one result, and it refuses a name that is gone. The check runs before the `yield`, so before any read in `read_file` and before the `ftruncate` in `write_file`. An outside inode can pass only if its sole name is inside the export, which needs an unlink or rename outside the export; the Seatbelt profile denies both. `test_a_hard_link_taken_away_before_the_check_reaches_nothing_outside` takes the link away at the `fstat`, for a read and a write, leaving nothing or a plain file. Read against the code, each of the four cases raises a `ValueError` matching "link" and leaves the outside file as it was. The report's line 38 now holds for this case. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-403; docs/audit/2026-12-25-nous-writes-code.md:46 | Both files are still over the ADR-015 limit of about 300 lines. The report states both counts (392 and 403) and the seam for a split. No new module was in the task's Outputs. | The conductor records both in `docs/DEBT.md` and splits the edit form into its own module in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The report states that the command output is cut, with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:45 | Declined and stated as a limit; the reason still holds. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285 | `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) still touch disk without a `read_*` name. `check_model` matches the committed `nous_review.check_model`. | Rename both when `nous_review.check_model` is renamed. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:41-42, 47 | The two standing gaps (the acceptance run can read unfenced folders such as `~/Documents`, and `kgme land` does not know which model a lane used) are still only in the report, which asks the conductor to add them to `docs/DEBT.md`. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:55 | "How to check it" gives the task's acceptance command with its three files. | None. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222; docs/audit/2026-12-25-nous-writes-code.md:38 | The hard-link half is closed as asked. After the `fstat`, `open_plain` stats the name through the folder descriptor without following links (line 179). It requires `samestat` with the open descriptor, a regular file and `st_nlink == 1` in that one result, and it refuses a name that is gone. The check runs before the `yield`, so before any read in `read_file` and before the `ftruncate` in `write_file`. An outside inode can pass only if its sole name is inside the export, which needs an unlink or rename outside the export; the Seatbelt profile denies both. `test_a_hard_link_taken_away_before_the_check_reaches_nothing_outside` takes the link away at the `fstat`, for a read and a write, leaving nothing or a plain file. Read against the code, each of the four cases raises a `ValueError` matching "link" and leaves the outside file as it was. The report's line 38 now holds for this case. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-403; docs/audit/2026-12-25-nous-writes-code.md:46 | Both files are still over the ADR-015 limit of about 300 lines. The report states both counts (392 and 403) and the seam for a split. No new module was in the task's Outputs. | The conductor records both in `docs/DEBT.md` and splits the edit form into its own module in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The report states that the command output is cut, with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:45 | Declined and stated as a limit; the reason still holds. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285 | `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) still touch disk without a `read_*` name. `check_model` matches the committed `nous_review.check_model`. | Rename both when `nous_review.check_model` is renamed. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:41-42, 47 | The two standing gaps (the acceptance run can read unfenced folders such as `~/Documents`, and `kgme land` does not know which model a lane used) are still only in the report, which asks the conductor to add them to `docs/DEBT.md`. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:55 | "How to check it" gives the task's acceptance command with its three files. | None. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **What was reviewed:** `logs/scratch/review-handoff-0168-text.patch`, sha256 prefix `39e9c9212be0f572` as the `.sha` file beside it records. I could not recompute the hash; the sandbox is read-only.
- **Nothing was run.** Every judgement, F1's closure included, is reasoned from the code and the tests as written. The builder's red-before and green-after claims for the four hard-link cases are consistent with the code: without the stat by name, the `fstat` after the unlink shows one link and the read returns the outside content.
- **What F1's closure rests on:** the sandbox profile denying unlink and rename outside its writable roots. The `(deny file-write*)` default in `build_red_profile` provides that. If a later change widens the writable roots to a folder holding files worth protecting, the single-link check stops being enough for files there.
- **Acceptance items:**
  - Each bullet under the handoff's "Tests, red first" has a test in the diff.
  - The eight sandbox cases in `tests/test_nous_worker.py` and one in `tests/test_worker_lane.py` cannot run in the builder's nested sandbox; the report says they passed in the gate of cycle 1.
  - No real Nous model has run. The report says so in its first paragraph, and acceptance item 2 is the conductor's to judge at integration.
- **ADR-015 checks on the new code:** no comment or docstring, no TODO, no `shell=True`, subprocesses as argument lists, and no new dependency.
- **For the weekly pile, not a finding:** `open_plain` says "was a link that is gone" for any name that vanishes between the open and the stat, whatever it was. The refusal is right; the wording assumes the cause.
