---
id: AUDIT-0470
type: report
status: final
handoff: HANDOFF-0165:lane
author: codex
source: inferred
sources: ["HANDOFF-0165:lane", "staged diff sha256 c365b9986069ef4fb8b266e810472c1fdc3b274e552a6b0ec2b0c61c884c4a2a"]
tier: 2
created: 2026-12-25T23:10:21-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0165:lane, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `c365b9986069ef4fb8b266e810472c1fdc3b274e552a6b0ec2b0c61c884c4a2a`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | tests/test_worker_lane.py:17 | `ACCEPTANCE` is now built from `Path(sys.executable).resolve()`, the same form as tests/test_cheap_review.py:108. The interpreter no longer sits under the read-denied brain root when the suite runs from the main checkout. Verified by reading, not run. | None. |
| F2 | advisory | kgme/worker_lane.py:183 | Unchanged, as the builder states. The home acceptance run executes the cheap model's code with write access to the whole workspace, and `read_unstaged` sees only tracked and non-ignored paths. A write to `.venv/`, `__pycache__/`, `logs/scratch/` or the `.git` pointer file passes as green. The report names it under Limits. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. This is a boundary question for the integration review. |
| F3 | advisory | kgme/worker_lane.py:170 | Unchanged. A file the acceptance run changes outside the patch stays changed, so each later try is refused as "not committed" until the workspace is cleaned. It fails closed, and the report names it. | Restore the changed paths, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | Unchanged. A worker past `SESSION_TIMEOUT` returns `("", "")`, so the outcome reads as an ordinary red with `tokens=-`. The report names it. | Carry "the session ran past 3600s" into the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | Unchanged. The "2 tries" refusal names `<run>/fix.patch` of the last try, which does not exist for a cut-off run. The report names it. | Name the last patch that exists, or say there is none. |
| F6 | advisory, resolved | kgme/cheap.py:460 | `run_cheap` now catches `subprocess.SubprocessError`, so a `TimeoutExpired` from the archive or `ls-tree` call ends in exit 2, not a traceback. | None. |
| F7 | advisory | kgme/worker_lane.py:1 | Unchanged. The file is 331 lines against ADR-015's "under ~300". The report names it. | Move the table (`verdict_between`, `table_rows`, `run_table`) to its own module in a follow-up. |
| F8 | cosmetic | kgme/cheap.py:113 | Declined by the builder under ADR-034. The existing docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD` where the functions now take `ref`. I did not read ADR-034, so I leave the decline to the conductor. | Say "`ref`" in the two lines, if the conductor wants it. |
| F9 | advisory | kgme/worker_lane.py:296 | Item 7's "and later the review's verdict" has no test. `test_the_table_prints_each_run` never puts a PASS or BLOCK in the ledger, so `verdict_between` is only exercised as `-`. By reading, it matches the `review:<unit>` events between a try's intent and the next try's. | Add one case in a follow-up: a review outcome with ` PASS sha=` and `audit=AUDIT-NNNN` after a green try, and assert the column. |
| F10 | advisory | kgme/worker_lane.py:79 | `refused_paths` looks for `120000` and `160000` anywhere in the `--raw` head, which also holds the two abbreviated object ids. An id containing those six digits refuses a clean patch. It is rare and fails closed. | Test only the two mode fields: `modes.split()[:2]`, with the leading `:` stripped. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | tests/test_worker_lane.py:17 | `ACCEPTANCE` is now built from `Path(sys.executable).resolve()`, the same form as tests/test_cheap_review.py:108. The interpreter no longer sits under the read-denied brain root when the suite runs from the main checkout. Verified by reading, not run. | None. |
| F2 | advisory | kgme/worker_lane.py:183 | Unchanged, as the builder states. The home acceptance run executes the cheap model's code with write access to the whole workspace, and `read_unstaged` sees only tracked and non-ignored paths. A write to `.venv/`, `__pycache__/`, `logs/scratch/` or the `.git` pointer file passes as green. The report names it under Limits. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. This is a boundary question for the integration review. |
| F3 | advisory | kgme/worker_lane.py:170 | Unchanged. A file the acceptance run changes outside the patch stays changed, so each later try is refused as "not committed" until the workspace is cleaned. It fails closed, and the report names it. | Restore the changed paths, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | Unchanged. A worker past `SESSION_TIMEOUT` returns `("", "")`, so the outcome reads as an ordinary red with `tokens=-`. The report names it. | Carry "the session ran past 3600s" into the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | Unchanged. The "2 tries" refusal names `<run>/fix.patch` of the last try, which does not exist for a cut-off run. The report names it. | Name the last patch that exists, or say there is none. |
| F6 | advisory, resolved | kgme/cheap.py:460 | `run_cheap` now catches `subprocess.SubprocessError`, so a `TimeoutExpired` from the archive or `ls-tree` call ends in exit 2, not a traceback. | None. |
| F7 | advisory | kgme/worker_lane.py:1 | Unchanged. The file is 331 lines against ADR-015's "under ~300". The report names it. | Move the table (`verdict_between`, `table_rows`, `run_table`) to its own module in a follow-up. |
| F8 | cosmetic | kgme/cheap.py:113 | Declined by the builder under ADR-034. The existing docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD` where the functions now take `ref`. I did not read ADR-034, so I leave the decline to the conductor. | Say "`ref`" in the two lines, if the conductor wants it. |
| F9 | advisory | kgme/worker_lane.py:296 | Item 7's "and later the review's verdict" has no test. `test_the_table_prints_each_run` never puts a PASS or BLOCK in the ledger, so `verdict_between` is only exercised as `-`. By reading, it matches the `review:<unit>` events between a try's intent and the next try's. | Add one case in a follow-up: a review outcome with ` PASS sha=` and `audit=AUDIT-NNNN` after a green try, and assert the column. |
| F10 | advisory | kgme/worker_lane.py:79 | `refused_paths` looks for `120000` and `160000` anywhere in the `--raw` head, which also holds the two abbreviated object ids. An id containing those six digits refuses a clean patch. It is rare and fails closed. | Test only the two mode fields: `modes.split()[:2]`, with the leading `:` stripped. |

## Verdict

PASS: no blocking finding stands open.

## Notes

- **Reviewed patch:** `logs/scratch/review-handoff-0165-lane.patch`, sha256 prefix `c365b9986069ef4f`, which matches the `.sha` file beside it.
- **Nothing was run.** Every statement above comes from reading the patch and the committed files it calls; the red-before and green-after of the acceptance check is the gate's evidence, not mine.
- **Conductor rulings taken as given:** the four additions to `PROTECTED_FILES`, the one-line edit of tests/test_nous_route.py:15, and the wider family list are in the diff as described and recorded in the report.
- **Tests outside the Outputs that still name open-weight reviewers:**
  - tests/test_checks_wired.py:21 uses `nous:z-ai/glm-5.3`, and tests/test_nous_review.py:9 uses `glm-9`. Both call `review_run.run_cycle` or `nous_review.review` directly, below the new refusal in kgme/commands/review.py:147, so they stay green by reading.
  - That same gap is the report's `kgme/crew_io.py` follow-up: a reviewer started without `kgme review` is not refused, and only `kgme land` stops its PASS.
  - tests/test_nous_route.py:303 passes two `glm` names through the command and expects exit 2, which the new refusal also returns. I did not trace whether the single-note history assertion on line 312 depends on which refusal fires first; the gate is the check.
- **Test coverage of the handoff's "Tests, red first" list:** each of the seven has a case, except that `--red` alone working as today rests on the existing tests/test_cheap.py, which this diff does not touch.
- **Acceptance item 2** (one real task built by the cheap model) has no evidence here: the report says no real cheap model has run, and it is the conductor's to judge.
- **ADR-015:** the new code has no `shell=True`, no TODO, no new dependency and no comment or docstring; subprocesses are argument lists and effects are named `read_*`, `write_*` or `run_*`. The one breach is file length (F7).
