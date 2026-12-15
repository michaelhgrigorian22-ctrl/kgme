---
id: AUDIT-0377
type: report
status: final
handoff: HANDOFF-0130:build
author: codex
source: inferred
sources: ["HANDOFF-0130:build", "staged diff sha256 e0f622b42a874d1396d0f5dbd3b53582b6d786190d775520d4a33769f7c0449d"]
tier: 2
created: 2026-12-14T20:09:15-08:00
period: 2026-12-14
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0130:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `e0f622b42a874d1396d0f5dbd3b53582b6d786190d775520d4a33769f7c0449d`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/status.py:126, kgme/status.py:203 | A wait row is cut from the right at `WAIT_CHARS` (160), so the cut takes the command, not the reason. A halt row is 118 characters plus twice the unit name once `why` fills its 50, and every real halt reason in the ledger does (e.g. "cycle 3: F1 has stood blocking for 3 consecutive cycles; …"). A unit of 22 characters or more is therefore cut: `HANDOFF-0130:integration` (24, the unit every crew ends on) gives 166 and loses `<why>"` and the closing backtick; a 30-character unit loses part of the unit name inside the command. The report's "a typical halt row still ends with its whole command" holds only for units of 21 characters or fewer. No test pins a whole command on a long unit. | In `halt_lines`, give `why` what is left of `WAIT_CHARS` after the fixed text and the two unit names, so the reason is cut and the command survives; add a test with a `:integration` unit and a 50-character reason asserting the row ends with `"<why>"` and a backtick. |
| F2 | advisory | kgme/caps.py:1, kgme/status_io.py:1, kgme/status.py:1 | The two new modules open with no docstring, and none of their functions has one (`skill_dates`, `read_git`, `read_merges`, `parse_merges`, `cut`, `instant`, `read_skill_log`, `read_committed`). ADR-015 asks each file to open with purpose, inputs, outputs and side effects. `status.py` and the moved caps code had none at `a95e993` and passed AUDIT-0358 that way, so this is carried debt rather than a regression, but `docs/DEBT.md` has no line for it. | Add a module docstring to `caps.py` (pure, no effects) and `status_io.py` (reads the handoff folder, the ledger and git; writes `docs/STATUS.md`; prints on stderr), or record the gap in `docs/DEBT.md`. |
| F3 | advisory | kgme/status.py:182 | The landings list sorts approvals, `merge` outcomes, land notes and hand merges together and shows the newest five. Acceptance item 3 ("`kgme status` on `main` prints the last three hand merges") fails on live data whenever three or more ledger landings are newer than the third-newest hand merge. Each `kgme land` already gives two rows (the approval and the note). Not run here; it is the integration review's measure. | Before the landing, run `kgme status` on `main` and compare with `git log main --merges --grep=HANDOFF-`; if hand merges are crowded out, reserve rows for them or drop the approval row when a land note covers the same handoff. |
| F4 | advisory | docs/audit/2026-12-14-caps-and-status-follow-ups.md:22 | The report says the diff will be "committed one file per commit". The handoff's Reversibility says one commit per item, with items 1 and 2 moving code only. A per-file commit leaves heads that cannot import (`cli.py` importing `kgme.caps` before `caps.py` lands, or the reverse), and item 1 also folds five calls in `lint.py`, which is more than a move. | Commit per item (or as one commit) so every head imports, and say in the report that item 1 includes the folds that bring lint to 299 lines. |
| F5 | advisory | kgme/status_io.py:70 | "The STATUS path comes from the paths module" is met by `paths.resolve(status.STATUS_PATH, base)`, with the literal still in `status.py`. The builder scored this 0.2 because `paths.py` and `kgme.toml` are not Outputs; that reading is reasonable, but it is not a `paths.status_file(settings, base)` beside `handoff_dir`. | A follow-up that names `kgme/paths.py` and a `[paths]` key, if the stricter reading was meant. |
| F6 | advisory | kgme/caps.py:6, kgme/vault.py:132 | `caps.py` imports the private `_is_instant` from lint, and `vault.read_skill_created` imports `skill_dates` inside the function although no cycle forces it (caps imports lint and frontmatter only). | Rename to a public `is_instant` in lint at the next touch; move the import to the top of `vault.py`. |
| F7 | advisory | kgme/caps.py:119 | A rename line hands the old path's date to the new one at git's default 50% similarity. A skill deleted and a different, half-similar one added in the same commit inherits the old date and stays advisory. The test pins only a pure move. | Use `-M100%` if only pure moves should keep the date, or pin the chosen threshold with a test. |
| F8 | cosmetic | kgme/status_io.py:10 | `say` prints to stderr but is not named by the effects convention (`write_*`). | Rename to `write_stderr` or similar. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/status.py:126, kgme/status.py:203 | A wait row is cut from the right at `WAIT_CHARS` (160), so the cut takes the command, not the reason. A halt row is 118 characters plus twice the unit name once `why` fills its 50, and every real halt reason in the ledger does (e.g. "cycle 3: F1 has stood blocking for 3 consecutive cycles; …"). A unit of 22 characters or more is therefore cut: `HANDOFF-0130:integration` (24, the unit every crew ends on) gives 166 and loses `<why>"` and the closing backtick; a 30-character unit loses part of the unit name inside the command. The report's "a typical halt row still ends with its whole command" holds only for units of 21 characters or fewer. No test pins a whole command on a long unit. | In `halt_lines`, give `why` what is left of `WAIT_CHARS` after the fixed text and the two unit names, so the reason is cut and the command survives; add a test with a `:integration` unit and a 50-character reason asserting the row ends with `"<why>"` and a backtick. |
| F2 | advisory | kgme/caps.py:1, kgme/status_io.py:1, kgme/status.py:1 | The two new modules open with no docstring, and none of their functions has one (`skill_dates`, `read_git`, `read_merges`, `parse_merges`, `cut`, `instant`, `read_skill_log`, `read_committed`). ADR-015 asks each file to open with purpose, inputs, outputs and side effects. `status.py` and the moved caps code had none at `a95e993` and passed AUDIT-0358 that way, so this is carried debt rather than a regression, but `docs/DEBT.md` has no line for it. | Add a module docstring to `caps.py` (pure, no effects) and `status_io.py` (reads the handoff folder, the ledger and git; writes `docs/STATUS.md`; prints on stderr), or record the gap in `docs/DEBT.md`. |
| F3 | advisory | kgme/status.py:182 | The landings list sorts approvals, `merge` outcomes, land notes and hand merges together and shows the newest five. Acceptance item 3 ("`kgme status` on `main` prints the last three hand merges") fails on live data whenever three or more ledger landings are newer than the third-newest hand merge. Each `kgme land` already gives two rows (the approval and the note). Not run here; it is the integration review's measure. | Before the landing, run `kgme status` on `main` and compare with `git log main --merges --grep=HANDOFF-`; if hand merges are crowded out, reserve rows for them or drop the approval row when a land note covers the same handoff. |
| F4 | advisory | docs/audit/2026-12-14-caps-and-status-follow-ups.md:22 | The report says the diff will be "committed one file per commit". The handoff's Reversibility says one commit per item, with items 1 and 2 moving code only. A per-file commit leaves heads that cannot import (`cli.py` importing `kgme.caps` before `caps.py` lands, or the reverse), and item 1 also folds five calls in `lint.py`, which is more than a move. | Commit per item (or as one commit) so every head imports, and say in the report that item 1 includes the folds that bring lint to 299 lines. |
| F5 | advisory | kgme/status_io.py:70 | "The STATUS path comes from the paths module" is met by `paths.resolve(status.STATUS_PATH, base)`, with the literal still in `status.py`. The builder scored this 0.2 because `paths.py` and `kgme.toml` are not Outputs; that reading is reasonable, but it is not a `paths.status_file(settings, base)` beside `handoff_dir`. | A follow-up that names `kgme/paths.py` and a `[paths]` key, if the stricter reading was meant. |
| F6 | advisory | kgme/caps.py:6, kgme/vault.py:132 | `caps.py` imports the private `_is_instant` from lint, and `vault.read_skill_created` imports `skill_dates` inside the function although no cycle forces it (caps imports lint and frontmatter only). | Rename to a public `is_instant` in lint at the next touch; move the import to the top of `vault.py`. |
| F7 | advisory | kgme/caps.py:119 | A rename line hands the old path's date to the new one at git's default 50% similarity. A skill deleted and a different, half-similar one added in the same commit inherits the old date and stays advisory. The test pins only a pure move. | Use `-M100%` if only pure moves should keep the date, or pin the chosen threshold with a test. |
| F8 | cosmetic | kgme/status_io.py:10 | `say` prints to stderr but is not named by the effects convention (`write_*`). | Rename to `write_stderr` or similar. |

## Verdict

PASS

## Notes

- **Reviewed:** sha256 prefix `e0f622b42a874d13`, matching the `.sha` file. Nothing was run; the report's red and green quotes and the task's acceptance check are the builder's evidence, not mine.
- **Closest to blocking:** F1. I held it at advisory because the cut is marked with `…` and at 24 characters only the `<why>` placeholder is lost, but a long task name cuts into the unit name itself.
- **Acceptance coverage:** each What item has a test in the diff.
  - Item 1: caps imports moved in both test files; `lint.py` is 299 lines in the working tree, with no logic change in the folds (the retention and author-folder conditions are equivalent).
  - Item 2: `test_an_unreadable_handoff_and_a_failed_git_call_each_say_one_line`, written after the code and declared not red first.
  - Item 3: `test_a_failed_dating_call_in_a_checkout_exits_2_with_gits_message`.
  - Item 4: `test_a_skill_moved_after_since_keeps_its_first_date`.
  - Item 5: `test_a_hundred_open_handoffs_with_long_units_stay_under_the_reader_cap`.
  - Item 6: `test_a_hand_merge_is_a_landing_and_a_kgme_land_is_listed_once`.
  - Item 7: `test_the_help_lists_status_and_commit`.
  - The eleven-waits test is new; the no-frontmatter refusal relies on the existing test.
- **Checked by hand:**
  - `WORST_CHARS` is 5,665 (228 fixed + 21·141 + 11·161 + 5·141), and the worst line count is 46 against `MAX_LINES` 60.
  - The bound covers the generated body only; `--write` prepends the frontmatter. `docs/STATUS.md` is not a capped kind in `cap_kind`, so the 6,000 is self-imposed.
  - The land dedup matches `land_io.write_merge` (`--no-ff`, proven head as second parent).
  - `read_skill_created` has one production caller (`cli.py:143`), and it catches the new error.
  - Test counts are 13 and 15, as the report says.
- **Decisions for the approval screen:** `OPEN_SHOWN` went from 25 to 20 and `WHY_CHARS` from 80 to 50. Both change values HANDOFF-0121 shipped; the builder scored them 0.3 and did not ask.
- **Side effect of item 2:** `kgme status` in a folder that is not a checkout, or one without a local `main`, now prints one or two stderr lines on every run. That follows from the handoff's wording.
- **Left to the gate:** ruff was not run by the builder or by me, so formatting and line length are `make check`'s to confirm.
- **Scope:** the report is in the staged diff though this task's Outputs do not list it; the handoff's Outputs do.
