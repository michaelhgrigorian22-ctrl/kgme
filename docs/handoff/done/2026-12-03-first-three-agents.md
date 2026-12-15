---
id: HANDOFF-0119
type: handoff
created: 2026-12-03T01:00:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T20:14:15-08:00
report: docs/audit/AUDIT-0378-review-handoff-0119:labels-cycle-3.md
depends_on: []
---

# Proposal 0119: the first of Michou's three agents is oversight, built end to end as a scorer of ledger traces

Drafted by the conductor from Michou's note of 2026-12-03 on his first three agents, an untracked capture under `memory/notes/`.

## Why
Michou, 2026-12-03, on "the first 3 agents i want to truly develop with the proper framework in KGME":
- **Planner:** "objective refiner, initial rubric setter, initial file system creator", and "Creates plans for long loops that are catered towards agents rather than humans. steps delegated specifically and task workers chosen in advance."
- **Tool helper:** "works with planner agent to create initial toolkit and register all tooling across all agents into a directory", as "a dedicated narrow thinker".
- **Oversight:** "dashboard integrator who views the actions and reports the delta between agent behavior and intended rubric outcome", which "helps planner agent refine objective criteria and learn to set better initial rubrics going forward".
- **What oversight tracks, in his words:** "how the agent uses its tools, what tools it needs, and how it approahches the rubric in order to refine the rubric and the objective and the toolkit."

What exists today, by agent:
- **His planner is not the build planner.** `build.planner` plans one adopted handoff into crew tasks (`roles/build/planner.toml:4`) and writes no file (`skills/kgme-planner/SKILL.md:8`). His plans a new agent.
- **"Task workers chosen in advance" half exists.** Each crew task already names a harness and a model (`skills/kgme-planner/SKILL.md:22`).
- **"Initial file system creator" half exists.** `kgme agent new` writes a role file, a rubric and a stub skill from templates (`kgme/roles_io.py:211`). The rubric it writes is the two standing gates and `scope` (`roles/templates/rubric.md:7`); no objective is refined and no domain dimension is set.
- **An agent is not one folder.** Its role, rubric and skill land in three places (`kgme/roles_io.py:226` to `:231`).
- **The tool registry holds third-party things only.** `docs/toolbox.md:15` says so, its kinds are package, module, skill, harness, model, api, asset (`kgme/toolbox.py:38`), and KGME's own code is "not rows" (`docs/toolbox.md:65`). A role lists its tools by bare name (`roles/templates/role.toml:11`). No file says which role uses which tool.
- **Oversight has a role and no code.** `audit.auditor` exists to "Score a run's trace in the ledger against its role's rubric" (`roles/audit/auditor.toml:4`). Its skill is a stub (`skills/kgme-auditor/SKILL.md:8`).
- **Nothing scores a rubric.** `rubric_findings` checks a rubric's shape only (`kgme/roles.py:156`), and a search of `kgme/` for "score" and "dream" finds no scorer. ADR-025 left scoring to HANDOFF-0046 (`docs/adr/ADR-025-departments-roles-build-first.md:72`), which is still `status: proposed` (`docs/handoff/proposed/2026-10-14-dream-job.md:8`).
- **The traces are there.** `kgme agent run` writes one intent and one outcome keyed by role (`kgme/roles_run.py:220`, `:237`), and the session's events nest under the intent (`kgme/roles_run.py:16`). The ledger holds 20 `agent:run` events, about ten runs; the 16 of December are `build.builder`.
- **Read events sit in an untracked file.** Read, Grep and Glob pairs go to `logs/trace` (`kgme.toml:7`, `:81`; `kgme/events.py:190`). The Context gate is read from there. Whether every past run still has its trace lines is not verified.
- **The crew's planner leaves no role key.** The crew loads the skill file directly (`kgme/crew_io.py:63`), and the ledger has no event keyed `agent:build.planner`.
- **The dashboard has no home.** The v0 cockpit is retired (`docs/adr/ADR-033-cockpit-v0-retired.md:30`), "Render" is the job not done (`:38`), and any app "holds no state the ledger does not" (`:33`).

Resolved from that record:
- **Oversight goes first.** The other two are judged by its numbers, and the framework's order is objective, context, tools, rubric, eval set, measure. It is also the one whose role already exists.
- **Oversight keeps the id `audit.auditor`.** No new role file. Audit sits outside every department and answers to Michou (`docs/adr/ADR-025-departments-roles-build-first.md:31`).
- **His planner is named the architect:** role id agents.architect, manager of a new department agents. Later proposal.
- **His tool helper is named the toolsmith:** role id agents.toolsmith, a worker of the same department. Later proposal.

## What
1. **A run's trace is one value.** A pure function takes the events of the ledger and trace streams (`kgme/ledger.py:196`) and one `agent:run` intent, and returns the run: its role, task, events in order by the parent chain, exit and duration.
2. **Facts before judgement.** A pure function turns a trace into counted facts: each tool and its call count, tools the role lists and never called, calls refused, paths read, slice paths never read, paths written, and whether a read came before the first write.
3. **A dimension with a mechanical check is scored by code.** At least `context` (reads before acting, slice read), `outputs` and `no-merge` are checks on the facts. Each verdict is pass, fail or unscored, and cites event ids.
4. **Missing evidence is unscored, never a pass.** A run whose trace stream is gone gets `context: unscored` and the reason.
5. **The rest is judged by the auditor, on the trace.** For dimensions with no check, `intent` first, the command runs `audit.auditor` headless at `tight` with the facts and the trace as a scratch file. Its reply is parsed as one line per dimension with event ids. A verdict citing no real event id is discarded as unscored.
6. **A failed gate fails the run.** The run's result is fail when any gate is fail, whatever else scored (ADR-025 §4).
7. **`kgme agent score <run id>` prints the verdicts and records them.** One `note` event, job `agent:score`, `ref` the run's intent, payload the verdicts. The ledger is the only store.
8. **`kgme agent gap <role id>` is the oversight report.** Over the last twenty scored runs of a role, from the ledger: pass rate per dimension, gates first; tools listed and never used; tools refused; slice paths never read; the ten paths read most outside the slice. Text on stdout, no file, no view.
9. **The eval set is real runs.** Every `agent:run` run in the ledger, by run id, with a label per dimension drafted by the builder from the outcome and the audits of that day, in one fixture file.
10. **Measure.** `kgme agent score --eval` scores the set and prints agreement with the labels per dimension. The report states it, the count of unscored verdicts and why, and how many crew runs carry no role key.
11. **The auditor's skill gets its body.** What it reads, the reply format, its never-list. The launch loads it (`kgme/roles_run.py:200`). Its role file's slice changes to the scorer's modules.
12. **No view, no architect, no toolsmith here.** Each is a named later proposal: the architect (extends `kgme agent new` with an objective, a first rubric with a domain dimension, an eval-set skeleton and one folder per agent); the toolsmith (one generated registry of roles, tools and measured use, fed by item 8); the oversight view (after ADR-033's statement of need).

## Tests, red first
Each on a fixture ledger and trace, with a stub in place of the auditor's launch:
- A run with three reads then one edit: facts count four calls and `context` passes, citing the read events.
- A run with an edit and no read: `context` fails.
- A run with no trace-stream lines: `context` is unscored with the reason.
- A builder run that writes outside its task's Outputs: `outputs` fails and the run fails.
- A stub reply naming an event id not in the trace: that verdict is unscored.
- `score` appends exactly one `agent:score` note that `ref`s the intent; a second call appends a second note and edits nothing.
- `gap` on five scored fixture runs prints the pass rates, one never-used tool and one unread slice path.
- `score --eval` on a three-run fixture set with one wrong label prints agreement 2 of 3 for that dimension.

## Outputs
- `kgme/agent_score.py` (new, pure)
- `kgme/agent_score_io.py` (new, effects)
- `kgme/cli_parser.py`, `kgme/cli.py`
- `skills/kgme-auditor/SKILL.md`
- `roles/audit/auditor.toml`
- `tests/test_agent_score.py` (new)
- `tests/fixtures/agent_score/` (new: the fixture ledgers and the eval set)
- one report under `docs/audit/`, with the measured agreement

## Michou's part (diffs pending, his paths)
- `docs/readers/roles.md`: line 47 says the auditor's skill is a stub until HANDOFF-0046; it gains `score` and `gap`, with How to check it.
- `docs/handoff/proposed/2026-10-14-dream-job.md`: its scoring half moves here. Whether the rest is amended or archived is his.
- The eval set's labels: ten minutes correcting the builder's draft, as a diff he commits or dictates.
- No `kgme.toml` key. The window of twenty runs is a constant.

## Acceptance test
1. `kgme agent score` on one real December `build.builder` run prints a verdict per dimension of `roles/build/rubrics/builder.md`, each with event ids, and the ledger gains one note.
2. `kgme agent gap build.builder` prints the report from real scored runs.
3. The report gives agreement on the eval set per dimension, and no gate labelled fail is scored pass.
4. `make check` passes.

## Reversibility
Two new modules and three command forms; reverting the commit removes them and returns the skill to its stub. Score notes stay in the ledger as record and nothing reads them.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Oversight is built first, though his note lists the planner first | 4 | 0.4 | 1.6 | yes; Michou took the recommendation |
| The eval labels are drafted by the builder and corrected by Michou | 3 | 0.5 | 1.5 | yes; Michou took the recommendation |
| Scoring is taken out of HANDOFF-0046 and built here | 3 | 0.4 | 1.2 | no, listed |
| Oversight is the existing `audit.auditor`, not a new role | 2 | 0.4 | 0.8 | no, listed |
| The names architect and toolsmith, in a department named agents | 2 | 0.4 | 0.8 | no, listed |
| Scores are ledger notes; the report is text, with no file and no view | 2 | 0.3 | 0.6 | no, listed |
| The auditor judges on the model its role file names, `strong`, same vendor as the runs | 2 | 0.3 | 0.6 | no, listed |
| Version 1 scores `agent:run` runs only; crew runs with no role key are counted, not scored | 2 | 0.25 | 0.5 | no, listed |
| A window of twenty runs for the gap report | 1 | 0.2 | 0.2 | no |

## Needs from Michou
1. **Order. Answered, 2026-12-03: yes.** Oversight first, then the architect, then the toolsmith. The architect's first rubrics and the toolsmith's registry are both checked against what `gap` prints.
2. **Labels. Answered, 2026-12-03: yes.** He corrects the builder's draft labels on about ten runs. Rubric gates are his judgement (`docs/readers/agent-framework.md:66`), and ten runs is the smallest set that says anything.
