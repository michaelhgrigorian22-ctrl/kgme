---
id: AUDIT-0486
type: report
status: final
handoff: HANDOFF-0167:rows
author: codex
source: inferred
sources: ["HANDOFF-0167:rows", "staged diff sha256 62361ab45300e2a70f5a5b6b6778c25272a05e33c1100b0166b263e815606acf"]
tier: 2
created: 2026-12-26T02:29:19-08:00
period: 2026-12-26
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0167:rows, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `62361ab45300e2a70f5a5b6b6778c25272a05e33c1100b0166b263e815606acf`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_extract.py:276-281 | The due check is narrower than the handoff's text for dates as well as times. A date that `date.fromisoformat` reads but that is not `YYYY-MM-DD` (for example `20261020`) has no `T` and is raised as a bad row. The conductor's ruling covers times only, and no test holds the date case. `item_note` only ever writes `YYYY-MM-DD` or a minute with an offset, so no row KGME wrote is affected. | Extend the recorded ruling to say a due date is `YYYY-MM-DD` only, or add one test that holds it. No code change. |
| F2 | advisory | kgme/intake.py:213-217 | `check_shape` splits lines on `\n` and `\r` only. If the standard-library mail parser also breaks lines on form feed and similar characters, as I believe but could not run here, a `Subject:` header placed after one inside another header's line would escape the limit. The existing `content-` limit has the same gap, so this diff does not introduce it. | For the weekly review: confirm the parser's behaviour, then refuse those bytes in `check_shape` or split on them, for both limits at once. |
| F3 | advisory | kgme/intake_extract.py:300 | The file is now at 300 lines, the ADR-015 bound, after this diff added 12. `kgme/intake.py` is at 296. The next addition to either goes over. | Plan a split along an existing seam (the injection classifier's constants and functions are one) before the next handoff that touches the file. |
| F4 | advisory | kgme/intake_extract.py:273 | The four routes are written out a third time as a literal; `ROUTES` and the keys of `STATUSES` in `kgme/intake_file.py:8-11` are the other two. `intake_file` imports `intake_extract`, so the constant cannot be imported the other way as things stand. | Move `ROUTES` into `intake_extract` and have `intake_file` read it from there, in a later handoff. |
| F5 | cosmetic | kgme/intake_file.py:115-119 | `list_lines` tests `skipped` in two nested `if`s where one conditional would do. The report already names this. | Fold into one `if`/`elif`, or leave it; the output is the same. |

## Verdict

PASS

## Reviewer text

Reading is finished; the last check was how `kgme/commands/intake.py` uses the restored state, and nothing there changes the verdict.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_extract.py:276-281 | The due check is narrower than the handoff's text for dates as well as times. A date that `date.fromisoformat` reads but that is not `YYYY-MM-DD` (for example `20261020`) has no `T` and is raised as a bad row. The conductor's ruling covers times only, and no test holds the date case. `item_note` only ever writes `YYYY-MM-DD` or a minute with an offset, so no row KGME wrote is affected. | Extend the recorded ruling to say a due date is `YYYY-MM-DD` only, or add one test that holds it. No code change. |
| F2 | advisory | kgme/intake.py:213-217 | `check_shape` splits lines on `\n` and `\r` only. If the standard-library mail parser also breaks lines on form feed and similar characters, as I believe but could not run here, a `Subject:` header placed after one inside another header's line would escape the limit. The existing `content-` limit has the same gap, so this diff does not introduce it. | For the weekly review: confirm the parser's behaviour, then refuse those bytes in `check_shape` or split on them, for both limits at once. |
| F3 | advisory | kgme/intake_extract.py:300 | The file is now at 300 lines, the ADR-015 bound, after this diff added 12. `kgme/intake.py` is at 296. The next addition to either goes over. | Plan a split along an existing seam (the injection classifier's constants and functions are one) before the next handoff that touches the file. |
| F4 | advisory | kgme/intake_extract.py:273 | The four routes are written out a third time as a literal; `ROUTES` and the keys of `STATUSES` in `kgme/intake_file.py:8-11` are the other two. `intake_file` imports `intake_extract`, so the constant cannot be imported the other way as things stand. | Move `ROUTES` into `intake_extract` and have `intake_file` read it from there, in a later handoff. |
| F5 | cosmetic | kgme/intake_file.py:115-119 | `list_lines` tests `skipped` in two nested `if`s where one conditional would do. The report already names this. | Fold into one `if`/`elif`, or leave it; the output is the same. |

## Verdict

PASS

## Notes

- **Patch reviewed:** sha256 prefix `62361ab45300e2a7`, matching the `.sha` file beside it.
- **Not run:** the sandbox is read-only, so I did not run pytest, ruff or `make check`. Red-before and green-after rest on the report's word.
- **Test count:** the parametrised cases in `tests/test_intake_rows.py` add up to 124, which matches the report's "124 of 124".
- **Long subject:** `MAX_SUBJECT = 2_000` sits under `MAX_PART_HEADER`. The head is cut at the first blank line before folds are joined, the comparison is strictly greater, and the `ValueError` text is unchanged. The `content-` limit still covers the whole message.
- **Bad item note:** `item_from_note` raises on fewer than five parts, an unknown route and a bad due, all before any state is touched. A dropped item with a bad due therefore never reaches `put_dropped`.
- **Counting:** `restore_notes` and `restore_choices` return their counts, and both check the item first and parse second, which is what gives the second ruling. `restore` overwrites `state["skipped"]` on every call and reads `last_run` with `.get`.
- **List line:** both forms of the `skipped:` line match the handoff's text exactly and come last.
- **State file:** `skipped` is written to `state.json` by later `write_state` calls. `read_state` accepts any keys and `restore` recomputes the count on every read, so a stale count cannot survive. The ledger is not written by any changed line.
- **Due ruling:** the T-and-offset rule protects `route_of`, where a due time without an offset would raise `TypeError` when subtracted from `now`. That is not a `ValueError`, so it would not be skipped.
- **ADR-015:** the new code has no comment, docstring, TODO, subprocess or dependency. The changed functions are logic on a passed-in state, with effects left in `read_restored` and `intake_io`. By my count the longest new line is 99 characters. The test file is 399 lines, against 392 and 526 for its committed neighbours, so I did not raise it.
- **Acceptance:** every bullet under "Tests, red first" has at least one test. Acceptance item 1 (`make check`) and item 2 (judged by the conductor) belong to the integration review; this task's own check is the pytest command above.
- **Report AUDIT-0485:** it ends with "How to check it", states both rulings, and says plainly that the first round's failure is not known. I found nothing in it that contradicts the diff.
