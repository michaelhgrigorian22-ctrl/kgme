---
id: HANDOFF-0136
type: handoff
created: 2026-12-14T22:50:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: [HANDOFF-0123]
---

# Proposal 0136: build velocity, one item per measured cost

Drafted by the conductor from AUDIT-0384, which times the nine units built on 12-13 and 12-14. The objective is his friction entry of 12-14 at 22:13. Nothing here removes the review by another model, the gate before a landing or his approval on a protected path. Build after 0123.

## Why
- **`make check` is 58 percent of builder time.** 34 full review gates averaged 9.6 minutes (327 in all) and six landing checks added 61. One full run in 34 was red.
- **The queue was 1,025 minutes over five handoffs.** 0121 and 0122 waited 721 of them behind 0102, built on its branch because all three edit `kgme/cli.py` and `kgme/cli_parser.py`. Six handoffs still to build name those files. 0123 item 4 moves one command out and leaves the dispatch and the parser shared.
- **A PASS waited 3,195 minutes for a pasted merge line, over six units.** `kgme land` cut that to 18 and 62 the day it landed, and ADR-037 covers the open. No item here.
- **Red lint on `main` stopped every lane for 34 minutes.** HANDOFF-0133 and 0134 are open for it. No item here.
- **Measuring took dozens of reads by hand,** and the ledger does not record a gate's start.

## What
1. **A command is one module** that carries its parser and its run, found by name; adding one edits no shared file. Saves the wait of a stack, 721 minutes on this load, once two builders run. Checked by a test that adds a command in a temporary package, and by the queue column of item 2.
2. **`kgme timing --since DAY`,** the first command added that way, prints the table of AUDIT-0384 from the ledger and the reflog, read-only. The gate note gains `seconds=`. It is how the other items are checked.
3. **The same gate, shorter.** The builder first reports where the 9.6 minutes go (the slowest tests and steps), then runs the same tests in parallel, by the cheapest route that drops none and gives the same pass count three runs in a row. Target: a full gate under 4 minutes, 190 minutes saved on this load. Checked by the mean of the next ten gates in `kgme timing`.
4. **Width is listed, not changed.** `[crew] parallel = 1` and `max_width = 3` are his keys. On 12-14 two builders side by side ran gates of 9.3, 11.1 and 8.7 minutes, against 8.8 alone.

## Tests, red first
- A fixture ledger and reflog give a known table; a gate note without `seconds=` prints as not read.
- The temporary command of item 1; the existing CLI suites pass unchanged.
- Each test builds its own repository, ledger and settings.

## Outputs
- `kgme/cli.py`, `kgme/cli_parser.py`, `kgme/timing.py`, `kgme/timing_io.py`, `kgme/review.py`, `kgme/review_io.py`, `kgme/gate.py`
- `tests/test_cli_commands.py`, `tests/test_timing.py`, `tests/test_gate.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes with the pass count it had before.
2. The report quotes the gate's time before and after, three runs each.
3. Ten gates after the landing, `kgme timing` prints their mean.

## Michou's part
- The Makefile's test line: no builder can write that file, so the report carries the diff.
- A pinned dependency, if the route needs one: a builder has no network for the lock.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A cycle gate that runs only the tests a diff reaches, the full check kept for land | 4 | 0.5 | 2.0 | yes; recommended only if item 3 misses 4 minutes |
| Parallel by a runner here or by a dependency | 3 | 0.4 | 1.2 | no, listed |

## Needs from Michou
His go. Strike item 1 to leave the CLI to 0123.
