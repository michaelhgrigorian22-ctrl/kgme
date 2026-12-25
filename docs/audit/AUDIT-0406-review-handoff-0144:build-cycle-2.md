---
id: AUDIT-0406
type: report
status: final
handoff: HANDOFF-0144:build
author: codex
source: inferred
sources: ["HANDOFF-0144:build", "staged diff sha256 093c112ee04a1d30035f433a16e72e822d2db4a3d3871aec13f9311881de2ff2"]
tier: 2
created: 2026-12-23T03:27:05-08:00
period: 2026-12-23
review_cycle: 2
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F2, F3]
---

# Review of HANDOFF-0144:build, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `093c112ee04a1d30035f433a16e72e822d2db4a3d3871aec13f9311881de2ff2`. Verdict **BLOCK**: blocking 2, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | The replay is closed. `read_since` raises the floor from "24 hours ago" to the time of the last event the yes answers (`land.answered`: the last undo for `land`, the last landing or undo for `undo`), and `yes.is_his` refuses any message older than that. The approval line must also be newer than the same event (kgme/land_io.py:177, kgme/land_undo.py:48). Cycle 1's sequence (yes at 10:00, landed, undone at 12:00, same quote again) is now refused. The three named tests state the property for both acts and for one yes per undo. | None. |
| F2 | blocking | kgme/commit.py:169 | Unchanged, as the disposition says. A yes names an id, not a content: the accepting commit may also change the ADR's body, a never-committed ADR can go in already accepted on a yes, and one `land` yes covers every later diff of that handoff until an undo. Inside the letter of What 3 and 7, and now in the report's Gaps. | For the weekly review: let the accepting commit change only the status line of a committed proposed ADR, and consider recording the diff sha in a `land` yes. |
| F3 | blocking | kgme/yes.py:77 | Behaviour unchanged. `after_context` still counts the text after the last blank or bracketed line of an interrupted-response message as his, on an unverified guess at how Hermes joins them. The report is corrected: it now says this assumption fails open and that a real message must be looked at first. | Check one real message before acceptance step 2 relies on a yes from an interrupted-response message. Until then the safe form is to count only text after a bracketed end line. |
| F4 | advisory | kgme/land.py:220 | Unchanged. `kgme/land.py` is 472 lines and `kgme/land_io.py` 566, against ADR-015's roughly 300. The Outputs name no file to split into; it is in the report's Gaps. | A follow-up handoff that names `kgme/land_sheet.py` (and an io twin) and moves `flatten` to `sheet_text` unchanged. |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Every exit of `run_yes` that is not an approval now goes through one `refuse`, which appends a refused outcome before returning. That covers the builder marker, a malformed request (under `yes:malformed`), no matching message and a quote that does not fit. No refusal text carries the quote: `yes.problem` and `capture.check_words` messages name only the act, the clipped id or the rule. | None. |
| F6 | advisory | kgme/review.py:113 | The diff moves `same_model`, the test that a reviewer is not the builder and that two reviewers differ, from `kgme/land.py` (protected) to `kgme/review.py` (not protected). A later diff that loosens it lands on one PASS. `land.py` already leaned on unprotected `review` tokens, so this widens an existing gap rather than opening one. | Keep the predicate in a protected file (`review.py` cannot import `land.py` without a cycle, so a small protected module or a copy in `land.py`), or add `kgme/review.py` to `PROTECTED_FILES`. |
| F7 | advisory | kgme/land_undo.py:88 | Undo is a revert of the merge, as What 5 asks, so the landed head stays an ancestor of `main`. After an undo, `kgme land` on the same head answers "already landed" and exits 0 (kgme/land_io.py:523). On a head with new commits it merges only those commits, and the reverted changes do not come back. Nothing unreviewed lands, but a fixed branch cannot be re-landed whole. This is reasoned from git's merge rules, not run. | For the weekly review: have `kgme land` see an undone head and say so, and state the re-landing route (revert the revert, or a fresh branch) in the sheet's Undo section or a reader. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | The replay is closed. `read_since` raises the floor from "24 hours ago" to the time of the last event the yes answers (`land.answered`: the last undo for `land`, the last landing or undo for `undo`), and `yes.is_his` refuses any message older than that. The approval line must also be newer than the same event (kgme/land_io.py:177, kgme/land_undo.py:48). Cycle 1's sequence (yes at 10:00, landed, undone at 12:00, same quote again) is now refused. The three named tests state the property for both acts and for one yes per undo. | None. |
| F2 | advisory | kgme/commit.py:169 | Unchanged, as the disposition says. A yes names an id, not a content: the accepting commit may also change the ADR's body, a never-committed ADR can go in already accepted on a yes, and one `land` yes covers every later diff of that handoff until an undo. Inside the letter of What 3 and 7, and now in the report's Gaps. | For the weekly review: let the accepting commit change only the status line of a committed proposed ADR, and consider recording the diff sha in a `land` yes. |
| F3 | advisory | kgme/yes.py:77 | Behaviour unchanged. `after_context` still counts the text after the last blank or bracketed line of an interrupted-response message as his, on an unverified guess at how Hermes joins them. The report is corrected: it now says this assumption fails open and that a real message must be looked at first. | Check one real message before acceptance step 2 relies on a yes from an interrupted-response message. Until then the safe form is to count only text after a bracketed end line. |
| F4 | advisory | kgme/land.py:220 | Unchanged. `kgme/land.py` is 472 lines and `kgme/land_io.py` 566, against ADR-015's roughly 300. The Outputs name no file to split into; it is in the report's Gaps. | A follow-up handoff that names `kgme/land_sheet.py` (and an io twin) and moves `flatten` to `sheet_text` unchanged. |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Every exit of `run_yes` that is not an approval now goes through one `refuse`, which appends a refused outcome before returning. That covers the builder marker, a malformed request (under `yes:malformed`), no matching message and a quote that does not fit. No refusal text carries the quote: `yes.problem` and `capture.check_words` messages name only the act, the clipped id or the rule. | None. |
| F6 | advisory | kgme/review.py:113 | The diff moves `same_model`, the test that a reviewer is not the builder and that two reviewers differ, from `kgme/land.py` (protected) to `kgme/review.py` (not protected). A later diff that loosens it lands on one PASS. `land.py` already leaned on unprotected `review` tokens, so this widens an existing gap rather than opening one. | Keep the predicate in a protected file (`review.py` cannot import `land.py` without a cycle, so a small protected module or a copy in `land.py`), or add `kgme/review.py` to `PROTECTED_FILES`. |
| F7 | advisory | kgme/land_undo.py:88 | Undo is a revert of the merge, as What 5 asks, so the landed head stays an ancestor of `main`. After an undo, `kgme land` on the same head answers "already landed" and exits 0 (kgme/land_io.py:523). On a head with new commits it merges only those commits, and the reverted changes do not come back. Nothing unreviewed lands, but a fixed branch cannot be re-landed whole. This is reasoned from git's merge rules, not run. | For the weekly review: have `kgme land` see an undone head and say so, and state the re-landing route (revert the revert, or a fresh branch) in the sheet's Undo section or a reader. |

## Verdict

PASS

## Notes

- **Reviewed:** the patch with sha256 prefix `093c112ee04a1d30`, matching the `.sha` file beside it.
- **Not run:** pytest and `make check`, because the sandbox is read-only. Red-before and green-after for the three acceptance files rests on the builder's statement.
- **Docstrings:** the new files carry none. ADR-034 removes that clause of ADR-015, so this is not a finding.
- **Other ADR-015 points:** no `shell=True`, no TODO, subprocesses are argument lists, and the only new imports are standard library (`sqlite3`, `pwd`, `tomllib`, `ast`, `itertools`).
- **Tests, red first:** each of the seven bullets has a test.
  - One PASS, two from one model, two from two models with the sheet: `tests/test_land_two.py`.
  - Landing rules judged by `main`'s copy: `test_a_diff_that_edits_the_landing_rules_is_judged_by_the_copy_on_main`.
  - Budget change with no yes: the `HELD` cases.
  - Assistant-only quote, generated notice, 25 hours old: the `REFUSED` cases in `tests/test_yes.py`.
  - Undo restores the tree, and a conflict changes nothing: `tests/test_land_undo.py`.
  - ADR accepted with no yes and no landed handoff: the `nothing` case in `tests/test_commit.py`.
  - Databases unchanged and only the quote on the ledger: `test_the_databases_are_unchanged_by_a_read` and `test_his_words_are_recorded_with_the_message_id`.
- **Acceptance step 2** (a live landing and undo from chat) is pending by design and belongs to the integration review.
- **Signature changes:** `commit_io.read_facts` has one caller and it is updated. `land.approve_note` is removed with no remaining reference.
- **Small gap, no row:** `kgme land undo` with a malformed id returns before any ledger write (kgme/land_undo.py:142), the same shape F5 fixed in `kgme yes`.
- **Unverified live-path risk:** `yes_io.read_connection` opens the database with `mode=ro`. If Hermes has closed cleanly and removed its `-wal` and `-shm` files, SQLite may refuse a read-only open of a WAL database. That would refuse a real yes, never invent one, and Hermes is running whenever the conductor calls it. Worth a look alongside the F3 format check.
