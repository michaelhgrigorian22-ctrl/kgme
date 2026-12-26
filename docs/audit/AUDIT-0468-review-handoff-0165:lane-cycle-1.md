---
id: AUDIT-0468
type: report
status: final
handoff: HANDOFF-0165:lane
author: codex
source: inferred
sources: ["HANDOFF-0165:lane", "staged diff sha256 d57bc7f34e43ce30e56f0c1a3d192e4db4e3e1c403cb7f6bb58dc528e54e8de8"]
tier: 2
created: 2026-12-25T22:58:10-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0165:lane, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `d57bc7f34e43ce30e56f0c1a3d192e4db4e3e1c403cb7f6bb58dc528e54e8de8`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | tests/test_worker_lane.py:17 | `ACCEPTANCE` uses `sys.executable` unresolved, and `test_the_acceptance_command_runs_in_the_lanes_sandbox` is the one case that runs the real `cheap.run_red` with the real `cheap.read_denied_roots`. That list hard-codes `~/Projects/KGME/brain` (kgme/cheap.py:276). Run from the main checkout, the interpreter is the brain's `.venv` link under a read-denied root, so the pre-start run "did not run", the lane returns 2 and the test fails. tests/test_cheap_review.py:107 records this trap and resolves the path. It passes from a workspace under `work/`, so the review gate is green and `make check` on `main` goes red after landing. Derived by reading, not run. | Build the command from `Path(sys.executable).resolve()`, as tests/test_cheap_review.py:108 does. |
| F2 | advisory | kgme/worker_lane.py:183 | The home acceptance run executes the cheap model's code with write access to the whole workspace. `read_unstaged` sees only tracked and non-ignored paths, so a write to `.venv/` or `__pycache__/` passes as green and persists. The workspace's `.git` pointer file is also writable, and `kgme` runs git there unsandboxed straight after. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. The gate later runs the same code unsandboxed, so the boundary is a question for the integration review. |
| F3 | advisory | kgme/worker_lane.py:170 | When the acceptance run changes a file outside the patch, the patch is taken back out but that file stays changed. Every later try is then refused as "not committed" until someone cleans the workspace. It fails closed. | Restore the changed paths with `git checkout -- <paths>`, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | A worker that runs past `SESSION_TIMEOUT` returns `("", "")`. The outcome then reads as an ordinary red with `tokens=-`, and the timeout is recorded nowhere. | Carry "the session ran past 3600s" into the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | The "2 tries" refusal names `<run>/fix.patch` of the last try. For a cut-off run, or one that failed before `write_fix`, that file does not exist. | Name the last patch that exists, or say there is none. |
| F6 | advisory | kgme/cheap.py:119 | `read_archive` and the `ls-tree` call now carry `timeout=GIT_TIMEOUT`. On the `--red` route, `run_cheap` (kgme/cheap.py:460) catches `CalledProcessError` but not `TimeoutExpired`, so a stalled archive ends in a traceback. The lane route catches it. | Catch `subprocess.SubprocessError` there. |
| F7 | advisory | kgme/worker_lane.py:1 | The new file is 331 lines against ADR-015's "under ~300". | Move the table (`verdict_between`, `table_rows`, `run_table`, about 37 lines) to its own module in a follow-up; the Outputs name no file for it. |
| F8 | cosmetic | kgme/cheap.py:113 | The existing docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD`; both now take `ref`. | Say "`ref`" in the two lines. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | tests/test_worker_lane.py:17 | `ACCEPTANCE` uses `sys.executable` unresolved, and `test_the_acceptance_command_runs_in_the_lanes_sandbox` is the one case that runs the real `cheap.run_red` with the real `cheap.read_denied_roots`. That list hard-codes `~/Projects/KGME/brain` (kgme/cheap.py:276). Run from the main checkout, the interpreter is the brain's `.venv` link under a read-denied root, so the pre-start run "did not run", the lane returns 2 and the test fails. tests/test_cheap_review.py:107 records this trap and resolves the path. It passes from a workspace under `work/`, so the review gate is green and `make check` on `main` goes red after landing. Derived by reading, not run. | Build the command from `Path(sys.executable).resolve()`, as tests/test_cheap_review.py:108 does. |
| F2 | advisory | kgme/worker_lane.py:183 | The home acceptance run executes the cheap model's code with write access to the whole workspace. `read_unstaged` sees only tracked and non-ignored paths, so a write to `.venv/` or `__pycache__/` passes as green and persists. The workspace's `.git` pointer file is also writable, and `kgme` runs git there unsandboxed straight after. | Deny writes to `<tree>/.git` and `<tree>/.venv` in the home run's profile, or compare them before and after. The gate later runs the same code unsandboxed, so the boundary is a question for the integration review. |
| F3 | advisory | kgme/worker_lane.py:170 | When the acceptance run changes a file outside the patch, the patch is taken back out but that file stays changed. Every later try is then refused as "not committed" until someone cleans the workspace. It fails closed. | Restore the changed paths with `git checkout -- <paths>`, or say in the message that the workspace needs cleaning. |
| F4 | advisory | kgme/worker_lane.py:204 | A worker that runs past `SESSION_TIMEOUT` returns `("", "")`. The outcome then reads as an ordinary red with `tokens=-`, and the timeout is recorded nowhere. | Carry "the session ran past 3600s" into the reason. |
| F5 | advisory | kgme/worker_lane.py:230 | The "2 tries" refusal names `<run>/fix.patch` of the last try. For a cut-off run, or one that failed before `write_fix`, that file does not exist. | Name the last patch that exists, or say there is none. |
| F6 | advisory | kgme/cheap.py:119 | `read_archive` and the `ls-tree` call now carry `timeout=GIT_TIMEOUT`. On the `--red` route, `run_cheap` (kgme/cheap.py:460) catches `CalledProcessError` but not `TimeoutExpired`, so a stalled archive ends in a traceback. The lane route catches it. | Catch `subprocess.SubprocessError` there. |
| F7 | advisory | kgme/worker_lane.py:1 | The new file is 331 lines against ADR-015's "under ~300". | Move the table (`verdict_between`, `table_rows`, `run_table`, about 37 lines) to its own module in a follow-up; the Outputs name no file for it. |
| F8 | cosmetic | kgme/cheap.py:113 | The existing docstrings of `read_archive` and `write_export` (kgme/cheap.py:125) still say `HEAD`; both now take `ref`. | Say "`ref`" in the two lines. |

## Verdict
BLOCK 1

## Notes
- **Reviewed:** sha256 prefix `d57bc7f34e43ce30`, matching the `.sha` file. Nothing was run; the sandbox is read-only, so every finding comes from reading.
- **Why F1 blocks:** the report itself says this test has never run ("Its first run is the review's gate"). The gate runs in a workspace, which is the one place the unresolved path works.
- **Dispositions, all verified in the diff:**
  - The four two-PASS additions are at kgme/land.py:25-26, with `test_the_worker_lane_and_its_review_are_protected`.
  - tests/test_nous_route.py changes line 15 only.
  - The wider family list matches whole words: `philosopher`, `dolphin`, `gpt-6.3-astra` and the Claude names are tested as not caught. `gpt-6-astra` and `gpt-5.6-sol` in `kgme.toml` are not caught either.
  - The `kgme/crew_io.py` follow-up is named under the report's Limits. Its three `run_cycle` call sites still take any reviewer, and `kgme land` counts no such PASS.
- **Test coverage of the handoff's "Tests, red first":** six of the seven bullets have a case in the two files. The seventh, `--red` alone, rests on the existing tests/test_cheap.py and tests/test_cheap_review.py, which are outside this task's acceptance command and are covered by `make check`.
- **Acceptance item 2** (one real task built by the cheap model) has no evidence here. The report says so, and it is the integration review's measure.
- **ADR-015 otherwise:** no `shell=True`, every subprocess is an argument list, no TODO, no new dependency, no comment or docstring in new code, and effects are named `read_*` / `run_*`.
- **Stated limit worth knowing:** the home run denies reads under the main checkout, so a test that asks git about its own workspace stays red there. That rules out many of this repository's own tests as a first real task.
