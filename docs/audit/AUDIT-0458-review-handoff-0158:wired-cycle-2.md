---
id: AUDIT-0458
type: report
status: final
handoff: HANDOFF-0158:wired
author: codex
source: inferred
sources: ["HANDOFF-0158:wired", "staged diff sha256 cf9e1a3141c05362e086783216e538a28e44a1b576403ed8f7cb4cd3af61d84a"]
tier: 2
created: 2026-12-25T21:34:05-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0158:wired, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `cf9e1a3141c05362e086783216e538a28e44a1b576403ed8f7cb4cd3af61d84a`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | Narrowed to check 7; check 8 is accepted as advisory. The instruction the builder quotes allows a downgrade when a check gives a false alarm in the last ten merges on main. The report's own table shows check 8 gave at least 3 there and check 7 gave 0. Check 7's 32 false alarms are in `95e77b4`, the 14th merge back, outside that sample. So the quoted instruction does not cover `comments.CHECK`. Handoff item 1 and ADR-034 §6 both say a diff that adds a comment is refused, and this one reaches the reviewer. The toy-crew tests that go red are a scope obstacle for the conductor to rule on. No ruling is recorded for this unit in the ledger I can read, and the quoted instruction is in no file here except the report. | Take `comments.CHECK` out of `ADVISORY`, or record a ruling with `kgme review rule` that downgrades check 7 and cite it in the report. If it refuses, the toy builders' comment-only files need changing, which needs those test files added to the Outputs. |
| F2 | advisory | kgme/checks/change.py:108 | Downgraded from blocking. The handoff's "Only what the diff touches is refused" supports the builder's line-touch reading as written. The report names the price, and `test_a_call_broken_by_a_deleted_line_is_warned_about_and_not_refused` pins the behaviour openly. The residual gap is that the advisory line goes to stdout only, so the reviewer never sees that a deleted line broke an old call. | Consider passing the advisory lines into the reviewer's prompt, so a diff-caused finding on an untouched line is at least judged. |
| F3 | advisory | kgme/commands/review.py:168 | Stands, declined. A refusal from `kgme review` or `run_cycle` still writes no ledger event. The builder defers the count to HANDOFF-0164 item 4 (was item 7), which is a reasonable home for it. | Carry it into HANDOFF-0164. |
| F4 | advisory, resolved | kgme/crew_io.py:696 | The refusal note now carries `scope=checks` through `trailer(0, 'checks')`. The Codex test asserts `red failing=2 scope=checks` on all three notes. | None. |
| F5 | advisory, resolved | kgme/checks/patch_io.py:11 | `read_blobs` and `read_changes` moved to `patch_io.py`. `patch.py` is now pure parsing. | None. |
| F6 | advisory | tests/test_checks_wired.py:1 | Stands, declined. The file is now 373 lines, over ADR-015's limit of about 300. The builder's reason holds: a second test file is not in the Outputs. | Split it under HANDOFF-0164 or a follow-up that names the new file. |
| F7 | cosmetic | kgme/crew_io.py:1286 | Stands, declined. `check-plan` still parses and resolves the plan twice. | Bind the resolved tasks once when the line is next touched. |
| F8 | advisory, resolved | docs/audit/2026-12-25-checks-wired-in.md:93 | The report now states both gate runs: the first failed only the four `test_loop.py` tests, the second was green. | None. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | Narrowed to check 7; check 8 is accepted as advisory. The instruction the builder quotes allows a downgrade when a check gives a false alarm in the last ten merges on main. The report's own table shows check 8 gave at least 3 there and check 7 gave 0. Check 7's 32 false alarms are in `95e77b4`, the 14th merge back, outside that sample. So the quoted instruction does not cover `comments.CHECK`. Handoff item 1 and ADR-034 §6 both say a diff that adds a comment is refused, and this one reaches the reviewer. The toy-crew tests that go red are a scope obstacle for the conductor to rule on. No ruling is recorded for this unit in the ledger I can read, and the quoted instruction is in no file here except the report. | Take `comments.CHECK` out of `ADVISORY`, or record a ruling with `kgme review rule` that downgrades check 7 and cite it in the report. If it refuses, the toy builders' comment-only files need changing, which needs those test files added to the Outputs. |
| F2 | advisory | kgme/checks/change.py:108 | Downgraded from blocking. The handoff's "Only what the diff touches is refused" supports the builder's line-touch reading as written. The report names the price, and `test_a_call_broken_by_a_deleted_line_is_warned_about_and_not_refused` pins the behaviour openly. The residual gap is that the advisory line goes to stdout only, so the reviewer never sees that a deleted line broke an old call. | Consider passing the advisory lines into the reviewer's prompt, so a diff-caused finding on an untouched line is at least judged. |
| F3 | advisory | kgme/commands/review.py:168 | Stands, declined. A refusal from `kgme review` or `run_cycle` still writes no ledger event. The builder defers the count to HANDOFF-0164 item 4 (was item 7), which is a reasonable home for it. | Carry it into HANDOFF-0164. |
| F4 | advisory, resolved | kgme/crew_io.py:696 | The refusal note now carries `scope=checks` through `trailer(0, 'checks')`. The Codex test asserts `red failing=2 scope=checks` on all three notes. | None. |
| F5 | advisory, resolved | kgme/checks/patch_io.py:11 | `read_blobs` and `read_changes` moved to `patch_io.py`. `patch.py` is now pure parsing. | None. |
| F6 | advisory | tests/test_checks_wired.py:1 | Stands, declined. The file is now 373 lines, over ADR-015's limit of about 300. The builder's reason holds: a second test file is not in the Outputs. | Split it under HANDOFF-0164 or a follow-up that names the new file. |
| F7 | cosmetic | kgme/crew_io.py:1286 | Stands, declined. `check-plan` still parses and resolves the plan twice. | Bind the resolved tasks once when the line is next touched. |
| F8 | advisory, resolved | docs/audit/2026-12-25-checks-wired-in.md:93 | The report now states both gate runs: the first failed only the four `test_loop.py` tests, the second was green. | None. |

## Verdict
BLOCK, 1 blocking finding open (F1, disputed, for the arbiter).

## Notes
- **Reviewed:** sha256 prefix `cf9e1a3141c05362`, matching the `.sha` file. I ran no tests; the sandbox is read-only.
- **F1 is disputed and goes to the arbiter** under "Two cycles, then a ruling". The check 7 downgrade is defensible engineering: 32 of 33 hits over thirty merges were moved old text. But the choice contradicts an accepted ADR and the handoff's item 1, so it needs a recorded ruling.
- **The quoted instruction is unverified.** I took the builder's quotation at face value for check 8 and for F2. If the conductor's actual words differ, both judgements should be revisited.
- **Items 4 to 7** are in the proposal for HANDOFF-0164 (`docs/handoff/proposed/2026-12-25-acceptance-by-command.md`), which records the conductor's split. I did not hold this diff to them.
- **Tests exist for the handoff's red-first list within this task:**
  - `shell=True` is refused with no reviewer started, on three routes and on first and second reviews.
  - A clean diff starts the reviewer.
  - A check that raises refuses and names itself.
  - An old call on an untouched line is not refused.
  - A plan finding is printed and the crew goes on.
  - One PASS on `kgme/gate.py` is refused by `kgme land`.
- **ADR-015 and ADR-034:** no new comment or docstring beyond bare `# fmt: skip`, no `shell=True` outside test strings, the one subprocess is an argument list with a timeout and `check=True`, and no dependency is added. `pyproject.toml` gains only the `situation` marker.
- **Acceptance step 2** (the next three builder tasks) is the conductor's, and the report leaves it open.
