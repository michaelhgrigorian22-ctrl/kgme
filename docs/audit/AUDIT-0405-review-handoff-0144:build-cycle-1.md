---
id: AUDIT-0405
type: report
status: final
handoff: HANDOFF-0144:build
author: codex
source: inferred
sources: ["HANDOFF-0144:build", "staged diff sha256 b02028c9b48d275b1641221e098fd2ce0ed598d16edd28b452a03b8f834128f0"]
tier: 2
created: 2026-12-23T03:07:20-08:00
period: 2026-12-23
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0144:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `b02028c9b48d275b1641221e098fd2ce0ed598d16edd28b452a03b8f834128f0`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/yes_io.py:113 | A yes can be replayed from one old message. `run_yes` records an approval whenever a message under 24 hours old holds the quote, and never checks whether that message already served the same act and id. The freshness rules (`on_record(..., after=since)` at kgme/land_io.py:178 and `after=landing.id` at kgme/land_undo.py:48) compare the id of the ledger line, which the caller controls, not the time of his message. Sequence: he says yes to a budget change at 10:00, it lands, and he undoes it at 12:00. A second `kgme yes land <id>` with the 10:00 quote writes a new approval dated after the undo, and the held key lands again on new branch commits. `test_a_yes_to_land_does_not_outlive_an_undo` states the property but only covers an approval line written before the undo. | In `run_yes`, refuse a message that an approval with the same key already cites (`message=<where>/<id>:`), or refuse a message older than the event the yes answers (last undo for `land`, the landing for `undo`). Add the replay case to tests/test_yes.py or tests/test_land_undo.py. |
| F2 | advisory | kgme/commit.py:169 | A yes names an id, not a content. For `accept`, `check_adr` returns clean once `acceptable` is set, so the accepting commit may also change the ADR's body. `accepting` also treats a file absent from HEAD as `proposed`, so an ADR never committed as proposed can go in already accepted. For `land`, one yes covers every later diff of that handoff until an undo. The handoff asks only that the yes name the handoff, so this is inside the letter of What 3 and 7. | For the weekly review: let the accepting commit change only the status line of a committed proposed ADR, and consider recording the diff sha in a `land` yes. |
| F3 | advisory | kgme/yes.py:86 | What 4 says a carried-over context block never counts. `his_parts` counts the text after the last blank or bracketed line of a message that opens with the context header, on an unverified guess at how Hermes joins the interrupted reply to his words. If Hermes puts his text straight after the assistant's last paragraph with no blank line, that paragraph is matched as his. The report's claim that a wrong assumption refuses a real yes does not hold for this one. | Check the real format when the databases are readable (already listed under Not verified). Until then the safe form is to count only text after a bracketed end line, or nothing from such a message. |
| F4 | advisory | kgme/land.py:220 | `kgme/land.py` is 472 lines and `kgme/land_io.py` is 566, against ADR-015's roughly 300. This diff adds about 175 and 85. The limit and sheet functions (`flatten` to `sheet_text`) are one concept of their own. The report says so, and the Outputs name no file to hold them. | A follow-up handoff that names `kgme/land_sheet.py` (and an io twin) and moves the block unchanged. |
| F5 | advisory | kgme/yes_io.py:105 | A refusal for a builder marker or a malformed request returns before any ledger write. ADR-015 asks that every failure be a ledger event, and a builder session trying to record his yes is one worth seeing. | Append the same refused outcome on that path, without the quote. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/yes_io.py:113 | A yes can be replayed from one old message. `run_yes` records an approval whenever a message under 24 hours old holds the quote, and never checks whether that message already served the same act and id. The freshness rules (`on_record(..., after=since)` at kgme/land_io.py:178 and `after=landing.id` at kgme/land_undo.py:48) compare the id of the ledger line, which the caller controls, not the time of his message. Sequence: he says yes to a budget change at 10:00, it lands, and he undoes it at 12:00. A second `kgme yes land <id>` with the 10:00 quote writes a new approval dated after the undo, and the held key lands again on new branch commits. `test_a_yes_to_land_does_not_outlive_an_undo` states the property but only covers an approval line written before the undo. | In `run_yes`, refuse a message that an approval with the same key already cites (`message=<where>/<id>:`), or refuse a message older than the event the yes answers (last undo for `land`, the landing for `undo`). Add the replay case to tests/test_yes.py or tests/test_land_undo.py. |
| F2 | advisory | kgme/commit.py:169 | A yes names an id, not a content. For `accept`, `check_adr` returns clean once `acceptable` is set, so the accepting commit may also change the ADR's body. `accepting` also treats a file absent from HEAD as `proposed`, so an ADR never committed as proposed can go in already accepted. For `land`, one yes covers every later diff of that handoff until an undo. The handoff asks only that the yes name the handoff, so this is inside the letter of What 3 and 7. | For the weekly review: let the accepting commit change only the status line of a committed proposed ADR, and consider recording the diff sha in a `land` yes. |
| F3 | advisory | kgme/yes.py:86 | What 4 says a carried-over context block never counts. `his_parts` counts the text after the last blank or bracketed line of a message that opens with the context header, on an unverified guess at how Hermes joins the interrupted reply to his words. If Hermes puts his text straight after the assistant's last paragraph with no blank line, that paragraph is matched as his. The report's claim that a wrong assumption refuses a real yes does not hold for this one. | Check the real format when the databases are readable (already listed under Not verified). Until then the safe form is to count only text after a bracketed end line, or nothing from such a message. |
| F4 | advisory | kgme/land.py:220 | `kgme/land.py` is 472 lines and `kgme/land_io.py` is 566, against ADR-015's roughly 300. This diff adds about 175 and 85. The limit and sheet functions (`flatten` to `sheet_text`) are one concept of their own. The report says so, and the Outputs name no file to hold them. | A follow-up handoff that names `kgme/land_sheet.py` (and an io twin) and moves the block unchanged. |
| F5 | advisory | kgme/yes_io.py:105 | A refusal for a builder marker or a malformed request returns before any ledger write. ADR-015 asks that every failure be a ledger event, and a builder session trying to record his yes is one worth seeing. | Append the same refused outcome on that path, without the quote. |

## Verdict

BLOCK 1

## Notes

- **Reviewed:** the patch at `logs/scratch/review-handoff-0144-build.patch`, sha256 prefix b02028c9b48d275b as given. I did not recompute the hash, and ran no tests (read-only sandbox).
- **Tests against the handoff:** each of the seven "Tests, red first" bullets has a test in the diff. The report does not state the red-before and green-after result of the acceptance check or of `make check`. Acceptance step 2 is stated as pending the landing.
- **Docstrings:** the new modules carry none. I raised no finding because ADR-034 withdraws ADR-015's docstring clauses and the existing `kgme/land.py` follows it.
- **Other ADR-015 points:** no `shell=True`, no TODO, no new dependency, and git runs through `run_git` argument lists.
- **Checked and found sound:**
  - Undo refuses a staged index through `merge_rules.is_quiet`, so the bare `git commit` and `reset --merge` in `write_revert` cannot take or lose his staged work.
  - The `@model` suffix on second-review hashes is read only by the same-diff halt.
  - `tier1_paths`, `[providers]`, `max_budget_usd` and `slice_budget` in the real `kgme.toml` all match `held_keys`.
  - The Hermes connection is opened `mode=ro` with `query_only`.
- **Carried in the report, not re-raised:**
  - ADR-040 §2's "one reviewer as capable as the builder" is not enforced.
  - The Hermes schema (`display_kind`, `_compressed_summary`, the `source` values) is assumed from fixtures. A wrong column name fails closed. A subagent session stored with source `local` would not, and that belongs in the same live check as F3.
- **Naming:** `approve_line` now prints the second-review command under its old name because `tests/test_land_after.py` reads it. Stated in the report.
