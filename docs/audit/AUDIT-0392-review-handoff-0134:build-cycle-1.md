---
id: AUDIT-0392
type: report
status: final
handoff: HANDOFF-0134:build
author: codex
source: inferred
sources: ["HANDOFF-0134:build", "staged diff sha256 be70034d0ca16868fdcfa949e5a24452611a0caf053fd176c1ca55477c057040"]
tier: 2
created: 2026-12-15T00:48:51-08:00
period: 2026-12-15
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0134:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `be70034d0ca16868fdcfa949e5a24452611a0caf053fd176c1ca55477c057040`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/land_io.py:259-265 (with 279-285, 313-318) | On a red close, `write_reopen` restores the handoff at the top from `HEAD` and deletes the `done/` copy. `write_handoff` built that copy from the worktree text, and nothing upstream refuses an unstaged local edit to the handoff: `read_refusal` only catches paths the branch also changed and a non-empty index, and the already-landed path checks neither. An uncommitted edit to a human-authored `docs/handoff/` file is therefore silently lost, where the old code committed it with the close. This contradicts What 2 ("puts the handoff back where it was") and ADR-004. The red-close test asserts only `status: open`, so it cannot see it. | Keep the text read before the move and write it back to the top path after the index is reset; fall back to `HEAD` only when no pre-close text exists (the branch where a previous failed close left the file in `done/`). Add a test: an unstaged edit to the handoff plus a red close leaves the edit byte for byte. |
| F2 | advisory | kgme/land_io.py:218-226 | The index wait is bounded (30 s at 0.25 s) but silent. ADR-015 asks that every retry be "bounded and logged", and ADR-016 treats lock contention as transient with attempts on the ledger. A close that waited 25 s leaves no trace, which is the evidence the handoff's Why had to infer ("likely holder … not verified"). | Record one note per close that waited, with the seconds waited and the git command, through the `noted` callback `run_locked` already holds. One note, not one per poll. |
| F3 | advisory | kgme/land_io.py:308-318 | Lint runs after the handoff is moved and staged, so a red result needs the undo path of F1. `read_tracks` or `read_caps` raising `ValueError` (a half-written `[tracks]` or `[caps]` table) is caught by neither `RedClose` nor `GIT_ERRORS` and would escape `run_locked` with the move staged and no outcome wording. | Compute `closed_text` and `close_findings` before `git mv`, so a red close touches nothing; `write_reopen` then only serves the left-over-from-a-failed-close case. Catch `ValueError` beside `RedClose`. |
| F4 | advisory | kgme/land_io.py:249-256, 278 | With the builder's report chosen, `completed:` now comes from that report's `created:`, which predates the PASS review. In the new test the handoff reads as completed at 11:00 on 12-14, before any review. The handoff specifies only the `report:` field, and the audit states the behaviour, so it is not wrong against the task; it does change what `completed:` means. | Decide in the weekly review whether `completed:` should keep the PASS audit's `created:` while `report:` names the builder's report; if so, pass the PASS audit path to `read_completed`. |
| F5 | advisory | kgme/land_io.py:1-475; kgme/land.py:1, 278-298 | `land_io.py` goes from 414 to 475 lines against ADR-015's ~300, and `land.py` sits at 299. Neither file opens with a docstring and none of the eight new functions has one; this follows the files' existing style, so it is not a regression of this diff, but `write_reopen` and `run_index_git` have side effects a cold reader needs stated. | Split the close (`run_index_git`, `read_merge_of`, `read_added_reports`, `read_report`, `write_reopen`, `write_handoff`, `write_close`) into its own module with a file docstring, in a follow-up; record the gap in `docs/DEBT.md`. |
| F6 | advisory | kgme/land.py:11 | `HELD_INDEX` matches git's English message. `run_git` passes the caller's environment through, so under a non-English `LANG` the retry never fires and the close fails as before. That is a fail-safe direction. | Pass `LC_ALL=C` through `run_git`'s `extra_env` for the index commands. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/land_io.py:259-265 (with 279-285, 313-318) | On a red close, `write_reopen` restores the handoff at the top from `HEAD` and deletes the `done/` copy. `write_handoff` built that copy from the worktree text, and nothing upstream refuses an unstaged local edit to the handoff: `read_refusal` only catches paths the branch also changed and a non-empty index, and the already-landed path checks neither. An uncommitted edit to a human-authored `docs/handoff/` file is therefore silently lost, where the old code committed it with the close. This contradicts What 2 ("puts the handoff back where it was") and ADR-004. The red-close test asserts only `status: open`, so it cannot see it. | Keep the text read before the move and write it back to the top path after the index is reset; fall back to `HEAD` only when no pre-close text exists (the branch where a previous failed close left the file in `done/`). Add a test: an unstaged edit to the handoff plus a red close leaves the edit byte for byte. |
| F2 | advisory | kgme/land_io.py:218-226 | The index wait is bounded (30 s at 0.25 s) but silent. ADR-015 asks that every retry be "bounded and logged", and ADR-016 treats lock contention as transient with attempts on the ledger. A close that waited 25 s leaves no trace, which is the evidence the handoff's Why had to infer ("likely holder … not verified"). | Record one note per close that waited, with the seconds waited and the git command, through the `noted` callback `run_locked` already holds. One note, not one per poll. |
| F3 | advisory | kgme/land_io.py:308-318 | Lint runs after the handoff is moved and staged, so a red result needs the undo path of F1. `read_tracks` or `read_caps` raising `ValueError` (a half-written `[tracks]` or `[caps]` table) is caught by neither `RedClose` nor `GIT_ERRORS` and would escape `run_locked` with the move staged and no outcome wording. | Compute `closed_text` and `close_findings` before `git mv`, so a red close touches nothing; `write_reopen` then only serves the left-over-from-a-failed-close case. Catch `ValueError` beside `RedClose`. |
| F4 | advisory | kgme/land_io.py:249-256, 278 | With the builder's report chosen, `completed:` now comes from that report's `created:`, which predates the PASS review. In the new test the handoff reads as completed at 11:00 on 12-14, before any review. The handoff specifies only the `report:` field, and the audit states the behaviour, so it is not wrong against the task; it does change what `completed:` means. | Decide in the weekly review whether `completed:` should keep the PASS audit's `created:` while `report:` names the builder's report; if so, pass the PASS audit path to `read_completed`. |
| F5 | advisory | kgme/land_io.py:1-475; kgme/land.py:1, 278-298 | `land_io.py` goes from 414 to 475 lines against ADR-015's ~300, and `land.py` sits at 299. Neither file opens with a docstring and none of the eight new functions has one; this follows the files' existing style, so it is not a regression of this diff, but `write_reopen` and `run_index_git` have side effects a cold reader needs stated. | Split the close (`run_index_git`, `read_merge_of`, `read_added_reports`, `read_report`, `write_reopen`, `write_handoff`, `write_close`) into its own module with a file docstring, in a follow-up; record the gap in `docs/DEBT.md`. |
| F6 | advisory | kgme/land.py:11 | `HELD_INDEX` matches git's English message. `run_git` passes the caller's environment through, so under a non-English `LANG` the retry never fires and the close fails as before. That is a fail-safe direction. | Pass `LC_ALL=C` through `run_git`'s `extra_env` for the index commands. |

## Verdict

BLOCK: 1 blocking finding open (F1).

## Notes

- **Reviewed:** sha256 prefix `be70034d0ca16868`, matching `logs/scratch/review-handoff-0134-build.sha`. Nothing was run; the test counts are the builder's, from AUDIT-0388 (3 failed and 56 passed before, 59 passed after).
- **Coverage:** each of the handoff's three red-first tests has a test of the same shape in `tests/test_land.py`.
- **Acceptance 1 (`make check`):** left to the gate; the report does not claim a run.
- **Acceptance 2 (the next real landing closes in one call):** stated as pending in the report. It cannot be shown before the merge, and it belongs to the integration review.
- **What 1:** retrying is safe for the wrapped commands, because `git add`, `mv`, `reset`, `restore` and a path-limited `commit` take the index lock before changing anything. Other git errors and timeouts are raised at once.
- **What 2:** `close_findings` applies the same two rule sets as `kgme lint` (kgme/cli.py:139) to the closed handoff only. It uses the settings loaded before the merge, where `kgme lint` would read the merged `kgme.toml`; that file is protected, so the gap is narrow. The red outcome leads with the `proven=` token and has status `error`, so the second call takes the already-landed path.
- **What 3:** `own_report` falls back to the PASS audit when zero or several added audits name the handoff, and when the head reached `main` without a merge commit, as the handoff says.
- **Deviation from the handoff:** it says to build with proposal 0131 in one workspace; the report says it was built alone on the conductor's direction. I could not verify that direction from the files I read.
- **Landing:** the diff touches `kgme/land.py` and `kgme/land_io.py`, both protected, so it will stop at the approve line as the handoff expects.
