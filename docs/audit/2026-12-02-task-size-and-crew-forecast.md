---
id: AUDIT-0272
type: report
status: final
handoff: HANDOFF-0116
author: claude-code
source: inferred
sources: ["HANDOFF-0116", "HANDOFF-0117", "HANDOFF-0114", "HANDOFF-0115", "HANDOFF-0113", "ADR-016", "ADR-023", "ADR-034", "kgme/crew_cost.py", "kgme/crew_io.py", "skills/kgme-planner/SKILL.md", "tests/test_crew_cost.py", "tests/conftest.py", "logs/ledger/2026-11.jsonl", "logs/ledger/2026-12.jsonl"]
tier: 2
created: 2026-12-02T23:30:00-08:00
period: 2026-12-02
---

# HANDOFF-0116: the planner sizes tasks against what a task costs, and the crew says how long it will take

Built on branch `crew/HANDOFF-0117/build`, on top of the commits of HANDOFF-0117 (AUDIT-0251), HANDOFF-0114 (AUDIT-0254) and HANDOFF-0115 (AUDIT-0258). Those commits are unchanged.

## Item 1: not measured tonight
Item 1 needs the ledger of one real crew run made after HANDOFF-0113 and HANDOFF-0114 have landed. HANDOFF-0113 was superseded by HANDOFF-0117 and never built. HANDOFF-0114 is built on this branch but not merged. No crew has run since either of them. **Item 1 is pending the first crew run after the merge.** The figures below come from older runs and do not answer it.

## What was built
1. **The cost, from the ledger** (item 2). `kgme/crew_cost.py` holds the pure cost function. Its one effect is `read_power` (item 4). `task_cost(events)` takes the last twenty `task:<name>:integrated` notes and returns `Cost(gate, review, trial, count, task, task_count)`. The ledger records no durations, so each part is the time between two events:
   - **gate**: from the call that ran `kgme review` to the task's last `gate:` note. That call is the one `tool:` intent that meets four conditions:
     - it comes from one of the task's builder sessions, the ids the loop names in its `builder session <id>` notes on the task's review job;
     - it comes after the previous event on that job;
     - it comes before the gate note;
     - its outcome is at or after the gate note, so the call spans the gate.

     A call from another session, or a call of the same builder that ended before the gate, never counts. When no call or more than one call qualifies, the gate is unknown. A codex builder whose tool calls do not reach the ledger is one such case;
   - **review**: from the intent of the task's last `ok` review outcome to that outcome;
   - **trial**: from the task's `loop:` outcome to the `integrated` note, only when that outcome comes after the task's `start` note in the integrating run. This covers the merge gate, the scanner and the trial. A task with no loop outcome since its start, such as a passed task sent straight to the merge gate, has no trial figure;
   - **task**: from the `start` note to the `integrated` note, only for a task started exactly once. A task resumed or restarted across runs would show only its last part, so it is left out.
   The three check medians and `count` use only the tasks where all three were measured. The whole-task median and `task_count` use only the tasks started once. With no fully measured task, `task_cost` returns `None`, and the request line and the forecast say nothing or "unknown".
2. **The planner's request carries it** (item 3). `run_crew_steps` calls `task_cost` on the main checkout's ledger once per crew start. It then wraps the planner in `crew_cost.carry`, which inserts `request_line(cost)` as the request's second line: "A task costs about N minutes of checks and one review before its own work; the last K tasks, median." When there is no cost, the line is empty and the request is unchanged. `skills/kgme-planner/SKILL.md` "How to split" gains one paragraph with the sizing rule in the handoff's terms: tasks on one chain that share a module family are one task, unless the diff would pass about 400 lines or the seam is one a follow-up would need.
3. **The forecast** (item 4). After the plan passes and `crew_resume.start_line` is printed, and before the first builder starts, `run_crew_steps` prints `crew_cost.forecast_line(...)` and appends the same text as a `forecast` note under the crew's intent. Example: `kgme crew forecast: 8 tasks to build, 0 to gate; 2.2 hours (17 min a task, last 2); on battery, 40 min of charge; longer than the charge`. The handoff is named by the `kgme crew <handoff>: done: ...` start line printed just before it and by the note's `job`.
   - **Tasks to build** (`crew_cost.building`) is the set `start_line` names: new and resumed tasks, without those waiting on a quarantined one.
   - Tasks that go straight to the merge gate are counted apart and priced at the trial median.
   - The whole line fits the ledger, so the note is exactly what stdout shows:
     - the longest line, at 99 and 99 tasks with a 5499.9-hour forecast and 999 minutes of charge, is 145 characters;
     - with the longest conductor mark, 46 characters for a 32-character name, it stays within the 200-character summary cap;
     - the line does not carry the handoff id, so the id's length plays no part.
   - Power comes from `crew_cost.read_power()`, which runs `pmset -g batt` and parses the output with `parse_power`. A failure reads `power unknown` and never stops the crew.
4. **No cap** (item 5). Nothing refuses a crew on its forecast.
5. **Tests** (`tests/test_crew_cost.py`, module marker `blocking`). The handoff's four tests, written red first:
   - five-task medians with count 5, and an empty ledger that leaves the line out;
   - the request carrying the line;
   - three tasks at 15 minutes reading 0.8 hours;
   - battery with 40 minutes and a 3-hour forecast carrying the warning.

   Added in cycle 1:
   - the twenty-task window;
   - the no-cost and unknown-power line;
   - `pmset` parsing;
   - a check that the suite sees the fixture power.

   Added in cycle 2, from AUDIT-0259:
   - a tool call from another session ignored;
   - an untimeable gate not counted;
   - a twice-started task left out of the whole-task median;
   - the build and merge-gate counts from a `Start`;
   - a toy crew start, reusing `tests/test_crew_run.py`'s fixtures. It checks that the request carries the line, that stdout and one `forecast` note carry the whole line with its warning, and that the note is in the ledger when the first builder is called.

   Added in cycle 3, from AUDIT-0260:
   - a call of the same builder that ends before the gate is ignored;
   - two calls across the gate leave it unknown;
   - a task with no loop outcome has no trial and is not counted;
   - the recorded note (through `crew_io._event`) at a 48-character id and a 32-character conductor name is the whole line plus the mark (cycle 4: AUDIT-0261 F5). `tests/conftest.py` gains an autouse fixture that replaces `crew_cost.read_power` with mains power, so no test, including the existing `run_crew` tests, calls the real one.

## The cost on the real ledger today
Read only. The sandbox this build ran in refuses `python -c`, so the function was not run on the ledger. Its rules were applied by hand to the tracked ledger in this worktree (`logs/ledger/2026-11.jsonl`, `2026-12.jsonl`, as of this branch). The main checkout's ledger may hold later events. **Count: 4**, which is every integrated crew task there is.

| task | gate s | review s | trial s | task s |
|---|---|---|---|---|
| HANDOFF-0080 vendor-link (2026-11-30) | 313.5 | 87.8 | 357.5 | left out, started in 2 runs |
| HANDOFF-0104 vendor-link (2026-11-30) | 332.8 | 78.6 | 309.1 | 980.1 |
| HANDOFF-0104 vendor-marker (2026-11-30) | 326.4 | 84.4 | 328.2 | 1008.6 |
| HANDOFF-0079 base-facts (2026-12-02) | 763.3 | 51.1 | 719.2 | left out, started in 5 runs |
| **median** | **329.6** | **81.5** | **342.8** | **994.3** (task_count 2) |

The checks total 754 s, about **13 minutes** before a task's own work, over 4 tasks. The request line would read "A task costs about 13 minutes of checks and one review before its own work; the last 4 tasks, median." A whole task takes a median of about 17 minutes over 2 tasks. For HANDOFF-0079's eight-task plan the forecast line reads 2.2 hours.

For each gate, the call that ran `kgme review` was checked by hand on two points:
- It belongs to the builder session the loop named for that task (ledger lines 2026-11 1750, 2080, 2124, and 2026-12 467).
- Its outcome comes just after the review outcome, so it spans the gate.

I did not check one by one that the builder's shorter calls in the same window all ended before the gate. The function does check this.

Each task's loop outcome follows its start in the integrating run.

**These figures predate HANDOFF-0117 and HANDOFF-0114.** They were measured on code those handoffs change, so they are not item 1's measurement.

## Checks
- `uv run --frozen pytest -q tests/test_crew_cost.py`: red at collection before `kgme/crew_cost.py` existed. After cycle 4, 17 pass in the sandbox. The toy crew-start test fails there, as does every existing `run_crew` test.
- Why they fail in the sandbox: `tests/test_crew_run.py` fails 7 at the crew's first ledger write, the intent append in `kgme/crew_io.py` `run_crew_steps`, before any new code. The sandbox denies the main checkout's `logs/ledger-test`. The review's `make check` runs outside the sandbox and is the gate.
- Ruff could not be run here; the review's gate runs it.

## Acceptance test: pending, for Michou and the conductor
Not claimed here:
1. A crew start prints the forecast line, and the ledger note carries it.
2. The plan of the next adopted handoff, shown beside the one the old skill text would have produced for HANDOFF-0079, with task count and forecast for each.
3. `make check` passes.

The arbiters' ruling on AUDIT-0259 F6 is recorded in AUDIT-0260. It downgrades the finding and holds that HANDOFF-0116 should not close until two things exist: item 1's measurement after the merge, and acceptance step 2's comparison.

## Decisions for the approval screen (ADR-023)
From the handoff's table:

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A price for the planner to weigh, not a mechanical rule that merges tasks | 3 | 0.4 | 1.2 | no, listed |
| No cap on forecast hours | 3 | 0.5 | 1.5 | yes; Michou took the recommendation, 2026-12-02 |
| The 400-line figure for when a chain stays split | 2 | 0.4 | 0.8 | no, listed |
| The median over twenty tasks | 1 | 0.2 | 0.2 | no |

Taken in this build:

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The forecast uses the median whole task (start to integrated), not the checks alone, since the checks leave out the build | 2 | 0.3 | 0.6 | no, listed |
| The request line names the real count ("the last 4 tasks") rather than always "twenty" | 1 | 0.1 | 0.1 | no |
| Durations come from event timestamps; no new timing events added to the ledger | 2 | 0.2 | 0.4 | no |
| The fixture power lives in `tests/conftest.py` (autouse), outside the handoff's Outputs but inside `tests/` | 1 | 0.2 | 0.2 | no |
| `read_power` stays beside the pure function in `kgme/crew_cost.py` rather than moving into `kgme/crew_io.py`, which takes only calls (AUDIT-0259 F9, advisory) | 1 | 0.2 | 0.2 | no |
| A task started in more than one run is left out of the whole-task median, so that median can rest on few tasks (2 today) | 2 | 0.3 | 0.6 | no, listed |
| The forecast line leaves out the handoff id, which the start line before it carries, so the whole line always fits the ledger note | 1 | 0.2 | 0.2 | no |

## Measured after the merge, 2026-12-13
The code landed on main on 2026-12-03 (merge 62178ff). The first crew to run on it was HANDOFF-0079's. Between 2026-12-03T00:50:49 and 04:50:21 it integrated seven tasks over three crew starts: base-facts, tool-lists, plugin, regime, unpinned, install and report.

### Item 1: the fixed cost of a task
The figures were computed by running the function, not by hand. A throwaway pytest file under `tests/` read `logs/ledger/2026-11.jsonl` and `logs/ledger/2026-12.jsonl` in order. It ran `_measure` from `kgme/crew_cost.py` on each of the seven `task:<name>:integrated` notes, then ran `task_cost(events, last=7)` on the events through the report note. The rules are the ones under "What was built" above. The test was run with `uv run --frozen pytest -q -s` and was never staged or committed.

| task | integrated | gate s | review s | trial s | task s |
|---|---|---|---|---|---|
| base-facts | 00:50:49 | 405.1 | 57.6 | 10.7 | unknown: started 6 times (2026-11 line 2261; 2026-12 lines 136, 233, 346, 462, 1644) |
| tool-lists | 01:02:14 | 405.5 | 94.1 | 9.3 | 680.5 |
| plugin | 01:59:31 | 407.7 | 87.4 | 13.3 | 853.7 |
| regime | 03:40:56 | 405.0 | 251.3 | 10.2 | unknown: started 3 times (2026-12 lines 1823, 2163, 2365) |
| unpinned | 03:51:12 | 418.5 | 59.4 | 8.9 | 608.4 |
| install | 04:24:05 | 413.9 | 99.8 | 9.8 | 1964.8 |
| report | 04:50:21 | 409.1 | 95.1 | 3.2 | 1567.4 |
| **median** | | **407.7** | **94.1** | **9.8** | **853.7** (task_count 5) |

- **Unknown figures:** no gate, review or trial figure is unknown. All seven tasks are fully measured, so count is 7. The only unknowns are two whole-task figures, base-facts and regime. Each of those tasks was started more than once, so its start-to-integrated time would show only its last part. By rule 1 they are left out.
- `task_cost` returned the same result: `Cost(gate=407.739, review=94.094, trial=9.802, count=7, task=853.659, task_count=5)`.
- **The three medians sum to 511.6 s, 8.5 minutes. That is under the ten minutes named in item 1 of the handoff.**
- Compared with the figures above, measured before the merge on four older tasks (329.6 + 81.5 + 342.8 s, about 13 minutes):
  - the gate rose by 78 s;
  - the review rose by 13 s;
  - the trial fell from 342.8 s to 9.8 s.

### Acceptance 1: the forecast line in the ledger
The crew's forecast note, `logs/ledger/2026-12.jsonl` line 1643, at 2026-12-03T00:32:25.819-08:00, job `crew:HANDOFF-0079`, key `forecast`, reads:

> kgme crew forecast: 7 tasks to build, 0 to gate; 1.9 hours (17 min a task, last 2); on mains power [conductor: hermes]

Two later starts of the same crew carried their own notes, at line 2162 (02:11:11) and line 2364 (03:00:30). Each reads "4 tasks to build, 0 to gate; 1.0 hours (15 min a task, last 4)". This report saw the note in the ledger, not the crew's stdout. The code prints the same text it records, as item 3 under "What was built" states.

### Acceptance 2: the plan under both skill texts
By ruling of the conductor, the next handoff planned after the merge was HANDOFF-0079 itself. The comparison is therefore one handoff planned under both skill texts:

| skill text | tasks to build | forecast |
|---|---|---|
| old (before this handoff), from "The cost on the real ledger today" above | 8 | 2.2 hours (17 min a task, last 2) |
| new, the forecast note of 2026-12-03T00:32:25 | 7 | 1.9 hours (17 min a task, last 2) |

The new text gave one task fewer. Both forecasts use the same whole-task median (17 min, last 2), so the drop from 2.2 to 1.9 hours comes from the task count alone. The last task integrated at 04:50:21, 4 h 18 min after the first forecast, across three crew starts.
