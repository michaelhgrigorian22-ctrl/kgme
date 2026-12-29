---
id: AUDIT-0497
type: report
status: final
handoff: HANDOFF-0176:real
author: codex
source: inferred
sources: ["HANDOFF-0176:real", "staged diff sha256 0aa55c120a9f77d464e40f841f93d0c61c011c8fa424af385d06b9044a2b4342"]
tier: 2
created: 2026-12-28T22:54:43-07:00
period: 2026-12-28
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0176:real, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `0aa55c120a9f77d464e40f841f93d0c61c011c8fa424af385d06b9044a2b4342`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-28-two-real-jobs.md:57 | The handoff's How step 2 asks for the sha256 of each file in both places. The report gives the clone's six hashes only and says the hashes here are "not measured", because the builder's session refused `shasum`. The equality of the two copies rests on a read-through, which the report itself calls weaker than a hash. This sandbox cannot run `shasum` either, so the gap stays open. | Before landing, the conductor runs the report's first "How to check it" command and records the six hashes beside the clone's. A mismatch would mean the table's minutes and dollars describe different code. |
| F2 | advisory | docs/audit/2026-12-28-two-real-jobs.md:64 | The task's check is "red before and green after", and the report says the new tests were never seen red here. By reading, both are red on the parent commit. `tests/policy/test_sessionnotes.py` fails at import, as `sessionnotes` does not exist there. `tests/test_job_day.py` fails on every machine: the old `datetime.now().astimezone()` gives 2026-10-23 in Denver and Tokyo, where the Los Angeles case expects 2026-10-22, and 2026-10-22 in Los Angeles, where the Tokyo case expects 2026-10-23. | None needed in the diff. For a run on record, the conductor can run the check once at `83d1218` with the two new test files copied in. |
| F3 | advisory | docs/handoff/2026-12-28-two-real-jobs.md:32 | The handoff's Outputs name five paths. The diff adds two more, `tests/policy/sessionnotes.py` and `tests/policy/test_sessionnotes.py`. The task's own Outputs name both, so this is inside this task's measure, but the integration review will meet two files the handoff does not list. | The integration review rules on it. The helper is the smallest way to test job 2 without a model. |
| F4 | advisory | docs/audit/2026-12-28-two-real-jobs.md:2 | The report takes `AUDIT-0496`, the next id after the two review audits 0494 and 0495. If this review's audit is numbered from the main checkout, where the report is not yet present, both could get 0496. | The conductor checks the id at landing and renumbers the report if the review audit took it. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-28-two-real-jobs.md:57 | The handoff's How step 2 asks for the sha256 of each file in both places. The report gives the clone's six hashes only and says the hashes here are "not measured", because the builder's session refused `shasum`. The equality of the two copies rests on a read-through, which the report itself calls weaker than a hash. This sandbox cannot run `shasum` either, so the gap stays open. | Before landing, the conductor runs the report's first "How to check it" command and records the six hashes beside the clone's. A mismatch would mean the table's minutes and dollars describe different code. |
| F2 | advisory | docs/audit/2026-12-28-two-real-jobs.md:64 | The task's check is "red before and green after", and the report says the new tests were never seen red here. By reading, both are red on the parent commit. `tests/policy/test_sessionnotes.py` fails at import, as `sessionnotes` does not exist there. `tests/test_job_day.py` fails on every machine: the old `datetime.now().astimezone()` gives 2026-10-23 in Denver and Tokyo, where the Los Angeles case expects 2026-10-22, and 2026-10-22 in Los Angeles, where the Tokyo case expects 2026-10-23. | None needed in the diff. For a run on record, the conductor can run the check once at `83d1218` with the two new test files copied in. |
| F3 | advisory | docs/handoff/2026-12-28-two-real-jobs.md:32 | The handoff's Outputs name five paths. The diff adds two more, `tests/policy/sessionnotes.py` and `tests/policy/test_sessionnotes.py`. The task's own Outputs name both, so this is inside this task's measure, but the integration review will meet two files the handoff does not list. | The integration review rules on it. The helper is the smallest way to test job 2 without a model. |
| F4 | advisory | docs/audit/2026-12-28-two-real-jobs.md:2 | The report takes `AUDIT-0496`, the next id after the two review audits 0494 and 0495. If this review's audit is numbered from the main checkout, where the report is not yet present, both could get 0496. | The conductor checks the id at landing and renumbers the report if the review audit took it. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `0aa55c120a9f77d4`, matching the `.sha` file beside it.
- **Not run:** nothing was executed. The report's "12 passed" and "5 passed" are the builder's statements, and the green half of the check was confirmed by reading only.
- **Job 1:** both entry points now read the config once and pass the same `settings` to `brief_read.read_today` and to the run, as `kgme/commands/daily.py:21` and `kgme/commands/brief.py:22` do. No `datetime.now().astimezone()` is left in `jobs/`.
- **Job 1 test:** the instant 2026-10-23T06:30Z is 22 October in Los Angeles and 23 October in Denver and Tokyo. Each entry point runs under all three machine zones against both config zones, and `--date` is shown to pass through.
- **Job 2:** `copy.parent.name` at `tests/policy/test_agents_sessions.py:240` is the run id that `write_level` gives `session.write_note` at line 173, and `ledger.read` filters on `run_id` (`kgme/ledger.py:219`). The old line took the last `session` event of the shared ledger.
- **Job 2 test:** the five tests cover another run's note written later, written earlier, no note of one's own (a `LookupError`), several notes of one run, and a same-run event of another job.
- **Live tier:** the changed line in `test_agents_sessions.py` was not exercised, as its 10 tests call real models. Its evidence is the reading above plus the model-free tests of the helper.
- **ADR-015:** every touched file is under 300 lines (the largest, `test_agents_sessions.py`, is about 290). The new helper is named `read_session_note`. New code has no comment, docstring, TODO, subprocess or dependency.
- **Disposition verified:** the report's pending column is left as "pending", with the line saying the conductor fills it in on the board.
- **Left to the integration review:** `make check` (acceptance 1) has not met this code, as the report says. The table for both jobs (acceptance 2) is present, with minutes, dollars, cycles and the help the lab needed.
