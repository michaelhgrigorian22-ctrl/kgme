---
id: AUDIT-0489
type: report
status: final
handoff: HANDOFF-0170:refuse
author: codex
source: inferred
sources: ["HANDOFF-0170:refuse", "staged diff sha256 379a60f7c4b426d6be3600b8efce2f20f80f0724956494d7ca7f977370722496"]
tier: 2
created: 2026-12-26T03:13:03-08:00
period: 2026-12-26
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0170:refuse, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `379a60f7c4b426d6be3600b8efce2f20f80f0724956494d7ca7f977370722496`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_run.py:180 | Still open. The refusal returns 3 without a `halt:` note or ledger event, so the crew callers record `state.reason` instead of the real reason (kgme/crew_io.py:303-304, 721-722). On a first cycle that reads "no cycle recorded"; a resumed unit with earlier cycles could record a stale reason. The report discloses the first-cycle case and that `kgme/crew_io.py` is outside the Outputs. | In a follow-up handoff, have `run_plan_loop` and `run_codex_cycle` check `review.is_open_weight(reviewer)` and record `NEVER_REVIEWS` as the stop reason. |
| F2 | advisory | kgme/review.py:33 | With the start boundary removed, a closed name whose letter run ends in a family name is now refused, for example `delphi-2`. `mini[-_.\s]*max` would also catch a `gemini-max` spelling. What item 2 asks for this, and it fails closed. | For the weekly review: add new closed vendor names to the not-caught test as they appear. |
| F3 | advisory | kgme/crew_io.py:695-712 | On the Codex task route the refusal comes after one builder run, `make check` and a `gate:` note, because the guard sits in `run_cycle`. The handoff asks only that `run_cycle` refuses before it sends, writes a cycle or starts a process, and it does. | In a follow-up, refuse an open-weight reviewer at crew dispatch, before any builder starts. |
| F4 | advisory | tests/test_checks_wired.py:21, tests/test_nous_route.py:303 | Two test files outside the task's Outputs are edited. The edits change stub names only, with no assertion changed. They are needed because both tests pass those names into `run_cycle`, which now returns 3 first. The report lists both edits. | None needed; noted so the integration review expects them. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_run.py:180 | Still open. The refusal returns 3 without a `halt:` note or ledger event, so the crew callers record `state.reason` instead of the real reason (kgme/crew_io.py:303-304, 721-722). On a first cycle that reads "no cycle recorded"; a resumed unit with earlier cycles could record a stale reason. The report discloses the first-cycle case and that `kgme/crew_io.py` is outside the Outputs. | In a follow-up handoff, have `run_plan_loop` and `run_codex_cycle` check `review.is_open_weight(reviewer)` and record `NEVER_REVIEWS` as the stop reason. |
| F2 | advisory | kgme/review.py:33 | With the start boundary removed, a closed name whose letter run ends in a family name is now refused, for example `delphi-2`. `mini[-_.\s]*max` would also catch a `gemini-max` spelling. What item 2 asks for this, and it fails closed. | For the weekly review: add new closed vendor names to the not-caught test as they appear. |
| F3 | advisory | kgme/crew_io.py:695-712 | On the Codex task route the refusal comes after one builder run, `make check` and a `gate:` note, because the guard sits in `run_cycle`. The handoff asks only that `run_cycle` refuses before it sends, writes a cycle or starts a process, and it does. | In a follow-up, refuse an open-weight reviewer at crew dispatch, before any builder starts. |
| F4 | advisory | tests/test_checks_wired.py:21, tests/test_nous_route.py:303 | Two test files outside the task's Outputs are edited. The edits change stub names only, with no assertion changed. They are needed because both tests pass those names into `run_cycle`, which now returns 3 first. The report lists both edits. | None needed; noted so the integration review expects them. |

## Verdict
PASS

## Notes
- **Reviewed diff:** sha256 prefix `379a60f7c4b426d6`, as recorded in the `.sha` file beside the patch. I did not recompute the hash.
- **What item 1:** the guard is the first statement of `run_cycle`, ahead of the handoff read, the ledger read, any write and any process. The tests cover the plan, task and integration units, dry and real, plus the three crew routes, and assert that no stub reviewer starts and no cycle is recorded.
- **What item 2:** the joined names and the five closed names, with and without `nous:`, are tested. I checked the existing closed list in `tests/test_land_two.py:399-403` by reading it against the new pattern, and none of those names is caught.
- **Acceptance (`make check`):** this is live gate evidence and the report does not state its result. I saw no `gate:HANDOFF-0170:refuse` line in this worktree's ledger, and I ran neither pytest nor `make check` (read-only tooling limit).
- **Arbiters:** `run_arbiters` can still start an open-weight model named in `[models] arbiters`. The report discloses this, and under the conductor's ruling it is a follow-up outside this handoff's text, so I have not raised it as a new finding.
- **ADR-015 and ADR-034:** the new code has no comment, docstring, TODO or shell string, and no new dependency. `kgme/review_run.py` was already well over 300 lines (679 now), and this diff adds three.
