---
id: AUDIT-0379
type: report
status: final
handoff: HANDOFF-0129:build
author: codex
source: inferred
sources: ["HANDOFF-0129:build", "staged diff sha256 30d0169c411c57c2dae68cd8544308f31b467c296e5cbbaac9a004a78bda5de7"]
tier: 2
created: 2026-12-14T21:42:48-08:00
period: 2026-12-14
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0129:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `30d0169c411c57c2dae68cd8544308f31b467c296e5cbbaac9a004a78bda5de7`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/agent_score.py:157-168 (`integration_of`); tests/test_agent_score.py:433-451 | Item 3 makes a fact of "a commit made during the run". `integration_of` joins the crew's `task:<task>:integrated` note from anywhere after the run's intent, with no upper bound except a later `task:<task>:start`. `kgme/crew_io.py:913` writes that start once per task per crew run, not per builder session. So every `agent:run` of the same named unit before the integration gets the note in `commits:` and in its citable events, including an earlier run whose work was BLOCKed and redone by a later run. The brief then presents another run's commit as this run's, under a line the skill describes as "commit events for the run". The test hides the case: it scores `bare` (same unit) before the note is written, and scoring it afterwards would attribute the commit to it too. The effect is limited to the non-gate `pass` dimension, but it is a wrong evidence fact. | Attribute the integration only to the last `agent:run` of the unit before it (return `[]` when a later `agent:run` intent naming the same unit lies between `trace.end` and the note). Say in the brief line that the note follows the run's end. Add a test with two runs of one unit and one integration, asserting the first has `commits == ()`. |
| F2 | advisory | kgme/agent_score.py:1 | The module goes from about 456 to 551 lines against ADR-015's ~300. It has no opening docstring, and none of the new functions (`unit_of`, `is_review_of`, `integration_of`, `with_record`, `is_commit`, `task_line`, `read_record`) carries one. The breach predates this diff and the handoff names HANDOFF-0123 item 6 as the split, but `docs/DEBT.md` has no `agent_score` entry. | Record the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123. Give at least `with_record` and `integration_of` a docstring stating the join rule. |
| F3 | advisory | kgme/agent_score.py:269-273 (`is_commit`) | The `job == "commit"` outcome branch has no test; only the crew note is exercised. Nothing in the diff shows that a `kgme commit` outcome ever lands in a run's trace. | Add a test with a `commit` outcome parented in the run's session, or drop the branch until the record shows one. |
| F4 | advisory | kgme/agent_score.py:142-147 (`unit_of`), 171-195 | The join is not limited to builder roles, though item 2 says "a builder run's trace". The first handoff id in the task text also wins over the payload's `handoff`, so a task that mentions a dependency first and names no `:task` joins the wrong handoff's reviews. | Prefer the payload's handoff when the task names several ids and none carries a task. State in the skill that the join applies to any role. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | `run_scoring` reads and hashes the payload twice, once in `read_record` and once in `read_outputs`. | Pass the parsed record to `read_outputs` when the module is split. |
| F6 | cosmetic | kgme/agent_score.py:444 | The clipped line says "the payload is not here" when the payload is present but holds no `task` key. | Reword to "the payload holds no task here". |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/agent_score.py:157-168 (`integration_of`); tests/test_agent_score.py:433-451 | Item 3 makes a fact of "a commit made during the run". `integration_of` joins the crew's `task:<task>:integrated` note from anywhere after the run's intent, with no upper bound except a later `task:<task>:start`. `kgme/crew_io.py:913` writes that start once per task per crew run, not per builder session. So every `agent:run` of the same named unit before the integration gets the note in `commits:` and in its citable events, including an earlier run whose work was BLOCKed and redone by a later run. The brief then presents another run's commit as this run's, under a line the skill describes as "commit events for the run". The test hides the case: it scores `bare` (same unit) before the note is written, and scoring it afterwards would attribute the commit to it too. The effect is limited to the non-gate `pass` dimension, but it is a wrong evidence fact. | Attribute the integration only to the last `agent:run` of the unit before it (return `[]` when a later `agent:run` intent naming the same unit lies between `trace.end` and the note). Say in the brief line that the note follows the run's end. Add a test with two runs of one unit and one integration, asserting the first has `commits == ()`. |
| F2 | advisory | kgme/agent_score.py:1 | The module goes from about 456 to 551 lines against ADR-015's ~300. It has no opening docstring, and none of the new functions (`unit_of`, `is_review_of`, `integration_of`, `with_record`, `is_commit`, `task_line`, `read_record`) carries one. The breach predates this diff and the handoff names HANDOFF-0123 item 6 as the split, but `docs/DEBT.md` has no `agent_score` entry. | Record the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123. Give at least `with_record` and `integration_of` a docstring stating the join rule. |
| F3 | advisory | kgme/agent_score.py:269-273 (`is_commit`) | The `job == "commit"` outcome branch has no test; only the crew note is exercised. Nothing in the diff shows that a `kgme commit` outcome ever lands in a run's trace. | Add a test with a `commit` outcome parented in the run's session, or drop the branch until the record shows one. |
| F4 | advisory | kgme/agent_score.py:142-147 (`unit_of`), 171-195 | The join is not limited to builder roles, though item 2 says "a builder run's trace". The first handoff id in the task text also wins over the payload's `handoff`, so a task that mentions a dependency first and names no `:task` joins the wrong handoff's reviews. | Prefer the payload's handoff when the task names several ids and none carries a task. State in the skill that the join applies to any role. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | `run_scoring` reads and hashes the payload twice, once in `read_record` and once in `read_outputs`. | Pass the parsed record to `read_outputs` when the module is split. |
| F6 | cosmetic | kgme/agent_score.py:444 | The clipped line says "the payload is not here" when the payload is present but holds no `task` key. | Reword to "the payload holds no task here". |

## Verdict
BLOCK, 1 blocking finding open (F1).

## Notes
- I reviewed the patch with sha256 prefix `30d0169c411c57c2`, which matches the `.sha` file. I ran nothing: `make check` and the red-before, green-after claim are not verified here, which is a sandbox limit and not a finding.
- **Items 1, 2, 4 and 5 hold on reading.**
  - **Item 1:** the payload carries `task` (`kgme/roles_run.py:214`), and the clipped detection matches both `events.clip` and `conductor.tag`.
  - **Item 2:** the window join is bounded by the intent and outcome ids, and joined ids are citable; the PASS-review test covers this.
  - **Item 4:** Bash before the first write with no file-tool read gives `unscored` with the "may be in Bash" reason.
  - **Item 5:** every `context` pass path cites a read id, including a read with no parsed path.
- **Tests:** all four red-first tests the handoff names are present, plus the clipped and commit cases.
- **Dispositions:** the diff matches all four.
  - It writes nothing under `docs/audit/`.
  - Acceptance 2 is live evidence owed by the conductor's second task.
  - The join is by unit and window, and the skill text says so.
  - Item 6 is not built, and no hook or sync code is touched.
- **Outputs:** `tests/fixtures/agent_score/` is unchanged by this diff. `eval.toml` already carries the 2026-12-14 context labels.
- **ADR-015, other points:** no `TODO`, no `shell=True`, no new subprocess, no new dependency. The one new effect is `read_record`, in the io module. The logic module imports nothing from the effects layer.
