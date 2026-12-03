---
id: HANDOFF-0113
type: handoff
created: 2026-12-02T19:50:00-08:00
from: michou
to: claude-code
tier: 2
status: superseded
depends_on: []
---

# Proposal 0113: a crew task's gate leaves out the browser suites its diff cannot reach

Drafted by the conductor on Michou's word of 2026-12-02 ("prescribe all 5 in order"). First of five: 0113, 0114, 0115, 0112, 0116. Each one landed makes the next cheaper to build.

## Why
- **The gate is what is slow, not the builder.** In the HANDOFF-0079 crew of 14:58, task `base-facts` took 46 minutes with its planning. Three full `make check` runs took about 36 of them: gates green at 15:18:10 and 15:30:59 (ledger keys `gate:HANDOFF-0079:base-facts:6` and `:7`) and the merge trial from 15:32 to 15:44.
- **More than half of each gate is one suite the task cannot affect.** `tests/test_design_station.py` alone ran 416.80 s from Michou's terminal (11 tests) inside a `make check` of about 12 minutes. `base-facts` changes the Hermes fence; the station suite drives the cockpit's station page in headless Chrome.
- **That suite is also the one that fails by chance.** Nine red gates on 2026-12-01 and 12-02 and one red merge trial were all in it, on diffs that do not touch it (proposal 0112). A task that cannot reach the station still pays its seven minutes and takes its risk, two or three times.
- **The check is not lost, it is moved.** The crew already runs the whole `make check` on the integration head before the integration review (`kgme/crew_io.py:889`). That run stays whole.

## What
1. **Measure first.** One `uv run --frozen pytest -q tests -m "not agents" --durations=30` from Michou's terminal, its table in the report. It shows whether the other five minutes hold a second suite worth the same treatment (`tests/test_design_precision.py` also starts Chrome, line 452).
2. **A marker names the browser suites.** `browser`, registered in `tests/conftest.py` (not in `pyproject.toml`), set on every test module that starts Chrome. A test fails when a module under `tests/` names the Chrome binary and does not carry the marker, so a new browser suite cannot slip out of the rule.
3. **A second make target.** `make check-task` is `make check` with `-m "not agents and not browser"`. `make check` is unchanged.
4. **The gate picks its target from the diff, in code.** For a crew task unit (`HANDOFF-NNNN:<task>`, never `:plan` or `:integration`), the gate runs `make check-task` when no path of the staged diff matches `kgme.toml [gate] browser_paths`, and `make check` otherwise. Every other unit (a whole handoff, an integration) runs `make check`, as today. Both callers go through one function: `kgme review` (`kgme/cli.py:210`) and the Codex supervisor's turn (`kgme/crew_io.py:612`).
5. **The ledger says which check ran.** The `gate:` note gains `check=full` or `check=task`, so a PASS states what it stands on, and the audit's header line repeats it.
6. **The integration gate stays whole and says so.** If it is red on a browser suite alone, the crew's screen names the suite, since no task gate saw it.

## Tests, red first
- A staged diff of `kgme/hermes_fence.py` on a task unit selects `make check-task`; the same diff on a whole-handoff unit selects `make check`.
- A staged diff touching one `browser_paths` entry on a task unit selects `make check`.
- An empty or missing `browser_paths` selects `make check` for every unit (the safe default).
- The `gate:` note carries `check=`.
- The marker test: a fixture module naming the Chrome binary without the marker fails it.

## Outputs
- `Makefile`
- `tests/conftest.py`, and the marker line in each browser suite the measurement names
- `kgme/review_io.py`, `kgme/review_run.py`, `kgme/review.py`, `kgme/cli.py`, `kgme/crew_io.py`
- `tests/test_gate_scope.py` (new)
- one report under `docs/audit/`, with the durations table

## Michou's part (diffs pending, his paths)
- `kgme.toml`: a `[gate]` table with `browser_paths`. Drafted value, to be corrected by what the suites are shown to read: `cockpit/**`, `docs/design/**`, `tests/test_design_*`, `tests/conftest.py`, `Makefile`.
- `docs/readers/review-loop.md`: the gate section gains the two targets and the rule.

## Acceptance test
1. A crew task whose diff is outside `browser_paths` shows `check=task` on its gate note and a gate under seven minutes.
2. The same crew's integration gate runs the station suite.
3. `make check` passes, with the same test count as before this change.

## Reversibility
Emptying `browser_paths` restores the whole check on every gate without a code change.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A task PASS no longer certifies the browser suites; the integration gate does | 4 | 0.5 | 2.0 | yes; Michou took the recommendation, 2026-12-02 |
| The rule covers crew task units only, not a whole-handoff review | 3 | 0.4 | 1.2 | no, listed |
| The path list lives in `kgme.toml`, his edit, not in code | 2 | 0.3 | 0.6 | no, listed |
| The marker is registered in `tests/conftest.py` to keep `pyproject.toml` out of the diff | 2 | 0.2 | 0.4 | no |

## Needs from Michou
1. Answered 2026-12-02: yes to the first decision above. A station regression caused by a task outside `browser_paths` is caught at integration, not at the task.
2. The `browser_paths` value, when the measurement has shown what the suites read.
