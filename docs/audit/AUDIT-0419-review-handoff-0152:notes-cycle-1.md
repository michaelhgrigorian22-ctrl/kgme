---
id: AUDIT-0419
type: report
status: final
handoff: HANDOFF-0152:notes
author: codex
source: inferred
sources: ["HANDOFF-0152:notes", "staged diff sha256 2a57dd0189b4fb0d0179952bd30b339c8e9551073d5615751a2f72d2e5fcf0c2"]
tier: 2
created: 2026-12-25T15:17:05-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0152:notes, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `2a57dd0189b4fb0d0179952bd30b339c8e9551073d5615751a2f72d2e5fcf0c2`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/desk_notes.py:1-385; tests/test_desk_notes.py:1-424 | Both files exceed ADR-015's "under ~300 lines" (385 and 424). The handoff's "one file, standard library only" rules out splitting the module, so this is a tension between the handoff and the ADR, not a defect of the diff. | Record the exception in the audit's Decisions table. If the module grows, split the test file by concern (notes and cards, facts, safety and errors). |
| F2 | advisory | kgme/desk_notes.py:227-234 | Every `kgme.land` outcome with status `ok` whose summary does not start with `undo ` is reported as "landed". The real ledger holds `ok` outcomes that say "already landed: …" (2026-12.jsonl line 6785), so a repeated `kgme land` announces the landing a second time. A failed undo (`undo HANDOFF-x: not undone…`, status `error`) reads "had a landing end in an error". | Skip `ok` summaries that start with `already landed`, and word an `undo ` summary with status `error` as a failed undo. Add one test row for each. |
| F3 | advisory | kgme/desk_notes.py:180-188, 334-335 | Papers are keyed by file stem and scanned in `PAPER_FOLDERS` order, last one wins. If the same file name sits in two folders, the `archive/` or `done/` copy hides the open one and its status is the one recorded. No such pair exists among the 2026-12-24/25 handoffs I checked. | Key by `paper.id`, or keep the first folder's copy. One test with the same stem in `docs/handoff/` and `archive/`. |
| F4 | advisory | kgme/desk_notes.py:93-97, 338-340 | A missing `notes/` or `1-working/` folder reads as empty, and the seen lists are then cut down to what is present. If Desk is briefly absent (renamed, unmounted), every live note and stuck card is shown again on the next turn. An unreadable folder does not have this problem, because it raises and nothing is written. | Leave `seen[kind]` untouched when the folder does not exist. |
| F5 | advisory | tests/test_desk_notes.py:387-398, 401-413 | `test_a_stdin_that_never_closes_is_given_up_in_two_seconds` asserts `spent < 10`, not 2. `test_a_large_board…` asserts a 2-second wall clock on a subprocess, which can fail on a loaded machine during `make check` for reasons outside the code. | Rename the first test or tighten it to about 3 seconds. Give the second the same slack, or measure inside the process. |
| F6 | advisory | kgme/desk_notes.py:357-360, 315-341 | Two effects are not named as ADR-015 asks: the delete of a broken seen file is an inline `.unlink()` inside `run_hook`, and `read_turn` mixes the seen-state logic with its reads. A grep for `write_*` does not list the delete. | Move the delete into a `write_forgotten(path)` helper. Optionally split `read_turn` into a pure function that takes the notes, cards, papers and events already read. |
| F7 | advisory | docs/audit/2026-12-25-chats-hear-each-other.md:77; kgme/desk_notes.py:316-318 | The report's Pending 4 covers the `cwd` risk. It does not cover a second one: AUDIT-0186 line 118 found `platform` absent on the tool-hook path. If that holds for `pre_llm_call`, the cron check never fires and cron turns get the block and a seen file. That is harmless, but it is not the behaviour the report states. | Add "check that `extra.platform` is present" to Pending 4, to be confirmed in acceptance step 2 or 3. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/desk_notes.py:1-385; tests/test_desk_notes.py:1-424 | Both files exceed ADR-015's "under ~300 lines" (385 and 424). The handoff's "one file, standard library only" rules out splitting the module, so this is a tension between the handoff and the ADR, not a defect of the diff. | Record the exception in the audit's Decisions table. If the module grows, split the test file by concern (notes and cards, facts, safety and errors). |
| F2 | advisory | kgme/desk_notes.py:227-234 | Every `kgme.land` outcome with status `ok` whose summary does not start with `undo ` is reported as "landed". The real ledger holds `ok` outcomes that say "already landed: …" (2026-12.jsonl line 6785), so a repeated `kgme land` announces the landing a second time. A failed undo (`undo HANDOFF-x: not undone…`, status `error`) reads "had a landing end in an error". | Skip `ok` summaries that start with `already landed`, and word an `undo ` summary with status `error` as a failed undo. Add one test row for each. |
| F3 | advisory | kgme/desk_notes.py:180-188, 334-335 | Papers are keyed by file stem and scanned in `PAPER_FOLDERS` order, last one wins. If the same file name sits in two folders, the `archive/` or `done/` copy hides the open one and its status is the one recorded. No such pair exists among the 2026-12-24/25 handoffs I checked. | Key by `paper.id`, or keep the first folder's copy. One test with the same stem in `docs/handoff/` and `archive/`. |
| F4 | advisory | kgme/desk_notes.py:93-97, 338-340 | A missing `notes/` or `1-working/` folder reads as empty, and the seen lists are then cut down to what is present. If Desk is briefly absent (renamed, unmounted), every live note and stuck card is shown again on the next turn. An unreadable folder does not have this problem, because it raises and nothing is written. | Leave `seen[kind]` untouched when the folder does not exist. |
| F5 | advisory | tests/test_desk_notes.py:387-398, 401-413 | `test_a_stdin_that_never_closes_is_given_up_in_two_seconds` asserts `spent < 10`, not 2. `test_a_large_board…` asserts a 2-second wall clock on a subprocess, which can fail on a loaded machine during `make check` for reasons outside the code. | Rename the first test or tighten it to about 3 seconds. Give the second the same slack, or measure inside the process. |
| F6 | advisory | kgme/desk_notes.py:357-360, 315-341 | Two effects are not named as ADR-015 asks: the delete of a broken seen file is an inline `.unlink()` inside `run_hook`, and `read_turn` mixes the seen-state logic with its reads. A grep for `write_*` does not list the delete. | Move the delete into a `write_forgotten(path)` helper. Optionally split `read_turn` into a pure function that takes the notes, cards, papers and events already read. |
| F7 | advisory | docs/audit/2026-12-25-chats-hear-each-other.md:77; kgme/desk_notes.py:316-318 | The report's Pending 4 covers the `cwd` risk. It does not cover a second one: AUDIT-0186 line 118 found `platform` absent on the tool-hook path. If that holds for `pre_llm_call`, the cron check never fires and cron turns get the block and a seen file. That is harmless, but it is not the behaviour the report states. | Add "check that `extra.platform` is present" to Pending 4, to be confirmed in acceptance step 2 or 3. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `2a57dd0189b4fb0d`, which matches the `.sha` file. I ran nothing; the report's "42 passed" is the builder's claim. The file does hold 42 test cases by my count.
- **Docstrings:** none, and none asked for. ADR-034 (accepted) amends ADR-015 on this point, so the prompt's docstring criterion does not apply.
- **`kgme yes` safety (What 5):** I traced it against `kgme/yes.py`.
  - A message that starts with the block yields no parts.
  - Anywhere else, `before_opening` cuts the message at `[IMPORTANT:`, so nothing in the block can count as his words.
  - Every outside string (note sender, recipient, body, title, status, card name, role) passes through `plain`, which removes ASCII and full-width brackets, newlines and non-printing characters.
  - `INTERNAL NOTIFICATION` is lowered after the non-printing characters are removed, so a zero-width character cannot split it past the check.
- **Ledger shapes match the real record:** `job: "agent:run"`, `key: "agent:build.builder"`, the handoff id inside the intent summary, `actor: "kgme.land"` with `job: "land:HANDOFF-NNNN"`, and `undo HANDOFF-NNNN: …` summaries from `kgme/land_undo.py:143`.
- **Hook payload:** `profile`, `session_id`, `cwd` and `extra` are in the payload per AUDIT-0186 line 40. The `{"context": …}` output shape is not confirmed anywhere in this repository; acceptance step 3 is what proves it.
- **Cap:** the count suffix is reserved at its longest before any line is added, so the block cannot pass 1,500 characters. The longest single line (about 750 characters) always fits after the opening, so a note cannot be starved for being too long.
- **Handoff's seven tests:** each has a test here. Acceptance items 2 and 3 are live steps for the conductor after landing, and the report lists them under Pending. Item 1 (`make check`) is not evidenced in this diff; the report defers ruff to the gate.
- **Silent by design:** What 7 overrides ADR-015's "errors fail loudly", so a dead hook looks the same as a quiet day. That is accepted for this task and worth a line in `docs/DEBT.md` at integration.
