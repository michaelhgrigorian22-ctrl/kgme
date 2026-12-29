---
id: AUDIT-0493
type: report
status: final
handoff: HANDOFF-0175
author: claude-code
source: inferred
sources: ["HANDOFF-0175", "kgme/brief_read.py", "kgme/daily.py", "kgme/daily_io.py", "tests/test_day_zone.py"]
tier: 2
created: 2026-12-28T20:05:00-08:00
period: 2026-12-28
---

# HANDOFF-0175: a day is a day in his zone

The daily note and the default day of `kgme daily` and `kgme brief` no longer depend on where the Mac is.

## What changed
- **`day_in(value, zone)`** in `kgme/brief_read.py` is pure and gives the day of an instant in a zone. A plain date keeps its day. Anything else has no day: text that is no date, an instant without an offset, an instant the calendar cannot hold in that zone.
- **`read_day`** uses it for each event's `ts`, each report's `created` and each handoff's `completed`. The handoffs finished that day reach `kgme/daily.py` as `Day.done`, so the pure half imports nothing from the module that reads (ADR-015).
- **`read_today(settings)`** in `kgme/brief_read.py` is the default day of both commands.

No stored timestamp changes.

## Two edges to know
A `ts` that is a plain date would keep its day, as the same function serves all three fields. The ledger refuses such a `ts` on append, so only a line written by hand could hold one.

A `created` or `completed` written with a time but no offset used to count by its first ten characters. It now belongs to no day, as it names no instant. `CLAUDE.md` asks for the offset always.

## Not changed
`jobs/daily/run.py` and `jobs/brief/run.py`, the entry points of the job folders, still default to today in the machine's zone. They are outside the Outputs. The same one-line change fits each: `brief_read.read_today(settings)`.

## Tests
Red first, on a Mac in `America/Denver`: the nine tests the handoff names, and in `tests/test_day_zone.py` the events in Denver and Tokyo, the UTC-dated documents in all three zones, the default day in Denver and Tokyo, the unreadable `ts`, and the function itself, which did not exist. The nine are unchanged and pass with `TZ` unset, in Denver, and with `TZ=America/Los_Angeles`.

## How to check it
`uv run --frozen pytest -q tests/test_day_zone.py tests/test_daily.py tests/test_capture_review.py`
