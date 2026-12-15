---
id: HANDOFF-0117
type: handoff
created: 2026-12-02T20:30:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-13T23:25:40-08:00
report: docs/audit/2026-12-02-design-leaves-the-gate.md
depends_on: []
---

# Proposal 0117: the design suites leave `make check` and the design track closes (applies ADR-033)

Drafted by the conductor on Michou's word of 2026-12-02 ("i think the design itself should be up for replacement"). It replaces proposal 0112 and HANDOFF-0113, and goes first in the crew-speed order: 0117, 0114, 0115, 0116.

## Why
- **ADR-033 retires the v0 cockpit design.** Its suites then guard nothing that is being built.
- **They are most of the gate.** `tests/test_design_station.py` is 416.80 s of a `make check` of about 12 minutes.
- **They fail by chance.** Of the ten full checks that finished from Michou's terminal on 2026-12-02, two were red on one comparison (`tests/test_design_station.py:244`), the second by 0.03 ms at a full 60 frames a second, and a third was red for a cause not read. A crew of eight tasks ends each task on a merge trial, and one red trial stops everything after it.
- **They are why the conductor cannot start a gate.** Seven of seven gates started from its session were red, all in the station suite.

## What
1. **`make check` leaves out `tests/test_design_*.py`.** One option on the pytest line of the `check` target. Nothing else in the target changes.
2. **`make check-design` runs those four suites and nothing else,** for anyone who wants them before they are archived.
3. **`kgme merge design` refuses.** When `kgme.toml [tracks.design] closed` is set, it exits 2 with one line: the track is closed, and the ADR the key names.
4. **Measure.** The report gives the time of `make check` before and after from one run each, and the table of `pytest --durations=30` after, so the next slowest suites are known.
5. **Nothing is deleted or moved.** The design files, the suites, the branch, the worktree and the vendored three.js copies stay. Archiving them is a later handoff, after the need statement ADR-033 asks for.

## Tests, red first
- A test reads the `Makefile` and fails unless the `check` target's pytest line leaves out `tests/test_design_*.py` and the `check-design` target names them.
- With `closed` set in a fixture config, `kgme merge design` exits 2 and prints the ADR's id; with it unset, the merge path is unchanged.

## Outputs
- `Makefile`
- `kgme/merge.py` or `kgme/merge_rules.py`, whichever reads the track's settings
- `tests/test_design_gate.py` (new)
- one report under `docs/audit/`

## Michou's part (diffs pending, his paths)
- `kgme.toml`: `closed = "ADR-033"` under `[tracks.design]`.
- `docs/readers/cockpit-design.md`: one line at the top saying the track is closed and naming ADR-033.
- Archiving `CDH-0019` (open) and `CDH-0034` (proposed).
- Archiving proposal 0112 and HANDOFF-0113 as superseded by this handoff.

## Acceptance test
1. `make check` from Michou's terminal is green, and its time is in the report.
2. `make check` started from the conductor's session is green. This is the test of whether the station suite was the only thing failing there.
3. `make check-design` runs the four suites.
4. `kgme merge design` refuses with the one line.

## Reversibility
Removing the option from the `check` target puts the suites back in the gate. Removing the `closed` key reopens the track.

## Note for HANDOFF-0114
HANDOFF-0114 names HANDOFF-0113 in `depends_on` and compares a `check=` value that 0113 would have added. With 0113 superseded there is one check, so 0114's builder treats a gate note without `check=` as the full check.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The suites leave every gate, not only the task gate | 4 | 0.5 | 2.0 | yes; Michou, 2026-12-02: the design is up for replacement |
| Nothing is archived or deleted in this handoff | 3 | 0.3 | 0.9 | no, listed |
| The suites stay runnable as `make check-design` | 1 | 0.2 | 0.2 | no |
| `kgme merge design` refuses in code, not by a sentence in a reader | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
1. Acceptance of ADR-033.
2. Adoption of this handoff.
