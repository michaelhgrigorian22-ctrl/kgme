---
id: AUDIT-0474
type: report
status: final
handoff: HANDOFF-0166:fix
author: codex
source: inferred
sources: ["HANDOFF-0166:fix", "staged diff sha256 1964fda65256bda98d6788a251ea17b0ec600a66ff39ce72fdf25e37387671a9"]
tier: 2
created: 2026-12-25T23:42:47-08:00
period: 2026-12-25
review_cycle: 5
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0166:fix, cycle 5

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `1964fda65256bda98d6788a251ea17b0ec600a66ff39ce72fdf25e37387671a9`. Verdict **PASS**: blocking 0, transient 1, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | kgme/checks/before_review.py:16 | Verified again in this diff. `ADVISORY` is `(situations.CHECK,)`, so a new comment or docstring refuses. A moved one still warns, because `mark_moved` (`kgme/checks/comments.py:53`) sets its class to advisory and `check_changes` sends any non-blocking finding to the warnings. The `# why` case sits in `test_four_checks_refuse` and expects `REFUSED` with no reviewer started. Both toy builders plant the seed as code (`SEED = 1`, plus `BUILD = {n}`), and the no-seed output is byte-identical to before. The two fixture files are outside the Outputs; I accept the conductor's allowance as stated in the dispositions. | None. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:45 | Unchanged. The report records the conductor's judgement that the `95e77b4` docstring is not a false alarm, so acceptance item 2 counts zero. The thirty-merge count still rests on uncommitted scratch files (report line 59), so the diff cannot reproduce it. | Weekly review: consider keeping the count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | Unchanged. The last-event pattern on the shared ledger is named in the report (line 54) and not edited, because the file is outside the Outputs. `docs/DEBT.md` has no entry for it. Handoff item 3 asks that "any other test with the same pattern gets the same fix". | Record it in `docs/DEBT.md` or a follow-up handoff before the handoff is marked done. |
| F4 | advisory, resolved | kgme/checks/comments.py:62 | Resolved in cycle 2; the code is unchanged. | None. |
| F5 | advisory | kgme/crew_io.py:284 | Unchanged. `crew_io.py` is over 1,200 lines against ADR-015's ~300; this diff adds about ten. | Weekly review: split along the plan loop, builds and integration seams. |
| F6 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:66 | Resolved in cycle 2. | None. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:28 | Resolved in cycle 3. | None. |
| F8 | transient | (no file) | The sandbox is read-only, so I ran neither the task's acceptance check nor `make check`. The verdict rests on reading the diff and the code it touches. | The loop's gate runs them. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | kgme/checks/before_review.py:16 | Verified again in this diff. `ADVISORY` is `(situations.CHECK,)`, so a new comment or docstring refuses. A moved one still warns, because `mark_moved` (`kgme/checks/comments.py:53`) sets its class to advisory and `check_changes` sends any non-blocking finding to the warnings. The `# why` case sits in `test_four_checks_refuse` and expects `REFUSED` with no reviewer started. Both toy builders plant the seed as code (`SEED = 1`, plus `BUILD = {n}`), and the no-seed output is byte-identical to before. The two fixture files are outside the Outputs; I accept the conductor's allowance as stated in the dispositions. | None. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:45 | Unchanged. The report records the conductor's judgement that the `95e77b4` docstring is not a false alarm, so acceptance item 2 counts zero. The thirty-merge count still rests on uncommitted scratch files (report line 59), so the diff cannot reproduce it. | Weekly review: consider keeping the count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | Unchanged. The last-event pattern on the shared ledger is named in the report (line 54) and not edited, because the file is outside the Outputs. `docs/DEBT.md` has no entry for it. Handoff item 3 asks that "any other test with the same pattern gets the same fix". | Record it in `docs/DEBT.md` or a follow-up handoff before the handoff is marked done. |
| F4 | advisory, resolved | kgme/checks/comments.py:62 | Resolved in cycle 2; the code is unchanged. | None. |
| F5 | advisory | kgme/crew_io.py:284 | Unchanged. `crew_io.py` is over 1,200 lines against ADR-015's ~300; this diff adds about ten. | Weekly review: split along the plan loop, builds and integration seams. |
| F6 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:66 | Resolved in cycle 2. | None. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:28 | Resolved in cycle 3. | None. |
| F8 | transient | (no file) | The sandbox is read-only, so I ran neither the task's acceptance check nor `make check`. The verdict rests on reading the diff and the code it touches. | The loop's gate runs them. |

## Verdict

PASS

## Notes

I reviewed the patch with sha256 prefix `1964fda65256bda9`, which matches `logs/scratch/review-handoff-0166-fix.sha`. No new finding this cycle.

How the diff meets the handoff's four items, from reading the code:

- **Item 1, the comment check refuses.**
  - `mark_moved` pays a new comment or docstring only against the same words removed elsewhere in the diff, counted once each, with comments and strings kept apart.
  - Vendored and `docs/`/`memory/` paths pay for nothing.
  - `tests/test_checks_moved.py` covers the handoff's three red-first cases: new is refused, moved is warned, moved with a changed word is refused.
  - `test_a_moved_docstring_warns_and_the_reviewer_starts` covers the wired path.
- **Item 2, a plan is not a patch.**
  - `run_cycle` takes `is_plan`, and only `run_plan_loop` passes it.
  - A diff under a `:plan` name is still checked (`test_a_diff_is_checked_whatever_its_unit_or_its_text_looks_like`).
  - A refused integration diff calls `write_checks_gate`, writes no green gate and starts no reviewer (`kgme/crew_io.py:1205`).
  - `test_an_integration_diff_the_checks_refuse_leaves_its_note` asserts the `scope=checks` note is the only event.
- **Item 3, the approval test.** It now appends another run's approval after its own and counts its own key.
- **Item 4, the interrupt test.**
  - The cause is a real fault, not timing: a `RuntimeError` whose `__context__` is the `KeyboardInterrupt`.
  - `run_builds` treats only that error as the interrupt; any other `RuntimeError` still passes through.
  - The old test is unchanged, and two new tests cover both sides.

ADR-015 and ADR-034: the new code has no comment or docstring beyond `# fmt: skip` tool lines, no TODO, no `shell=True` outside a test's planted string, and no new dependency. Subprocess calls are argument lists.

The integration check reads blobs by the abbreviated ids of a plain `git diff`. An ambiguous id would surface as a loud refusal ("the diff could not be read"), not a silent pass.

Acceptance item 1 (`make check`) falls to the loop's gate. Item 2 rests on the conductor's stated judgement and the report's table.
