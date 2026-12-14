---
id: HANDOFF-0126
type: handoff
created: 2026-12-11T16:45:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: [HANDOFF-0118]
---

# Proposal 0126: a builder cannot lock itself out of its own guard

Second of two, after 0123. It changes the guard's hook and the gate, so it lands on Michou's approval and never by itself.

## Why
- **One broken import in a workspace refuses every tool call there, the repairing edit included.** `control/hooks/pre_tool_guard.sh` line 9 runs the guard from the session's own project folder, and any import failure is mapped to a refusal. On 2026-12-03 from 05:34 to 05:37 a builder left one module of the 0107 workspace unimportable; two builders then ended with nothing done, and the repair was a line only Michou could run. Not verified: which of the guard's imports reached the broken module.
- **A stale hook error blocks every later gate.** Line 12 of the `Makefile` fails `make check` when the scratch file of hook errors holds any line, whatever its age. The 0107 builder emptied that file to get a gate (AUDIT-0304 F10), which is a builder clearing a gate's input.

## What
1. **When the workspace's package cannot be imported, the guard runs from the main checkout's package** and judges the same workspace. The hook says so on stderr, and the guard writes one ledger note naming the module that failed. When neither package imports, the call is refused as today.
2. **The guard takes the judged tree from the hook's project folder,** never from where its own module sits, and a test holds that. Not verified today; the build records what it finds.
3. **The hook-error check moves out of the `Makefile` into a `kgme` check that takes an optional instant.** `kgme review` passes the start of its cycle, so older lines are reported and do not fail the gate. With no instant, any line fails, as today.

## Tests, red first
- A workspace fixture with a module that raises at import: a read is allowed and a write outside Outputs is refused (items 1 and 2).
- Both packages unimportable: exit 2 (item 1).
- One line older than the instant: green. One newer: red. No instant and one line: red (item 3).

## Outputs
- `kgme/hooks/pre_tool_guard.py`, `kgme/hooks/guard.py`
- `Makefile`, `kgme/review_io.py`, `kgme/cli.py`, `kgme/cli_parser.py`
- `tests/test_guard_fallback.py` (new), `tests/test_hook_error_check.py` (new)
- one report under `docs/audit/`

## Michou's part
`control/hooks/pre_tool_guard.sh` is a human path (`kgme.toml`, guard rule 4), so no builder writes it. The builder proves the new hook text on a fixture copy under `tests/` and puts the diff in its report; the conductor hands Michou that diff as one tested line. Until he applies it the hook behaves as today.

## Acceptance test
1. `make check` passes.
2. After Michou's part: in a scratch workspace with one unimportable module, a builder session makes the repairing edit.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Fall back to the main checkout's guard only on an import failure, or always run it from there | 4 | 0.4 | 1.6 | yes; Michou took the recommendation (fallback) |
| Old hook errors are reported, not deleted | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
Answered: fallback, on board card t_88e2045b, 2026-12-13 at 19:36. Always running the guard from the main checkout would also stop a builder from loosening the guard inside its own workspace, at the price of every workspace depending on the state of his working tree; he did not take it. Nothing else is asked.
