---
id: AUDIT-0380
type: report
status: final
handoff: HANDOFF-0129:build
author: codex
source: inferred
sources: ["HANDOFF-0129:build", "staged diff sha256 c8298aaaebbfbc74ee1da9ddd8433dcfa14b5c744ce97876ca2f806eb1d11319"]
tier: 2
created: 2026-12-14T21:55:39-08:00
period: 2026-12-14
review_cycle: 2
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0129:build, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `c8298aaaebbfbc74ee1da9ddd8433dcfa14b5c744ce97876ca2f806eb1d11319`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/agent_score.py:174-180 (`later_run_of`), 159-171; tests/test_agent_score.py:391-411 | Closed for the tested case only. `later_run_of` reads a later run's unit from its intent summary, which `events.clip` cuts at 200 characters (`kgme/events.py:22`), with `handoff=None`. The scored run's unit comes from the whole payload task. When the later run names `HANDOFF-NNNN:task` past the cut, the units differ, no bound is found, and the earlier run still gets the integration note in `commits:` and its citable events. The tracked ledger shows the cut is real: one `build.builder` intent in `logs/ledger/2026-12.jsonl` ends "Your review unit is HANDOF…", and Parts A and B of HANDOFF-0122 show no `:task` in the visible summary. The skill's promise "before any later run of the unit" is therefore not kept. The new test uses a 33-character task, so it cannot reach this. | Bound conservatively: treat a later `agent:run` intent as bounding when its summary names the same unit, or names the same handoff with no task part, or ends in `…` without having named a different handoff. Or pass the later runs' payload tasks in from `agent_score_io`. Add a test where the later run's unit sits past character 200 and assert the first run has `commits == ()`. |
| F2 | advisory | kgme/agent_score.py:1 | Declined, stands. The module is now 561 lines against ADR-015's ~300, with no opening docstring and none on the new functions. `docs/DEBT.md` still has no `agent_score` entry. The builder is right that `docs/DEBT.md` is outside this unit's Outputs. | The conductor records the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123 item 6. |
| F3 | advisory, resolved | kgme/agent_score.py:281-283 (`is_commit`) | The untested `job == "commit"` branch is gone; only the crew `:integrated` note counts, and it is tested. | None. |
| F4 | advisory, resolved | kgme/agent_score.py:142-149 (`unit_of`); skills/kgme-auditor/SKILL.md:14 | The order is now: a unit with a task part, then the payload's handoff, then the first id in the text. The skill says the join applies to any role. | None. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | Deferred, stands. `run_scoring` reads and parses the payload twice, in `read_record` and in `read_outputs`. | Pass the parsed record to `read_outputs` at HANDOFF-0123's split. |
| F6 | cosmetic, resolved | kgme/agent_score.py:452-455 (`task_line`) | The line now reads "the summary is cut and no payload here holds it". | None. |
| F7 | cosmetic | skills/kgme-auditor/SKILL.md:15; kgme/agent_score.py:167 | The skill says the integration note is "written after the run's end". The code accepts a note anywhere after the run's intent, including during the run. The brief's `commits:` line does not state the position, which cycle 1's fix asked for. | Change the skill to "after the run's intent", or test `e["id"] <= trace.end` in `integration_of`. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/agent_score.py:174-180 (`later_run_of`), 159-171; tests/test_agent_score.py:391-411 | Closed for the tested case only. `later_run_of` reads a later run's unit from its intent summary, which `events.clip` cuts at 200 characters (`kgme/events.py:22`), with `handoff=None`. The scored run's unit comes from the whole payload task. When the later run names `HANDOFF-NNNN:task` past the cut, the units differ, no bound is found, and the earlier run still gets the integration note in `commits:` and its citable events. The tracked ledger shows the cut is real: one `build.builder` intent in `logs/ledger/2026-12.jsonl` ends "Your review unit is HANDOF…", and Parts A and B of HANDOFF-0122 show no `:task` in the visible summary. The skill's promise "before any later run of the unit" is therefore not kept. The new test uses a 33-character task, so it cannot reach this. | Bound conservatively: treat a later `agent:run` intent as bounding when its summary names the same unit, or names the same handoff with no task part, or ends in `…` without having named a different handoff. Or pass the later runs' payload tasks in from `agent_score_io`. Add a test where the later run's unit sits past character 200 and assert the first run has `commits == ()`. |
| F2 | advisory | kgme/agent_score.py:1 | Declined, stands. The module is now 561 lines against ADR-015's ~300, with no opening docstring and none on the new functions. `docs/DEBT.md` still has no `agent_score` entry. The builder is right that `docs/DEBT.md` is outside this unit's Outputs. | The conductor records the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123 item 6. |
| F3 | advisory, resolved | kgme/agent_score.py:281-283 (`is_commit`) | The untested `job == "commit"` branch is gone; only the crew `:integrated` note counts, and it is tested. | None. |
| F4 | advisory, resolved | kgme/agent_score.py:142-149 (`unit_of`); skills/kgme-auditor/SKILL.md:14 | The order is now: a unit with a task part, then the payload's handoff, then the first id in the text. The skill says the join applies to any role. | None. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | Deferred, stands. `run_scoring` reads and parses the payload twice, in `read_record` and in `read_outputs`. | Pass the parsed record to `read_outputs` at HANDOFF-0123's split. |
| F6 | cosmetic, resolved | kgme/agent_score.py:452-455 (`task_line`) | The line now reads "the summary is cut and no payload here holds it". | None. |
| F7 | cosmetic | skills/kgme-auditor/SKILL.md:15; kgme/agent_score.py:167 | The skill says the integration note is "written after the run's end". The code accepts a note anywhere after the run's intent, including during the run. The brief's `commits:` line does not state the position, which cycle 1's fix asked for. | Change the skill to "after the run's intent", or test `e["id"] <= trace.end` in `integration_of`. |

## Verdict

BLOCK, 1 blocking finding open (F1, same root cause as cycle 1, narrowed).

## Notes

- **Reviewed patch:** sha256 prefix c8298aaaebbfbc74, matching the `.sha` file. I ran nothing; `make check` (acceptance 1) is not verified here, as the sandbox is read-only.
- **Items 1 to 5:** each has a test, including the four red-first tests the handoff names.
  - Item 1: the whole task comes from the payload, with a clipped line when the payload is gone.
  - Item 2: reviews are joined by unit and window and are citable; another handoff's review and a later cycle are excluded.
  - Item 3: the commit fact comes from the crew note, `unscored` otherwise.
  - Item 4: Bash before the first write with no file-tool read gives `unscored`.
  - Item 5: every `context` pass path cites at least one read id, now counted from read calls, not parsed paths.
- **Not in this unit, by conductor ruling:** item 6, the report under `docs/audit/`, and acceptance 2 (the two live evals). I did not count them against the diff; the integration review must.
- **F1 scope:** the effect is still limited to the non-gate `pass` dimension. It stays blocking because it is the same wrong evidence fact as cycle 1, reachable through the very clipping the handoff sets out to remove. The conservative bound errs toward `unscored`, which is the handoff's safe direction.
- **Residual in `unit_of`, not raised:** a task that names a dependency's `HANDOFF-NNNN:task` before its own unit still joins the dependency. The sampled ledger tasks name their own unit first.
- **ADR-015 otherwise:** the new effect is `read_record` in the io module, the logic stays pure, and there is no TODO, no subprocess change and no new dependency.
