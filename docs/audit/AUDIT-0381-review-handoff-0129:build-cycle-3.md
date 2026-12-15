---
id: AUDIT-0381
type: report
status: final
handoff: HANDOFF-0129:build
author: codex
source: inferred
sources: ["HANDOFF-0129:build", "staged diff sha256 2973c5e698f6d6224f325fdf7db3cb77c2222bcf703cdefdef8f9fd0d6572be9"]
tier: 2
created: 2026-12-14T22:14:42-08:00
period: 2026-12-14
review_cycle: 3
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0129:build, cycle 3

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `2973c5e698f6d6224f325fdf7db3cb77c2222bcf703cdefdef8f9fd0d6572be9`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/agent_score.py:175-189 (`later_run_of`, `may_be_unit`); tests/test_agent_score.py:423-435 | The bound is now conservative, as cycle 2 asked. A later `agent:run` intent of the same role bounds the integration note when its summary names the unit, names the same handoff with no task part, or ends in `…` without naming a different handoff. The three HANDOFF-0122 summaries in `logs/ledger/2026-12.jsonl` now all bound: Parts A and B through the bare handoff id, Part C ("Your review unit is HANDOF…") through the clipped branch. The new test was red against the cycle 2 code, where `unit_of(summary, None)` gave `(HANDOFF-9001, "")` and not `(HANDOFF-9001, "build")`. | None. |
| F2 | advisory | kgme/agent_score.py:1 | Declined, stands. The module is about 570 lines against ADR-015's ~300, with no opening docstring and none on the new functions (`unit_of`, `is_review_of`, `integration_of`, `later_run_of`, `may_be_unit`, `with_record`, `is_commit`, `task_line`, `read_record`). `docs/DEBT.md` is outside this unit's Outputs. | The conductor records the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123 item 6. |
| F3 | advisory, resolved | kgme/agent_score.py:290-292 (`is_commit`) | Unchanged since cycle 2: only the crew `:integrated` note counts, and it is tested. | None. |
| F4 | advisory, resolved | kgme/agent_score.py:143-150 (`unit_of`); skills/kgme-auditor/SKILL.md:14 | Unchanged since cycle 2. | None. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | Deferred, stands. `run_scoring` reads and parses the payload twice, in `read_record` and in `read_outputs`. | Pass the parsed record to `read_outputs` at HANDOFF-0123's split. |
| F6 | cosmetic, resolved | kgme/agent_score.py:461-464 (`task_line`) | Unchanged since cycle 2. | None. |
| F7 | cosmetic, resolved | skills/kgme-auditor/SKILL.md:15; kgme/agent_score.py:34, 450 | The skill now says the note is "written after the run's intent and before any later run of its role that may be the same unit". The brief's `commits:` line carries the same position through `COMMITS`. Skill, brief and code agree. | None. |
| F8 | advisory | tests/test_agent_score.py:423-435; kgme/agent_score.py:189 | The new test does not reach the branch its name describes. `LONG_TASK` opens with "build HANDOFF-9001, ", so the later run's visible summary names the bare handoff and `may_be_unit` returns at line 187. The last line (`task.endswith(CLIPPED) and all(...)`) has no test, and it is the branch the real Part C summary depends on. It reads correct. | Add a case whose later task names no handoff in its first 150 characters and the unit past the cut, and one that names a different handoff there, asserting bound and not bound. |
| F9 | advisory | kgme/agent_score.py:189; dispositions, cycle 2 F1 | The disposition's sentence "a commit given to the wrong run is not possible through a clipped summary" is too strong. A later run of the same unit whose visible summary names only a different handoff, with its own unit past the cut, does not bound, so the earlier run still gets the note. No builder intent in the tracked December ledger has that shape: every one names its own handoff in the visible part. This is the exemption my cycle 2 fix asked for, so it is no defect of this diff against that fix. | At HANDOFF-0123's split, pass the later runs' payload units in from `agent_score_io` so the bound does not rest on the summary. Until then the skill's "may be the same unit" is the honest wording. |

## Verdict

PASS

## Reviewer text

Review is done; I read the handoff, ADR-015, ADR-016, the patch and the code around it, and checked the cycle 2 fix against the tracked ledger's real builder summaries.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/agent_score.py:175-189 (`later_run_of`, `may_be_unit`); tests/test_agent_score.py:423-435 | The bound is now conservative, as cycle 2 asked. A later `agent:run` intent of the same role bounds the integration note when its summary names the unit, names the same handoff with no task part, or ends in `…` without naming a different handoff. The three HANDOFF-0122 summaries in `logs/ledger/2026-12.jsonl` now all bound: Parts A and B through the bare handoff id, Part C ("Your review unit is HANDOF…") through the clipped branch. The new test was red against the cycle 2 code, where `unit_of(summary, None)` gave `(HANDOFF-9001, "")` and not `(HANDOFF-9001, "build")`. | None. |
| F2 | advisory | kgme/agent_score.py:1 | Declined, stands. The module is about 570 lines against ADR-015's ~300, with no opening docstring and none on the new functions (`unit_of`, `is_review_of`, `integration_of`, `later_run_of`, `may_be_unit`, `with_record`, `is_commit`, `task_line`, `read_record`). `docs/DEBT.md` is outside this unit's Outputs. | The conductor records the size and docstring gap in `docs/DEBT.md` against HANDOFF-0123 item 6. |
| F3 | advisory, resolved | kgme/agent_score.py:290-292 (`is_commit`) | Unchanged since cycle 2: only the crew `:integrated` note counts, and it is tested. | None. |
| F4 | advisory, resolved | kgme/agent_score.py:143-150 (`unit_of`); skills/kgme-auditor/SKILL.md:14 | Unchanged since cycle 2. | None. |
| F5 | advisory | kgme/agent_score_io.py:101, 115 | Deferred, stands. `run_scoring` reads and parses the payload twice, in `read_record` and in `read_outputs`. | Pass the parsed record to `read_outputs` at HANDOFF-0123's split. |
| F6 | cosmetic, resolved | kgme/agent_score.py:461-464 (`task_line`) | Unchanged since cycle 2. | None. |
| F7 | cosmetic, resolved | skills/kgme-auditor/SKILL.md:15; kgme/agent_score.py:34, 450 | The skill now says the note is "written after the run's intent and before any later run of its role that may be the same unit". The brief's `commits:` line carries the same position through `COMMITS`. Skill, brief and code agree. | None. |
| F8 | advisory | tests/test_agent_score.py:423-435; kgme/agent_score.py:189 | The new test does not reach the branch its name describes. `LONG_TASK` opens with "build HANDOFF-9001, ", so the later run's visible summary names the bare handoff and `may_be_unit` returns at line 187. The last line (`task.endswith(CLIPPED) and all(...)`) has no test, and it is the branch the real Part C summary depends on. It reads correct. | Add a case whose later task names no handoff in its first 150 characters and the unit past the cut, and one that names a different handoff there, asserting bound and not bound. |
| F9 | advisory | kgme/agent_score.py:189; dispositions, cycle 2 F1 | The disposition's sentence "a commit given to the wrong run is not possible through a clipped summary" is too strong. A later run of the same unit whose visible summary names only a different handoff, with its own unit past the cut, does not bound, so the earlier run still gets the note. No builder intent in the tracked December ledger has that shape: every one names its own handoff in the visible part. This is the exemption my cycle 2 fix asked for, so it is no defect of this diff against that fix. | At HANDOFF-0123's split, pass the later runs' payload units in from `agent_score_io` so the bound does not rest on the summary. Until then the skill's "may be the same unit" is the honest wording. |

## Verdict

PASS: no blocking finding stands open.

## Notes

- **Reviewed:** `logs/scratch/review-handoff-0129-build.patch`, sha256 prefix 2973c5e698f6d622, matching the `.sha` file beside it.
- **Not run:** `make check` and pytest, because the sandbox is read-only. Acceptance 1 rests on the builder's stated red-then-green.
- **What items 1 to 5:** each has a test in the diff.
  - Item 1: the whole 600-character task, and the clipped line when the payload is gone.
  - Item 2: a PASS review of the unit inside the window is listed and citable; another unit's review and a later cycle are excluded.
  - Item 3: the commit is a fact from the integration note, and `unscored` where the record holds none.
  - Item 4: Bash, then Edit, and no read leaves `context` unscored with the reason.
  - Item 5: a `context` pass cites a read whose path was not parsed.
- **Not in this unit, by the conductor's ruling in the dispositions:** item 6, acceptance 2 and the report under `docs/audit/`. I did not count them against the diff.
- **Fixtures:** `tests/fixtures/agent_score/` is in the task's Outputs and untouched by the diff. `eval.toml` already carries `context` labels of pass and unscored and none of fail, which fits Michou's "live" answer. I did not check each label against a live run.
- **ADR-015 otherwise:** the new disk read is `read_record` in the io module, and the logic module stays pure. The diff adds no TODO, subprocess or dependency.
- **Same-role bound:** `later_run_of` only looks at later runs with the same role key. A later run of the unit by another role does not bound, and the skill says "of its role", so the two agree.
