---
id: AUDIT-0467
type: report
status: final
handoff: HANDOFF-0166:fix
author: codex
source: inferred
sources: ["HANDOFF-0166:fix", "staged diff sha256 6eb293e783b0c10140fabec8f1bf286c028f141f926644773c916488a8b5814b"]
tier: 2
created: 2026-12-25T22:47:52-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0166:fix, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `6eb293e783b0c10140fabec8f1bf286c028f141f926644773c916488a8b5814b`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | Unchanged and disputed. `comments.CHECK` is still in `ADVISORY`, so `check_changes` sends every no-comment finding to warnings and the reviewer starts. What item 1 ("Then the check leaves `ADVISORY`") and the first red-first test ("A diff that adds a new comment: refused") are not met end to end. `tests/test_checks_wired.py:147` still asserts the opposite for `# why`. The builder's facts hold: `tests/fixtures/loop/builder_stub.py:120,130,133,143` and `tests/fixtures/loop/fake_codex.py:40` plant the seed as a comment, both are outside the Outputs, and no change inside the Outputs closes this. I keep the class because this task carries the handoff's whole Outputs and its headline item is undelivered. I could not check the task text the builder quotes ("finish the others and say which is left"), because the plan is not in this tree. | To the arbiter pair, as review-loop.md sets for a disputed blocking finding. My recommendation: rule it outside this task's mandate and downgrade it here, so items 2, 3 and 4 land. HANDOFF-0166 is then not closed as done on item 1 until an addendum adds the two fixture files and applies the report's three steps in one change. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:53 | Unchanged. Acceptance item 2 is answered with a would-refuse count (1 merge, 1 finding, `95e77b4`) from scratch files that were not committed, so the diff cannot reproduce it. | The conductor judges item 2 once the check refuses. Consider keeping the thirty-merge count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | Unchanged. The same last-event pattern on the shared ledger is named in the report and not edited, because it is outside the Outputs. | Carry it in the F1 addendum, or record it in `docs/DEBT.md`. |
| F4 | advisory, resolved | kgme/checks/comments.py:62 | `gone` is now keyed by (is a comment, words), so docstrings and loose strings share one count. An untouched string that becomes a docstring nets to zero. I traced `test_a_string_that_stays_and_becomes_a_docstring_pays_for_nothing` by hand: one refusal, as asserted. | None. |
| F5 | advisory | kgme/crew_io.py:284 | Unchanged. `crew_io.py` is about 1,290 lines against ADR-015's ~300, and the `# fmt: skip` on the `run_cycle` call only holds the line count. The debt is older than this diff. | Weekly review: split along the plan loop, builds and integration seams, starting with `write_checks_gate`. |
| F6 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:70 | "How to check it" now names `tests/test_checks.py` and every other test file of the task. | None. |
| F7 | cosmetic | docs/audit/2026-12-25-checks-follow-up.md:32 | "With step 2 alone in place, `test_checks*.py` … were green" cannot hold as written. With `comments.CHECK` out of `ADVISORY`, the `# why` case at `tests/test_checks_wired.py:147` asserts a return of 0 and a started reviewer, and would go red. That is why step 3 exists. | Say "with steps 2 and 3 in place", or name the one case that was red. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | Unchanged and disputed. `comments.CHECK` is still in `ADVISORY`, so `check_changes` sends every no-comment finding to warnings and the reviewer starts. What item 1 ("Then the check leaves `ADVISORY`") and the first red-first test ("A diff that adds a new comment: refused") are not met end to end. `tests/test_checks_wired.py:147` still asserts the opposite for `# why`. The builder's facts hold: `tests/fixtures/loop/builder_stub.py:120,130,133,143` and `tests/fixtures/loop/fake_codex.py:40` plant the seed as a comment, both are outside the Outputs, and no change inside the Outputs closes this. I keep the class because this task carries the handoff's whole Outputs and its headline item is undelivered. I could not check the task text the builder quotes ("finish the others and say which is left"), because the plan is not in this tree. | To the arbiter pair, as review-loop.md sets for a disputed blocking finding. My recommendation: rule it outside this task's mandate and downgrade it here, so items 2, 3 and 4 land. HANDOFF-0166 is then not closed as done on item 1 until an addendum adds the two fixture files and applies the report's three steps in one change. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:53 | Unchanged. Acceptance item 2 is answered with a would-refuse count (1 merge, 1 finding, `95e77b4`) from scratch files that were not committed, so the diff cannot reproduce it. | The conductor judges item 2 once the check refuses. Consider keeping the thirty-merge count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | Unchanged. The same last-event pattern on the shared ledger is named in the report and not edited, because it is outside the Outputs. | Carry it in the F1 addendum, or record it in `docs/DEBT.md`. |
| F4 | advisory, resolved | kgme/checks/comments.py:62 | `gone` is now keyed by (is a comment, words), so docstrings and loose strings share one count. An untouched string that becomes a docstring nets to zero. I traced `test_a_string_that_stays_and_becomes_a_docstring_pays_for_nothing` by hand: one refusal, as asserted. | None. |
| F5 | advisory | kgme/crew_io.py:284 | Unchanged. `crew_io.py` is about 1,290 lines against ADR-015's ~300, and the `# fmt: skip` on the `run_cycle` call only holds the line count. The debt is older than this diff. | Weekly review: split along the plan loop, builds and integration seams, starting with `write_checks_gate`. |
| F6 | cosmetic, resolved | docs/audit/2026-12-25-checks-follow-up.md:70 | "How to check it" now names `tests/test_checks.py` and every other test file of the task. | None. |
| F7 | cosmetic | docs/audit/2026-12-25-checks-follow-up.md:32 | "With step 2 alone in place, `test_checks*.py` … were green" cannot hold as written. With `comments.CHECK` out of `ADVISORY`, the `# why` case at `tests/test_checks_wired.py:147` asserts a return of 0 and a started reviewer, and would go red. That is why step 3 exists. | Say "with steps 2 and 3 in place", or name the one case that was red. |

## Verdict
BLOCK: 1 blocking finding stands open (F1, disputed, for the arbiter).

## Notes
- **Reviewed:** sha256 prefix `6eb293e783b0c101`, which matches the `.sha` file. The working tree's `kgme/checks/comments.py`, `kgme/review_run.py` and `kgme/crew_io.py` agree with the patch.
- **Not run:** nothing was executed, because the sandbox is read-only. `make check` (acceptance item 1) and the task's red-then-green check are unverified by me, and everything below is from reading.
- **Items 2, 3 and 4 read as correct:**
  - **Plan is not a patch:** `run_cycle` skips the checks only when the caller passes `is_plan=True`, and only `run_plan_loop` does. A diff under a `:plan` unit name is still checked, and a test covers it.
  - **Integration refusal:** `run_crew_steps` writes the `scope=checks` gate note and starts no reviewer. `code` stays 1, so the crew ends "integration not green" and no green gate is written.
  - **Interrupt:** `run_builds` treats a `RuntimeError` as an interrupt only when its `__context__` is a `KeyboardInterrupt`. Any other `RuntimeError` passes through, and a test covers each side.
  - **Approval test:** it finds its approval by key, after another run's approval is appended.
- **ADR-015 on new code:** no comment or docstring beyond `# fmt: skip` tool lines, no TODO, no new dependency. The only `shell=True` is inside a test string that the unsafe-call check is meant to catch.
- **One narrow edge in `mark_moved`, not raised as a finding:** if a Python file's new text does not parse, its old comments all count as gone, so the same words added in another file would be marked moved. The unparsable file draws its own "not readable as Python" finding, which refuses once the check leaves `ADVISORY`. A test case for it would fit the F1 addendum.
