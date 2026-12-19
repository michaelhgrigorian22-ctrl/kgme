---
id: AUDIT-0394
type: report
status: final
handoff: HANDOFF-0134:build
author: codex
source: inferred
sources: ["HANDOFF-0134:build", "staged diff sha256 b9f6bf5f1fda8e88fa5cffa569d931a0048f0e36de7ad05ee7e541710e57af22"]
tier: 2
created: 2026-12-15T01:05:41-08:00
period: 2026-12-15
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0134:build, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `b9f6bf5f1fda8e88fa5cffa569d931a0048f0e36de7ad05ee7e541710e57af22`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/land_io.py:293-300, 313-324 | Verified. `check_close` now runs on the closed text before `mkdir`, before `git mv`, and before the audits are staged (`write_handoff` is called ahead of the audits' `add`), so a red close touches neither the worktree nor the index. `write_reopen` is gone. The red-close test carries an unstaged edit and asserts it byte for byte, that the file is still tracked at the top, that `done/` holds nothing, and that the index is clean. | None. |
| F2 | advisory, resolved | kgme/land_io.py:218-231, 336-337 | Verified. A close that waited says so in its ledger outcome (`after N.Ns waiting for the index lock`), and the first new test asserts those words. A wait that runs out is still named by git's own message in `filing failed`. See F7 for how the seconds are measured. | None. |
| F3 | advisory, resolved | kgme/land_io.py:267-273, 298, 304, 464-466 | Verified. Lint runs before the move in the top-folder branch, and a `ValueError` from `read_tracks` or `read_caps` becomes `RedClose`, so it reaches the same exit 1 outcome with the `proven=` token. No test feeds a half-written `[tracks]` or `[caps]` table, so that path is read, not exercised. | None required; a one-line test would pin it. |
| F4 | advisory, resolved | kgme/land_io.py:291-292 | Verified. `completed:` reads `passed or report`, so it keeps the PASS audit's `created:`, and the own-report test asserts 10:02 against the report's 11:00. | None. |
| F5 | advisory | kgme/land_io.py:1-481; kgme/land.py:1-298 | Stands open. `land_io.py` is now 481 lines against ADR-015's ~300, with no file docstring and no docstring on the seven new functions or on `RedClose`. `check_close` also sits in the effects module without a `read_`/`write_`/`run_` name. The builder rejects this under a conductor ruling that I could not find in the files I was given, so I record it and do not weigh the ruling. | Split the close into its own module in a follow-up, and put the gap in `docs/DEBT.md`. |
| F6 | advisory, resolved | kgme/land_io.py:222 | Verified. Every index command runs with `LC_ALL=C` through `run_git`'s `extra_env`, which is merged last and so overrides the caller's locale. | None. |
| F7 | advisory | kgme/land_io.py:229-230 | The wait is measured as total elapsed time, and it is recorded whenever a command took 0.25 s or more, whether or not a retry happened. A slow `git commit` with no lock held would therefore be written to the ledger as time spent "waiting for the index lock". The real post-commit hook backgrounds its work, so this should be rare, but the record exists to be evidence. | Record a wait only when at least one retry fired: set a flag in the `except` branch, and append the elapsed time only when it is set. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/land_io.py:293-300, 313-324 | Verified. `check_close` now runs on the closed text before `mkdir`, before `git mv`, and before the audits are staged (`write_handoff` is called ahead of the audits' `add`), so a red close touches neither the worktree nor the index. `write_reopen` is gone. The red-close test carries an unstaged edit and asserts it byte for byte, that the file is still tracked at the top, that `done/` holds nothing, and that the index is clean. | None. |
| F2 | advisory, resolved | kgme/land_io.py:218-231, 336-337 | Verified. A close that waited says so in its ledger outcome (`after N.Ns waiting for the index lock`), and the first new test asserts those words. A wait that runs out is still named by git's own message in `filing failed`. See F7 for how the seconds are measured. | None. |
| F3 | advisory, resolved | kgme/land_io.py:267-273, 298, 304, 464-466 | Verified. Lint runs before the move in the top-folder branch, and a `ValueError` from `read_tracks` or `read_caps` becomes `RedClose`, so it reaches the same exit 1 outcome with the `proven=` token. No test feeds a half-written `[tracks]` or `[caps]` table, so that path is read, not exercised. | None required; a one-line test would pin it. |
| F4 | advisory, resolved | kgme/land_io.py:291-292 | Verified. `completed:` reads `passed or report`, so it keeps the PASS audit's `created:`, and the own-report test asserts 10:02 against the report's 11:00. | None. |
| F5 | advisory | kgme/land_io.py:1-481; kgme/land.py:1-298 | Stands open. `land_io.py` is now 481 lines against ADR-015's ~300, with no file docstring and no docstring on the seven new functions or on `RedClose`. `check_close` also sits in the effects module without a `read_`/`write_`/`run_` name. The builder rejects this under a conductor ruling that I could not find in the files I was given, so I record it and do not weigh the ruling. | Split the close into its own module in a follow-up, and put the gap in `docs/DEBT.md`. |
| F6 | advisory, resolved | kgme/land_io.py:222 | Verified. Every index command runs with `LC_ALL=C` through `run_git`'s `extra_env`, which is merged last and so overrides the caller's locale. | None. |
| F7 | advisory | kgme/land_io.py:229-230 | The wait is measured as total elapsed time, and it is recorded whenever a command took 0.25 s or more, whether or not a retry happened. A slow `git commit` with no lock held would therefore be written to the ledger as time spent "waiting for the index lock". The real post-commit hook backgrounds its work, so this should be rare, but the record exists to be evidence. | Record a wait only when at least one retry fired: set a flag in the `except` branch, and append the elapsed time only when it is set. |

## Verdict

PASS

## Notes

- **Reviewed:** the patch with sha256 prefix `b9f6bf5f1fda8e88`, matching the `.sha` file. I ran nothing; the sandbox is read-only, so every test result here is the builder's statement in AUDIT-0388, not mine.
- **Acceptance 1 (`make check`):** left to the review gate. The report states red before (`3 failed, 56 passed`) and 59 passed after.
- **Acceptance 2 (the next real landing closes in one call):** stated as pending live evidence, which is the only form it can take before the merge. It belongs to the integration review.
- **What 1:** the retry fires only on git's own `index.lock': File exists` message, every 0.25 s for up to 30 s, and then raises as before. Each of `mv`, `add` and `commit` takes the index lock before changing anything, so a retried command cannot run twice.
- **Likely lock holder:** `control/git-hooks/post-commit` starts `kgme sync` in the background on `main`, and that run does `git add logs/ledger`. This is consistent with the handoff's unverified guess.
- **What 2:** one case is not "put back": a handoff left in `done/` by an earlier failed close is linted there and stays there on red. The report states this, and it is where the file was when the call began.
- **What 2, scope of the lint:** `close_findings` lints the closed handoff alone, with the track rules and the caps. Id uniqueness across the tree and the filed review audits are not checked. The report states this choice and scores it 0.4.
- **What 3:** the builder's report is chosen only when exactly one audit added by the merge names the handoff. Two or more (several tasks each adding a report) fall back to the PASS audit, as the handoff words it.
- **Sizes:** `kgme/land.py` is 298 lines, and its new functions are pure. No `TODO`, no `shell=True`, no new dependency, and every subprocess is an argument list.
