---
id: AUDIT-0473
type: report
status: final
handoff: HANDOFF-0165:lane
author: codex
source: inferred
sources: ["HANDOFF-0165:lane", "staged diff sha256 c365b9986069ef4fb8b266e810472c1fdc3b274e552a6b0ec2b0c61c884c4a2a"]
tier: 2
created: 2026-12-25T23:26:02-08:00
period: 2026-12-25
review_cycle: 3
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0165:lane, cycle 3

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `c365b9986069ef4fb8b266e810472c1fdc3b274e552a6b0ec2b0c61c884c4a2a`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | tests/test_worker_lane.py:17 | `ACCEPTANCE` uses `Path(sys.executable).resolve()`, so the interpreter no longer sits under a read-denied root when the suite runs from the main checkout. Verified by reading, not run. | None. |
| F2 | advisory | kgme/worker_lane.py:183 | Still open. The acceptance run in the workspace executes the cheap model's code with write access to the whole workspace, and `read_unstaged` does not see ignored paths or the `.git` pointer file. The report names this under Limits. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. The integration review should decide this boundary question. |
| F3 | advisory | kgme/worker_lane.py:170 | Still open. A file that the acceptance run changes outside the patch stays changed, so later tries are refused until someone cleans the workspace. It fails closed, and the report names it. | Restore the changed paths, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | Still open. A session past `SESSION_TIMEOUT` returns `("", "")` and reads as an ordinary red. The report names it. | Put "the session ran past 3600s" in the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | Still open. The "2 tries" refusal can name a `fix.patch` that a cut-off run never wrote. The report names it. | Name the last patch that exists, or say there is none. |
| F6 | advisory, resolved | kgme/cheap.py:460 | `run_cheap` catches `subprocess.SubprocessError`, so a git timeout ends in exit 2 rather than a traceback. | None. |
| F7 | advisory | kgme/worker_lane.py:1 | Still open. The file has 331 lines against ADR-015's limit of about 300. The report names it. | Move `verdict_between`, `table_rows` and `run_table` to their own module in a follow-up. |
| F8 | cosmetic | kgme/cheap.py:113 | Declined by the builder under ADR-034. The docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD` where the functions now take `ref`. | Left to the conductor. |
| F9 | advisory | kgme/worker_lane.py:296 | Still open. No test puts a PASS or BLOCK in the ledger, so item 7's verdict column is only exercised as `-`. By reading, it matches the `review:<unit>` events between one try's intent and the next. | Add one case in a follow-up with a review outcome after a green try, and assert the column. |
| F10 | advisory | kgme/worker_lane.py:79 | Still open. `refused_paths` searches the whole `--raw` head for `120000` and `160000`, including the abbreviated object ids, so a clean patch can rarely be refused. It fails closed. | Test only the two mode fields, `modes.split()[:2]`, with the leading `:` stripped. |

## Verdict

PASS

## Reviewer text

Cycle 3 check: I've read the patch and the surrounding committed code, the `.sha` file matches `c365b9986069ef4f`, and I'm writing up the findings now.

## Findings
| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | tests/test_worker_lane.py:17 | `ACCEPTANCE` uses `Path(sys.executable).resolve()`, so the interpreter no longer sits under a read-denied root when the suite runs from the main checkout. Verified by reading, not run. | None. |
| F2 | advisory | kgme/worker_lane.py:183 | Still open. The acceptance run in the workspace executes the cheap model's code with write access to the whole workspace, and `read_unstaged` does not see ignored paths or the `.git` pointer file. The report names this under Limits. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. The integration review should decide this boundary question. |
| F3 | advisory | kgme/worker_lane.py:170 | Still open. A file that the acceptance run changes outside the patch stays changed, so later tries are refused until someone cleans the workspace. It fails closed, and the report names it. | Restore the changed paths, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | Still open. A session past `SESSION_TIMEOUT` returns `("", "")` and reads as an ordinary red. The report names it. | Put "the session ran past 3600s" in the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | Still open. The "2 tries" refusal can name a `fix.patch` that a cut-off run never wrote. The report names it. | Name the last patch that exists, or say there is none. |
| F6 | advisory, resolved | kgme/cheap.py:460 | `run_cheap` catches `subprocess.SubprocessError`, so a git timeout ends in exit 2 rather than a traceback. | None. |
| F7 | advisory | kgme/worker_lane.py:1 | Still open. The file has 331 lines against ADR-015's limit of about 300. The report names it. | Move `verdict_between`, `table_rows` and `run_table` to their own module in a follow-up. |
| F8 | cosmetic | kgme/cheap.py:113 | Declined by the builder under ADR-034. The docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD` where the functions now take `ref`. | Left to the conductor. |
| F9 | advisory | kgme/worker_lane.py:296 | Still open. No test puts a PASS or BLOCK in the ledger, so item 7's verdict column is only exercised as `-`. By reading, it matches the `review:<unit>` events between one try's intent and the next. | Add one case in a follow-up with a review outcome after a green try, and assert the column. |
| F10 | advisory | kgme/worker_lane.py:79 | Still open. `refused_paths` searches the whole `--raw` head for `120000` and `160000`, including the abbreviated object ids, so a clean patch can rarely be refused. It fails closed. | Test only the two mode fields, `modes.split()[:2]`, with the leading `:` stripped. |

## Verdict
PASS

## Notes
- **What I reviewed:** the staged patch with sha256 prefix `c365b9986069ef4f`, which matches the `.sha` file beside it. I did not compute the hash or run any tests, and I did not read ADR-034.
- **Builder's dispositions:** they match the diff.
  - The four files are on the two-PASS list.
  - `tests/test_nous_route.py` changes only line 15 and no assertion.
  - The wider family list is in `kgme/review.py`.
  - The `kgme/crew_io.py` start path is left as a follow-up. `kgme land` counts no PASS from an open-weight model, so nothing lands through it.
- **Test coverage:** each item in the handoff's "Tests, red first" list has a matching test, either in the two named files or, for `--red` alone, in the existing cheap-lane behaviour that `run_red` was factored out of. Item 7's verdict column is the gap (F9).
- **For the integration review:**
  - Acceptance item 2, a real cheap-model build passing a strong review, has not happened. The report says so and leaves the first task to the conductor.
  - `write_export` now runs `uv sync` unsandboxed on the task branch's lockfile rather than on the main checkout's `HEAD`. That branch holds strong-model commits, plus any earlier cheap patch that someone committed.
  - The sandboxed tests call the interpreter directly, so the `uv run --frozen pytest` form of an acceptance command has no test inside the sandbox. The first real task will exercise it.
