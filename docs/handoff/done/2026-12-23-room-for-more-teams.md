---
id: HANDOFF-0145
type: handoff
created: 2026-12-23T02:00:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T15:14:55-08:00
report: docs/audit/2026-12-25-one-file-per-command.md
depends_on: [HANDOFF-0144]
---

# Proposal 0145: room for more teams (one file per command, a shorter gate, wider crews)

Built after 0144 and before 0143, so every later build is cheaper. It reissues HANDOFF-0136, which was retired on 2026-12-18 with the move to finance and not for a fault. Its `kgme timing` command waits.

## Why
- **Two shared files make one lane.** 18 handoffs name `kgme/cli.py` or `kgme/cli_parser.py`. On 12-13 and 12-14 two handoffs waited 721 minutes behind a third for that reason (AUDIT-0384).
- **The full check took 58 percent of builder time,** at 9.6 minutes a run on those two days (AUDIT-0384). `main` has changed since, so the build measures it again first.
- **Every landing runs the full check under one lock.** That caps landings at one check length each, whatever the number of teams.
- **`[crew] parallel` is 1.** Two builders side by side ran gates of 9.3, 11.1 and 8.7 minutes against 8.8 alone (HANDOFF-0136).

## What
1. **A command is one module** that holds its parser and its run, found by name in one folder. Adding one edits no shared file. Existing commands move without a change in behaviour, and `kgme --help` lists the same commands.
2. **The same tests, in parallel.** The report first says where the time goes. Then the tests run in several processes by a runner in this repository, since a builder has no network to lock a new dependency. No test is dropped, and three runs in a row give the same pass count. Target: under 4 minutes.
3. **If 2 misses the target,** a review cycle runs the tests its diff can reach, and the full check still runs once on the merged tree before landing. A file the mapping cannot place means the full check.
4. **A diff of documents only** runs lint and the document tests.
5. **The gate note carries `seconds=`,** so the next measurement is one ledger search.
6. **Width follows the machine.** `[crew] parallel` becomes a ceiling: a new task starts only while free memory and the last gate's length are inside limits in `kgme.toml`. The report proposes the ceiling from a run of one, two, three and four gates side by side.

## Tests, red first
- A command added in a temporary package runs and appears in the help.
- The parallel run reports a failing test, a crash of one worker, and the same total as a serial run.
- A diff to a file the mapping cannot place runs the full check.
- A documents-only diff starts no code test; one code file beside it does.
- With memory under the limit, no task starts and the reason is printed.
- Each test builds its own tree, settings and ledger.

## Outputs
- `kgme/cli.py`, `kgme/cli_parser.py`, `kgme/commands/`
- `kgme/gate.py`, `kgme/gate_run.py`, `kgme/review_io.py`, `kgme/review_run.py`, `kgme/crew.py`, `kgme/crew_io.py`
- `tests/test_commands.py`, `tests/test_gate_run.py`, `tests/test_width.py`
- one report under `docs/audit/`, with the text of the check line and the new config keys

## Acceptance test
1. `make check` passes with the pass count it had before.
2. The report quotes the check's time before and after, three runs each.
3. Two handoffs that each add a command merge in either order with no conflict.

## Needs from Michou
Nothing. The check line and the config keys land by ADR-040's two reviews.
