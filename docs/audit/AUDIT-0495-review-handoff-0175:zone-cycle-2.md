---
id: AUDIT-0495
type: report
status: final
handoff: HANDOFF-0175:zone
author: codex
source: inferred
sources: ["HANDOFF-0175:zone", "staged diff sha256 c76f19893b5366d4ceab728b7707e0d025e04896b215a3a405d029b52c9492ee"]
tier: 2
created: 2026-12-28T21:55:26-07:00
period: 2026-12-28
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0175:zone, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `c76f19893b5366d4ceab728b7707e0d025e04896b215a3a405d029b52c9492ee`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/daily.py:21, kgme/daily.py:123, kgme/daily_io.py:153 | `kgme/daily.py` no longer imports `kgme.brief_read`; its imports are `brief` and `capture` only. `read_day` dates each handoff's `completed` with `day_in` and passes the finished ones as `Day.done`, which `_today` lists. `day_in` stays in `kgme/brief_read.py`, is pure, and is called only from `daily_io`. The handoff does not say where the function lives, so the builder's route meets What 1. | None. |
| F2 | advisory | kgme/daily_io.py:149, kgme/brief_read.py:77 | Unchanged and accepted. A plain-date `ts` would keep its day. `events.TS_PATTERN` (kgme/events.py:48) requires a time, milliseconds and an offset on append, so only a hand-written line reaches this. The report now states it under "Two edges to know". | None for this task. |
| F3 | advisory | jobs/daily/run.py:23, jobs/brief/run.py:25 (not in the diff) | Unchanged and deferred. Both job entry points still default to today in the machine's zone. The report names the two one-line changes, but there is still no `docs/DEBT.md` line. | For the integration review: a follow-up handoff or a `docs/DEBT.md` line. |
| F4 | advisory | kgme/daily_io.py:157, kgme/daily_io.py:163 | Unchanged and accepted. A `created` or `completed` with a time but no offset is dropped from the note without a line in `unread`. The report states it. | Optional: an `unread` line for a dated field that names no day. |
| F5 | advisory, resolved | tests/test_day_zone.py | The dead `monkeypatch.setattr(command, "datetime", ...)` line is gone. The default-day test now relies only on `freeze`, which patches `brief_read.datetime`, the name `read_today` reads. | None. |
| F6 | advisory | tests/test_day_zone.py:138 | `test_the_pure_half_imports_no_effects_module` asserts `not hasattr(daily, "brief_read")`. It catches `from kgme import brief_read` but not `from kgme.brief_read import day_in`, nor any other effects module. It is the red-first record of F1, not a general guard. | Optional, for the weekly review: check `daily`'s imported module names against the effects modules instead. |
| F7 | advisory | kgme/daily_io.py:153, kgme/daily.py:63 | What 2 says the handoff's `completed` is dated "in `kgme/daily.py`". It is now dated in `kgme/daily_io.py` and carried to `daily.py` as `Day.done`. This departs from the handoff's wording to satisfy ADR-015 and F1; the note's output is the same. `Day.done` defaults to `()`, so the positional `daily.Day(...)` at tests/test_capture_review.py:159 and `day_of` at tests/test_daily.py:163 still build. | None; the integration review should read What 2 with this in mind. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/daily.py:21, kgme/daily.py:123, kgme/daily_io.py:153 | `kgme/daily.py` no longer imports `kgme.brief_read`; its imports are `brief` and `capture` only. `read_day` dates each handoff's `completed` with `day_in` and passes the finished ones as `Day.done`, which `_today` lists. `day_in` stays in `kgme/brief_read.py`, is pure, and is called only from `daily_io`. The handoff does not say where the function lives, so the builder's route meets What 1. | None. |
| F2 | advisory | kgme/daily_io.py:149, kgme/brief_read.py:77 | Unchanged and accepted. A plain-date `ts` would keep its day. `events.TS_PATTERN` (kgme/events.py:48) requires a time, milliseconds and an offset on append, so only a hand-written line reaches this. The report now states it under "Two edges to know". | None for this task. |
| F3 | advisory | jobs/daily/run.py:23, jobs/brief/run.py:25 (not in the diff) | Unchanged and deferred. Both job entry points still default to today in the machine's zone. The report names the two one-line changes, but there is still no `docs/DEBT.md` line. | For the integration review: a follow-up handoff or a `docs/DEBT.md` line. |
| F4 | advisory | kgme/daily_io.py:157, kgme/daily_io.py:163 | Unchanged and accepted. A `created` or `completed` with a time but no offset is dropped from the note without a line in `unread`. The report states it. | Optional: an `unread` line for a dated field that names no day. |
| F5 | advisory, resolved | tests/test_day_zone.py | The dead `monkeypatch.setattr(command, "datetime", ...)` line is gone. The default-day test now relies only on `freeze`, which patches `brief_read.datetime`, the name `read_today` reads. | None. |
| F6 | advisory | tests/test_day_zone.py:138 | `test_the_pure_half_imports_no_effects_module` asserts `not hasattr(daily, "brief_read")`. It catches `from kgme import brief_read` but not `from kgme.brief_read import day_in`, nor any other effects module. It is the red-first record of F1, not a general guard. | Optional, for the weekly review: check `daily`'s imported module names against the effects modules instead. |
| F7 | advisory | kgme/daily_io.py:153, kgme/daily.py:63 | What 2 says the handoff's `completed` is dated "in `kgme/daily.py`". It is now dated in `kgme/daily_io.py` and carried to `daily.py` as `Day.done`. This departs from the handoff's wording to satisfy ADR-015 and F1; the note's output is the same. `Day.done` defaults to `()`, so the positional `daily.Day(...)` at tests/test_capture_review.py:159 and `day_of` at tests/test_daily.py:163 still build. | None; the integration review should read What 2 with this in mind. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **Reviewed patch:** `logs/scratch/review-handoff-0175-zone.patch`, sha256 prefix `c76f19893b5366d4`, matching the `.sha` file beside it. I ran nothing; the sandbox is read-only, so every statement below is from reading.
- **Test coverage of the What:**

  | What | Test in `tests/test_day_zone.py` |
  |---|---|
  | 1, events in three machine zones | `test_an_event_is_in_the_note_of_its_day_in_his_zone` |
  | 1, a `ts` that is no instant | `test_an_event_whose_ts_is_no_instant_does_not_stop_the_draft` |
  | 2, `created` and `completed`, plain dates included | `test_a_report_and_a_handoff_are_dated_in_his_zone` |
  | 3, default day of both commands | `test_the_default_day_is_today_in_his_zone` |
  | the function itself | `test_the_day_of_a_value` |

- **The nine named tests:** their passing unchanged in Denver and Los Angeles is stated live evidence in the report, not something this diff can show. Neither `tests/test_daily.py` nor `tests/test_capture_review.py` is in the diff.
- **`TZ` handling:** the `machine` fixture sets `TZ`, calls `time.tzset`, and restores both in a `finally`, as the handoff asks.
- **Frontmatter values:** `kgme/frontmatter.py` keeps timestamps as strings, so `day_in` receives the `str` it expects for `created` and `completed`.
- **The `OverflowError` catch in `day_in`:** it returns "no day" for an instant the calendar cannot hold in the zone. That is the handoff's "does not stop the draft", not a swallowed failure.
- **ADR-015 checks:**
  - File lengths are `kgme/daily.py` 265 lines, `kgme/daily_io.py` 290, `kgme/brief_read.py` 243, `tests/test_day_zone.py` 139.
  - New code has no comment, docstring, TODO, subprocess or dependency.
  - `read_today` reads the clock and is named `read_*`.
- **Report:** `AUDIT-0493` is the only use of that id under `docs/`, and the report ends with "How to check it".
- **Scope:** all seven changed files are in the task's Outputs and nothing else is touched.
