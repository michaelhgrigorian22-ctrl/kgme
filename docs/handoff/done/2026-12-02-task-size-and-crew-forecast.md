---
id: HANDOFF-0116
type: handoff
created: 2026-12-02T19:50:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-13T22:47:32-08:00
report: docs/audit/2026-12-02-task-size-and-crew-forecast.md
depends_on: [HANDOFF-0113, HANDOFF-0114]
---

# Proposal 0116: the planner sizes tasks against what a task costs, and the crew says how long it will take

Drafted by the conductor on Michou's word of 2026-12-02. Last of five: 0113, 0114, 0115, 0112, 0116. It is last because its numbers depend on what 0113 and 0114 leave.

## Why
- **Every task pays a fixed cost before its own work.** On 2026-12-02 that was about 36 minutes of checks for `base-facts`, plus one or two reviews on the OpenAI key.
- **The planner is told to cut small and is not told the price.** Its skill says "one module and its test per task" and "three to seven tasks is usual" (`skills/kgme-planner/SKILL.md:37`). HANDOFF-0079's plan has eight tasks, five of them in one chain (`base-facts`, `names`, `tool-lists`, `regime`, `unpinned`), each after the last. Eight tasks at 41 to 46 minutes is five and a half hours for one handoff.
- **Small tasks buy something real.** A task slightly off is fixed by a small follow-up, and a reviewer reads a small diff well. So the answer is a price the planner can weigh, not a rule to merge.
- **Nobody knew the length before starting.** The crew began on battery at 44% with about an hour of charge and five hours of work ahead, and was stopped by hand 30 minutes in.

## What
1. **Measure again first.** After 0113 and 0114 have landed, the report gives the fixed cost of a task from the ledger of one real crew run: gate seconds, review seconds, trial seconds. If it is under ten minutes, items 3 and 4 are written with that number and the conductor expects the plan shapes to change little.
2. **`kgme` computes the cost, from the ledger.** A pure function returns the median gate, review and trial durations over the last twenty crew tasks, and the count it used.
3. **The planner's request carries it.** One line: "a task costs about N minutes of checks and one review before its own work; the last twenty tasks, median". The planner's skill gains the sizing rule in those terms: tasks on one chain that share a module family are one task unless the diff would pass about 400 lines or the seam is one a follow-up would need.
4. **The crew forecasts before it spends.** After the plan passes and before the first builder starts, one line: tasks to build, the forecast in hours, and whether the Mac is on battery. The same line goes into the crew's ledger note. On battery with a forecast longer than the charge reported, the line says so.
5. **No cap in this proposal.** A limit on a crew's forecast hours is a budget, and the budget is Michou's. It is offered below, not drafted.

## Tests, red first
- The cost function on a fixture ledger of five tasks returns their medians and the count 5; on an empty ledger it returns nothing and the request line is left out.
- The planner's request contains the cost line when the function returns one.
- The forecast line for three tasks at a 15-minute median reads 0.8 hours.
- On a fixture reporting battery power and 40 minutes of charge, a 3-hour forecast carries the warning.

## Outputs
- `kgme/crew_cost.py` (new)
- `kgme/crew_io.py`
- `skills/kgme-planner/SKILL.md`
- `tests/test_crew_cost.py` (new)
- one report under `docs/audit/`, with the measured cost

## Michou's part
- If he wants the cap: a `[crew] max_forecast_hours` key in `kgme.toml`, his edit, and a follow-up that makes the plan gate refuse above it.

## Acceptance test
1. A crew start prints the forecast line, and the ledger note carries it.
2. The plan of the next adopted handoff is shown beside the one the old skill text would have produced for HANDOFF-0079: task count and forecast for each.
3. `make check` passes.

## Reversibility
The request line and the forecast line are each one call. The skill text is one paragraph.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A price for the planner to weigh, not a mechanical rule that merges tasks | 3 | 0.4 | 1.2 | no, listed |
| No cap on forecast hours | 3 | 0.5 | 1.5 | yes; Michou took the recommendation, 2026-12-02 |
| The 400-line figure for when a chain stays split | 2 | 0.4 | 0.8 | no, listed |
| The median over twenty tasks | 1 | 0.2 | 0.2 | no |

## Needs from Michou
1. Answered 2026-12-02: no limit; the forecast is shown and a crew is never refused on it.
