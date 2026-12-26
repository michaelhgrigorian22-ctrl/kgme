---
id: AUDIT-0488
type: report
status: final
handoff: HANDOFF-0170:refuse
author: codex
source: inferred
sources: ["HANDOFF-0170:refuse", "staged diff sha256 379a60f7c4b426d6be3600b8efce2f20f80f0724956494d7ca7f977370722496"]
tier: 2
created: 2026-12-26T03:02:41-08:00
period: 2026-12-26
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0170:refuse, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `379a60f7c4b426d6be3600b8efce2f20f80f0724956494d7ca7f977370722496`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_run.py:180 | The refusal returns 3 without a `halt:` note or any ledger event, so the crew callers record `state.reason` instead of the real reason. On a first cycle that is "no cycle recorded"; on a resumed unit with earlier cycles it would be "converging" (kgme/crew_io.py:303-304, 721-722). The reason is on stdout only. The report discloses this and names `kgme/crew_io.py` as outside the Outputs. | In a follow-up handoff, have `run_plan_loop` and `run_codex_cycle` check `review.is_open_weight(reviewer)` and record `NEVER_REVIEWS` as the stop reason. |
| F2 | advisory | kgme/review.py:33 | With the start boundary removed, a closed name whose letter run ends in a family name is now refused. The report names `delphi-2`; `mini[-_.\s]*max` would also catch a `gemini-max` spelling. This is what What item 2 asks for and it fails closed. | For the weekly review: keep a short list of closed names in the not-caught test as new vendor names appear. |
| F3 | advisory | kgme/crew_io.py:695-712 | On the Codex task route the refusal comes after one builder run, `make check` and a `gate:` note, because the guard sits in `run_cycle`. The handoff asks only that `run_cycle` refuses before it sends, writes a cycle or starts a process, and it does. | In a follow-up, refuse an open-weight reviewer at crew dispatch, before any builder starts. |
| F4 | advisory | tests/test_checks_wired.py:21, tests/test_nous_route.py:303 | Two test files outside the task's Outputs are edited. The edits are stub names only, with no assertion changed. They are forced: both tests pass those names into `run_cycle`, which now returns 3 first. `tests/` is always writable for a task (`loop_outputs.ALWAYS`), and the report lists both edits. | None needed; noted so the integration review expects them. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_run.py:180 | The refusal returns 3 without a `halt:` note or any ledger event, so the crew callers record `state.reason` instead of the real reason. On a first cycle that is "no cycle recorded"; on a resumed unit with earlier cycles it would be "converging" (kgme/crew_io.py:303-304, 721-722). The reason is on stdout only. The report discloses this and names `kgme/crew_io.py` as outside the Outputs. | In a follow-up handoff, have `run_plan_loop` and `run_codex_cycle` check `review.is_open_weight(reviewer)` and record `NEVER_REVIEWS` as the stop reason. |
| F2 | advisory | kgme/review.py:33 | With the start boundary removed, a closed name whose letter run ends in a family name is now refused. The report names `delphi-2`; `mini[-_.\s]*max` would also catch a `gemini-max` spelling. This is what What item 2 asks for and it fails closed. | For the weekly review: keep a short list of closed names in the not-caught test as new vendor names appear. |
| F3 | advisory | kgme/crew_io.py:695-712 | On the Codex task route the refusal comes after one builder run, `make check` and a `gate:` note, because the guard sits in `run_cycle`. The handoff asks only that `run_cycle` refuses before it sends, writes a cycle or starts a process, and it does. | In a follow-up, refuse an open-weight reviewer at crew dispatch, before any builder starts. |
| F4 | advisory | tests/test_checks_wired.py:21, tests/test_nous_route.py:303 | Two test files outside the task's Outputs are edited. The edits are stub names only, with no assertion changed. They are forced: both tests pass those names into `run_cycle`, which now returns 3 first. `tests/` is always writable for a task (`loop_outputs.ALWAYS`), and the report lists both edits. | None needed; noted so the integration review expects them. |

## Verdict

PASS

## Notes

I reviewed sha256 prefix `379a60f7c4b426d6`, which matches the `.sha` file. I ran nothing: the sandbox is read-only, so the red-before and green-after claims (34 red first) are the report's, checked here by reading only.

- **What item 1 (the refusal):** the guard is the first statement of `run_cycle`, ahead of the handoff lookup, the ledger read, the dry-run branch, every write and the reviewer start. The printed reason is the same text as `kgme review`. All three crew callers (crew_io.py:284, 712, 1260) and the CLI go through it, and `kgme review trial` does not, so it still takes these models.
- **Return code 3:** I traced the report's reasoning and it holds. The plan loop breaks on 3, `run_codex_cycle` returns "halted" on 3 but "again" on 2, and the integration review returns non-zero and removes its worktree in `finally`.
- **What item 2 (joined names):** `codellama`, `deephermes`, `chatglm` and `codeqwen1.5` now match. I checked the five closed names by hand against the new pattern, with and without `nous:`, and none matches. The existing closed names in tests/test_land_two.py:399-403 (`acme/philosopher-2`, `acme/dolphin-3`) still do not match, because the end boundary is unchanged.
- **Other tests:** no remaining test passes an open-weight name into `run_cycle`. `second()` in test_land_two.py writes ledger events directly, and test_nous_review.py calls `nous_review.review`.
- **Tests, red first:** both handoff items have tests in tests/test_review_open_weight.py: the three units, dry and real, with the stub never started, no file written and no ledger event; and the joined and closed names. The file carries the `blocking` class marker.
- **ADR-015:**
  - The new test file is 162 lines, with no comments or docstrings beyond `# fmt: skip` directives.
  - There is no TODO, no `shell=True`, no new dependency and no new effect function.
  - `kgme/review_run.py` (680 lines) and `kgme/review.py` (411) were already over the 300-line guide; this diff adds three lines net.
- **Report:** the arbiters (`run_arbiters`) start `[models] arbiters` without this check. The report says so and leaves it, since the handoff names `run_cycle` only and arbiters give no PASS.
