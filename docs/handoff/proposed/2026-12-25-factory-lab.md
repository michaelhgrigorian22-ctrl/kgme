---
id: HANDOFF-0151
type: handoff
created: 2026-12-25T14:14:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: []
---

# Proposal 0151: the lab, a small new KGME built beside the old one

Stands alone. It is built in its own workspace, never lands on `main`, and touches nothing a running build uses.

## Why
Michou, 2026-12-25: much of the framework may be misguided or outdated, throwing a lot away is fine, and it needs a place to be tested while the present system keeps working. Read that day:
- **Size:** 25,845 lines of engine and 31,256 of tests.
- **Parts with no recent use in the ledger:** brief and daily (two events, October), canaries (last in October), the design merge and the cleaner (last in November), the cheap lane (no run found). Together about 4,750 engine lines.
- **What the work does use:** 115 agent runs and 298 reviews are on record.

## What
1. **An empty start.** The lab is one folder that stands alone: its own instructions, rules, agents, engine, tests and record. It imports nothing from the old package.
2. **The shape:**
   - one instruction file, at most 4,000 characters, and one page of current rules;
   - one folder per agent, by department and role: instructions, declaration, rubric, lessons, evals, and a run space git ignores;
   - an engine of at most 3,000 lines with five verbs: `run` an agent, `check` a change, `land` it, `undo` it, `log` it;
   - no decision records, audits or finished handoffs in any agent's view.
3. **Three agents first:** conductor, builder, reviewer. A manager's declaration names the workers it may start, and code starts them.
4. **Pull, never push.** A piece of the old system enters only when a trial task fails without it. Each entry is one line in a list: the piece, the task that needed it, its size. Copying is allowed; rewriting the guard's refusal rules from memory is not.
5. **What may not be lost:** secrets stay closed, writes stay inside the task's Outputs, a landing needs green checks and a PASS from another model, every landing can be undone, the record is append-only. Each has one test that tries the forbidden thing.
6. **Three trial tasks** taken from finished handoffs: one document change, one new command, one bug fix. Each is a fixture with its starting files and a hidden test. In this handoff they run with a stub in place of the model. Live runs come next, started by the conductor.
7. **The report** compares old and new: characters an agent loads, engine lines, files touched to add an agent, and every old module sorted as kept, pulled in, or not needed so far, with the reason.

## Tests, red first
- The five in item 5.
- An agent outside its manager's list, and a fourth level, are refused.
- An agent over its boot limit does not start.
- Each trial task passes end to end with the stub, in a temporary repository.

## Outputs
- `lab/`

## Acceptance test
1. The lab's own tests pass, run from its folder.
2. Nothing outside the lab changes.
3. The report's numbers are printed by a command in the lab, not typed.
4. Judgement, by Michou: does the tree read as the KGME he wants?

## After this
The live trial runs the same three tasks on both systems and compares minutes, review cycles and what the hidden tests catch. Michou then picks: move to the lab, take parts of it, or drop it. Nothing old is deleted before that choice.
