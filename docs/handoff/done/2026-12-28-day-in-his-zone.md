---
id: HANDOFF-0175
type: handoff
created: 2026-12-28T20:03:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-28T21:55:26-07:00
report: docs/audit/2026-12-28-day-in-his-zone.md
depends_on: []
---

# Proposal 0175: a day is a day in his zone, wherever the Mac is

Blocks HANDOFF-0172, HANDOFF-0173 and HANDOFF-0174: no full check is green while the Mac is on Mountain time.

## Why
On 2026-12-28 the Mac was in `America/Denver`. Nine tests in `tests/test_daily.py` and `tests/test_capture_review.py` failed on two unrelated diffs, HANDOFF-0172 and HANDOFF-0173. The fault is in the code. `read_day` in `kgme/daily_io.py` takes an event's day from the first ten characters of its `ts`, written in the machine's zone, and compares it with a day in the zone of `[brief] timezone`. An event at 23:30 Pacific written in Denver is dated the next day, so the daily note loses it.

## What
1. **One pure function gives the day of an instant in a zone.** `read_day` uses it for the events, with the zone it already reads. A `ts` that is no instant belongs to no day and does not stop the draft.
2. **The same function dates** a report's `created` in `read_day` and a handoff's `completed` in `kgme/daily.py`. A value that is a plain date keeps its day.
3. **The default day** of `kgme daily` and `kgme brief` is today in that zone, not in the machine's.
4. Nothing else changes: no stored timestamp, no other command.

## Tests, red first
- With the machine's zone set to `America/Denver`, `Asia/Tokyo` and `America/Los_Angeles` in turn, an event at 23:30 Pacific is in that day's note and one at 00:30 the next day is not. The zone is set with `TZ` and `time.tzset`, and restored after each test.
- The default day of both commands, in the same three zones.
- The nine failing tests pass unchanged, in Denver and in Los Angeles.

## Outputs
- `kgme/brief_read.py`, `kgme/daily.py`, `kgme/daily_io.py`, `kgme/commands/daily.py`, `kgme/commands/brief.py`
- `tests/test_day_zone.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes with the Mac on Mountain time.

## Needs from Michou
Nothing. No safety file is touched.
