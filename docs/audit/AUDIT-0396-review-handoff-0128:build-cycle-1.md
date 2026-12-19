---
id: AUDIT-0396
type: report
status: final
handoff: HANDOFF-0128:build
author: codex
source: inferred
sources: ["HANDOFF-0128:build", "staged diff sha256 7ed754a2007b229e88d38f55ab0244c7281bee1626dff258c7dcf5c0fed19398"]
tier: 2
created: 2026-12-18T22:52:24-08:00
period: 2026-12-18
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0128:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `7ed754a2007b229e88d38f55ab0244c7281bee1626dff258c7dcf5c0fed19398`. Verdict **PASS**: blocking 0, transient 1, cosmetic 1, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/commit_io.py:81 | Regression in the form of a refusal, reasoned from git's behaviour and not run. `in_head` comes from `cat-file -e HEAD:<rel>`, which is also true for a committed folder. The new `read_committed_text` then runs `cat-file blob` on that tree with `check=True`, which git refuses. A committed folder under an allowed directory now ends as `could not run`, exit 2, with an `error` outcome, where the old `git show` let it reach `BLOCK` on (b), "is a folder". It fails closed and no such folder exists today under `docs/adr/`, `docs/readers/` or `docs/handoff/proposed/`. The `folder` case only covers an untracked folder. | Read the committed text only when `HEAD:<rel>` is a blob (or use `check=False` and treat a failure as empty text), and add a `BLOCKS` case with a committed folder. |
| F2 | advisory | kgme/commit_io.py:159 | A landed commit can still be recorded as `error` with no sha. The post-commit hook pushes inside `git commit`, so a stalled push makes `run_git` raise `TimeoutExpired` after the commit object exists. That goes to the error path, whose fallback is `short_summary(mode, None)`. Item 2 reads "once `git commit` returns", so this is outside its letter and predates the diff. | In a follow-up, compare HEAD before and after a failed `write_commit` and route a moved HEAD through `read_landed`. |
| F3 | advisory | kgme/commit_io.py:217 | The first refusal's reason is dropped: `except (OSError, ValueError): pass`, and the fallback summary is fixed, as item 3 asks. Nothing on the ledger or stderr says why the full outcome was refused, against ADR-015's "exceptions are never swallowed". | Print the caught reason on stderr before appending the fallback. |
| F4 | cosmetic | kgme/commit_io.py:274 | The double-failure line prints `landed None` when nothing landed (a `--check` or a `BLOCK`) and when a commit landed with its sha unread. In that second case `short_summary` also omits the landing entirely (kgme/commit.py:245), so a fallback outcome for a landed commit does not say one landed. | Reuse `commit.landing(landed)` for the stderr line, and let `short_summary` say `landed with its sha unread`. |
| F5 | advisory | kgme/commit.py:170 | `check_adr` now adds an (e) line, "would give an ADR a status other than proposed", for a respelled path and for a path in neither the tree nor HEAD. Both carry empty frontmatter and already block on (b). The verdict is unchanged and the second reason is misleading. `check_handoff` already did the same. | Return no (e) line when `e.respelled` is set or neither side exists. |
| F6 | advisory | tests/test_commit.py:234 | Item 2's "or says the sha could not be read" has only the pure `landing` case. No test drives `read_landed` with `sync_git.read_head` raising, so `commit: null`, `commit_error` in the payload and exit 0 are unproven end to end. | Add one fixture test patching `sync_git.read_head` to raise after the commit. |
| F7 | advisory | kgme/commit_io.py:93 | `read_committed_text` is a second git spawn path in the module, outside `run_git`: no `GIT_TERMINAL_PROMPT=0` and no process-group kill on timeout. The report records the decision (score 0.4) and the reason (`sync_git` is not an Output). It is an argument list with a timeout and no shell, so ADR-015 holds. | Give `sync_git.run_git` a bytes mode in a later handoff and route this and `handoff_open.py:108` through it. |
| F8 | transient | docs/audit/2026-12-14-kgme-commit-follow-ups.md:51 | The task's acceptance check is `make check`, red before and green after. The report quotes pytest red and green per file but says `make check` was not run because ruff was off the builder's allow list. This sandbox is read-only, so I could not run it either. | The review gate runs `make check`; quote its result in the report or the audit. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/commit_io.py:81 | Regression in the form of a refusal, reasoned from git's behaviour and not run. `in_head` comes from `cat-file -e HEAD:<rel>`, which is also true for a committed folder. The new `read_committed_text` then runs `cat-file blob` on that tree with `check=True`, which git refuses. A committed folder under an allowed directory now ends as `could not run`, exit 2, with an `error` outcome, where the old `git show` let it reach `BLOCK` on (b), "is a folder". It fails closed and no such folder exists today under `docs/adr/`, `docs/readers/` or `docs/handoff/proposed/`. The `folder` case only covers an untracked folder. | Read the committed text only when `HEAD:<rel>` is a blob (or use `check=False` and treat a failure as empty text), and add a `BLOCKS` case with a committed folder. |
| F2 | advisory | kgme/commit_io.py:159 | A landed commit can still be recorded as `error` with no sha. The post-commit hook pushes inside `git commit`, so a stalled push makes `run_git` raise `TimeoutExpired` after the commit object exists. That goes to the error path, whose fallback is `short_summary(mode, None)`. Item 2 reads "once `git commit` returns", so this is outside its letter and predates the diff. | In a follow-up, compare HEAD before and after a failed `write_commit` and route a moved HEAD through `read_landed`. |
| F3 | advisory | kgme/commit_io.py:217 | The first refusal's reason is dropped: `except (OSError, ValueError): pass`, and the fallback summary is fixed, as item 3 asks. Nothing on the ledger or stderr says why the full outcome was refused, against ADR-015's "exceptions are never swallowed". | Print the caught reason on stderr before appending the fallback. |
| F4 | cosmetic | kgme/commit_io.py:274 | The double-failure line prints `landed None` when nothing landed (a `--check` or a `BLOCK`) and when a commit landed with its sha unread. In that second case `short_summary` also omits the landing entirely (kgme/commit.py:245), so a fallback outcome for a landed commit does not say one landed. | Reuse `commit.landing(landed)` for the stderr line, and let `short_summary` say `landed with its sha unread`. |
| F5 | advisory | kgme/commit.py:170 | `check_adr` now adds an (e) line, "would give an ADR a status other than proposed", for a respelled path and for a path in neither the tree nor HEAD. Both carry empty frontmatter and already block on (b). The verdict is unchanged and the second reason is misleading. `check_handoff` already did the same. | Return no (e) line when `e.respelled` is set or neither side exists. |
| F6 | advisory | tests/test_commit.py:234 | Item 2's "or says the sha could not be read" has only the pure `landing` case. No test drives `read_landed` with `sync_git.read_head` raising, so `commit: null`, `commit_error` in the payload and exit 0 are unproven end to end. | Add one fixture test patching `sync_git.read_head` to raise after the commit. |
| F7 | advisory | kgme/commit_io.py:93 | `read_committed_text` is a second git spawn path in the module, outside `run_git`: no `GIT_TERMINAL_PROMPT=0` and no process-group kill on timeout. The report records the decision (score 0.4) and the reason (`sync_git` is not an Output). It is an argument list with a timeout and no shell, so ADR-015 holds. | Give `sync_git.run_git` a bytes mode in a later handoff and route this and `handoff_open.py:108` through it. |
| F8 | transient | docs/audit/2026-12-14-kgme-commit-follow-ups.md:51 | The task's acceptance check is `make check`, red before and green after. The report quotes pytest red and green per file but says `make check` was not run because ruff was off the builder's allow list. This sandbox is read-only, so I could not run it either. | The review gate runs `make check`; quote its result in the report or the audit. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `7ed754a2007b229e`, matching `logs/scratch/review-handoff-0128-build.sha`. Nothing was run; every finding is from reading the patch and the committed files.
- **F1 is the row closest to blocking.** I classed it advisory because the gate still refuses, nothing commits, and no committed folder exists today under the allowed directories. If the arbiter reads "wrong output" strictly, the fix is one guard and one test case.
- **Items 1 to 5 against the code:**
  - Item 1: `check_adr` refuses any committed status but `proposed`, including unparsed frontmatter, and any working side that is not `proposed`. Deleting a committed proposed ADR passes.
  - Item 2: `read_landed` catches the head read and the push wait separately; the outcome stays `ok` with `commit_error` or `push_error` in the payload.
  - Item 3: `write_outcome` appends a payload-free fallback and returns False when both appends fail; `run_commit` then exits 2 with the sha on stderr.
  - Item 4: the committed blob is read in bytes and held to `line_breaks`, so a lone carriage return is seen before text mode can split it.
  - Item 5: the files are 275, 99 and 153 lines, with `commit.py` at 271 and `commit_io.py` at 276.
- **Handoff test cases:** each of the four red-first bullets has a test, and the report's red and green counts (6 failed of 44, 11 failed of 21) match my count of the test functions and parameters.
- **ADR-015:** no `TODO`, no `shell=True`, no new dependency, effects named `read_*` / `write_*`. The absence of docstrings is ADR-034, not a finding.
- **Lint risk:** the longest new lines sit at 97 to 100 characters against ruff's limit of 100. `tests/test_commit_pure.py:99` is exactly 100 by my count, so F8's gate run is the real check.
- **Acceptance 3:** `kgme commit --check docs/STATUS.md` is the conductor's on `main`. By reading, the new committed-text rule should not break it: `docs/STATUS.md` in this worktree holds no line-boundary character.
- **Reversibility:** the conductor's ruling of one commit per Output path, in place of the handoff's one per item, is recorded in the report; it is the integration review's to judge.
