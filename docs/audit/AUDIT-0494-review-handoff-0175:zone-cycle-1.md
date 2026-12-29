---
id: AUDIT-0494
type: report
status: final
handoff: HANDOFF-0175:zone
author: codex
source: inferred
sources: ["HANDOFF-0175:zone", "staged diff sha256 ad3ca48478a0b5a1e598a7d5e3029c992dc9ca8df9ce9b50f858da1f5b685ad2"]
tier: 2
created: 2026-12-28T21:41:49-07:00
period: 2026-12-28
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0175:zone, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `ad3ca48478a0b5a1e598a7d5e3029c992dc9ca8df9ce9b50f858da1f5b685ad2`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/daily.py:21, kgme/daily.py:123, kgme/brief_read.py:76 | `kgme/daily.py` is the pure half (its header says "Side effects: none") and now imports `kgme.brief_read`, an effects module whose header says it reads files, the ledger, the clock and the zone database. ADR-015 says logic modules import nothing from the effects layer. The handoff's "one pure function" also sits in that effects module. No test catches this: `tests/test_smoke.py:50` checks `paths` only. | Move `day_in` into `kgme/daily.py`, which is in the Outputs, already imports `brief` and `tzinfo`, and would reach about 276 lines. Call `daily.day_in` from `daily_io.read_day` and from `_today`, drop the `brief_read` import from `daily.py`, and point `test_the_day_of_a_value` at `daily.day_in`. `read_today` stays in `brief_read`. |
| F2 | advisory | kgme/daily_io.py:149, kgme/brief_read.py:77 | What 1 says a `ts` that is no instant belongs to no day. `day_in` gives a plain-date `ts` such as `2026-10-22` that day, because the plain-date branch written for `created` and `completed` also applies to events. `events.validate` refuses such a `ts` on append, so only a hand-written ledger line reaches it, and the old code behaved the same. | Either leave it and say so in the report, or have `read_day` count an event only when `brief.due_instant(e["ts"])` is not None. |
| F3 | advisory | jobs/daily/run.py:23, jobs/brief/run.py:25 (not in the diff) | Both job entry points still default to today in the machine's zone, so a scheduled run with the Mac away from Pacific can still pick the wrong day. They are outside this task's Outputs and the report says so, but the gap is recorded only in the report, where `CLAUDE.md` asks for `docs/DEBT.md`. | For the integration review: add the two one-line changes in a follow-up handoff, or add a `docs/DEBT.md` line. |
| F4 | advisory | kgme/daily_io.py:157, kgme/daily.py:123 | A `created` or `completed` with a time but no offset used to count by its first ten characters and is now dropped from the note without a line in `unread`. The report discloses the change, and the schema asks for the offset. | Optionally add an `unread` line for a dated field that names no day, so the drop shows in "Problems and solutions". |
| F5 | advisory | tests/test_day_zone.py:112 | `monkeypatch.setattr(command, "datetime", brief_read.datetime, raising=False)` patches a name the command modules no longer have. It was needed only for the red run and now does nothing. | Delete the line once green, or keep it as the record of the red run. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/daily.py:21, kgme/daily.py:123, kgme/brief_read.py:76 | `kgme/daily.py` is the pure half (its header says "Side effects: none") and now imports `kgme.brief_read`, an effects module whose header says it reads files, the ledger, the clock and the zone database. ADR-015 says logic modules import nothing from the effects layer. The handoff's "one pure function" also sits in that effects module. No test catches this: `tests/test_smoke.py:50` checks `paths` only. | Move `day_in` into `kgme/daily.py`, which is in the Outputs, already imports `brief` and `tzinfo`, and would reach about 276 lines. Call `daily.day_in` from `daily_io.read_day` and from `_today`, drop the `brief_read` import from `daily.py`, and point `test_the_day_of_a_value` at `daily.day_in`. `read_today` stays in `brief_read`. |
| F2 | advisory | kgme/daily_io.py:149, kgme/brief_read.py:77 | What 1 says a `ts` that is no instant belongs to no day. `day_in` gives a plain-date `ts` such as `2026-10-22` that day, because the plain-date branch written for `created` and `completed` also applies to events. `events.validate` refuses such a `ts` on append, so only a hand-written ledger line reaches it, and the old code behaved the same. | Either leave it and say so in the report, or have `read_day` count an event only when `brief.due_instant(e["ts"])` is not None. |
| F3 | advisory | jobs/daily/run.py:23, jobs/brief/run.py:25 (not in the diff) | Both job entry points still default to today in the machine's zone, so a scheduled run with the Mac away from Pacific can still pick the wrong day. They are outside this task's Outputs and the report says so, but the gap is recorded only in the report, where `CLAUDE.md` asks for `docs/DEBT.md`. | For the integration review: add the two one-line changes in a follow-up handoff, or add a `docs/DEBT.md` line. |
| F4 | advisory | kgme/daily_io.py:157, kgme/daily.py:123 | A `created` or `completed` with a time but no offset used to count by its first ten characters and is now dropped from the note without a line in `unread`. The report discloses the change, and the schema asks for the offset. | Optionally add an `unread` line for a dated field that names no day, so the drop shows in "Problems and solutions". |
| F5 | advisory | tests/test_day_zone.py:112 | `monkeypatch.setattr(command, "datetime", brief_read.datetime, raising=False)` patches a name the command modules no longer have. It was needed only for the red run and now does nothing. | Delete the line once green, or keep it as the record of the red run. |

## Verdict

BLOCK 1

## Notes

- **Reviewed patch:** sha256 prefix `ad3ca48478a0b5a1`, which matches the `.sha` file. I did not recompute the hash and ran nothing; every judgement below is from reading the code.
- **F1 is structural, not behavioural.** I found no wrong output in the diff. I classed it blocking because effects quarantine is one of the ADR-015 rules this review is asked to enforce, and the fix is a ten-line move inside the Outputs. If the arbiter reads ADR-016 "policy violation" more narrowly, this is the row to downgrade.
- **Behaviour I traced and found correct:**
  - `frontmatter.py` keeps timestamps as strings, so `day_in` sees `created` and `completed` as text and a plain date passes `brief.valid_date`.
  - `2026-02-30`, an offsetless instant, a non-string and the empty string all return None.
  - `0001-01-01T00:00:00+00:00` converted to Pacific is caught by the `OverflowError` branch.
  - `read_today` uses `datetime.now(zone)`, which the test clock's `freeze` already patches in `brief_read`.
  - Both commands read the config once and pass the same settings on.
- **Coverage of the handoff's tests:**
  - Events at 23:30 and 00:30 Pacific are tested in all three machine zones, with `TZ` and `time.tzset` restored in a `finally`.
  - Report and handoff dating is tested with UTC-written instants and plain dates in all three zones.
  - The default day of both commands is tested in all three zones.
  - The unreadable `ts` and the pure function each have a test.
  - The nine pre-existing tests passing in Denver and Los Angeles is stated live evidence in the report only; no test in the diff runs them under a set `TZ`. Acceptance item 1 (`make check` on Mountain time) is the integration review's measure.
- **ADR-015 otherwise:** file sizes are `brief_read.py` 243 lines, `daily.py` 266, `daily_io.py` 283 and `tests/test_day_zone.py` 136. There is no new dependency, subprocess, TODO, comment or docstring in the new code, and `read_today` is named for the clock read it performs.
- **Scope:** What 4 holds. No stored timestamp or other command changes, and `AUDIT-0493` is unique under `docs/`.
