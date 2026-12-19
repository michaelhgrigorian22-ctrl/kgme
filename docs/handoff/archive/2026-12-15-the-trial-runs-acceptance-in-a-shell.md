---
id: HANDOFF-0139
type: handoff
created: 2026-12-15T01:06:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: []
---

# Proposal 0139: the merge trial runs a task's acceptance line the way the builder ran it

Drafted by the conductor from the stopped HANDOFF-0123 crew of 12-15. It stands alone and names no protected path, so a green build lands itself. The 0123 crew restarts once it is on `main`.

## Why
- **One line, two readings.** A builder's command tool runs a line in a shell, and the task reviewer judged this one as a shell line (AUDIT-0393, its notes). The merge trial alone runs it without a shell: `run_task_trial` in `kgme/crew_io.py` splits it into arguments, so a pipe and what follows it become arguments of the first command.
- **On 12-15 that quarantined a task that had passed.** Crew run 01M9WD2BW4VSV8R24K3QKKCZ4T: task audit-ids had a green gate at 00:54:08 and PASS AUDIT-0393 at 00:55:17, and was quarantined at 00:55:35 with "the task's acceptance check is red on the merge result". Its line ends in a pipe to grep. Task fix-and-test carries the same form and the report task waits on both, so the run could not reach a green integration. The conductor stopped it at 01:04:03.
- **The pipe came from review, so a new plan would bring it back.** The first plan had none; the second has two, in answer to AUDIT-0389 F8 ("make the acceptance count three selected tests"). The 20 acceptance lines read from three earlier crew plans hold no shell syntax, which fits a trial that never met one.
- **The cause was read from the code, not from output:** the trial keeps the output of a red check and drops that of a red acceptance line.

## What
1. **The trial runs each acceptance line through `/bin/sh -c`,** in the trial clone, with the environment it uses today. Its exit status is the result. A line that needs no shell behaves as before.
2. **A red acceptance line leaves its last output** where a red check leaves its own, and the quarantine line names the file.

## Tests, red first
- In a fixture repository, a task whose acceptance line is a pipeline that a shell finds green is accepted by the trial.
- The same pipeline with a last command that fails is red, and the kept file holds its output.
- The existing trial and merge-gate suites pass unchanged.

## Outputs
- `kgme/crew_io.py`
- `tests/test_crew_trial_tree.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The two red-first cases are quoted red, then green, in the report.
3. After landing, the HANDOFF-0123 crew integrates task audit-ids with the plan it has (a live step, the conductor's).

## Reversibility
Revert the merge. No plan, branch or record changes shape.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The trial takes the shell, so five readers agree; the plan gate does not refuse shell syntax instead | 3 | 0.4 | 1.2 | no, listed |
| No list of refused shell tokens: it could not be complete (variables, globs) and the builder's run would still differ | 2 | 0.3 | 0.6 | no, listed |
| The conductor stopped the crew at the first quarantine, so the three pipe-free tasks are built after the restart, not on 12-15 | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
His go. Strike item 1 to keep the trial without a shell; the plan gate then refuses a line with a bare shell operator and the 0123 crew plans again with `--fresh`.
