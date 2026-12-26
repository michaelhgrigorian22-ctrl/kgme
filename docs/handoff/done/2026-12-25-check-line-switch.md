---
id: HANDOFF-0157
type: handoff
created: 2026-12-25T17:10:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T18:59:09-08:00
report: docs/audit/2026-12-25-check-line-switch.md
depends_on: [HANDOFF-0145]
---

# Proposal 0157: make check uses the parallel runner (finishes HANDOFF-0145, item 2)

## Why
The runner of HANDOFF-0145 is on `main` and `make check` does not call it. On 2026-12-25 each landing took about 16 minutes, almost all of it the serial tests, and landings go one at a time. In the builder's sandbox the runner took 291 to 442 seconds against 1,057 to 1,315 (AUDIT-0410). 128 tests cannot pass in that sandbox, so nobody has seen them pass side by side.

## What
1. **The pytest line of `check` in the `Makefile` becomes the line in AUDIT-0410.** Nothing else in the `Makefile` changes, and the old line stays in the report, so going back is one edit.
2. **A test drives `gate_run.main` with that line's own arguments,** with and without `--scope` (AUDIT-0425, F11).
3. **A test that fails only side by side** goes on the alone list, with the reason in the report. It is never skipped, loosened or retried until it passes.

## Tests, red first
- The arguments of the `Makefile` line parse, and reach pytest as they were given.
- A failing test in a small fixture suite makes the line exit non-zero.
- The number of tests collected is the same as with the old line.

## Outputs
- `Makefile`, `kgme/gate.py`, `kgme/gate_run.py`
- `tests/test_gate_run.py`, `tests/test_smoke.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes three times in a row outside the sandbox on the same tree, with the same number of tests each time. The review's own gate is one of the three, and the conductor runs the others.
2. The report quotes each time with the load beside it. (judge: conductor)

## Needs from Michou
Nothing.
