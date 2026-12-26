---
id: AUDIT-0463
type: report
status: final
handoff: HANDOFF-0166
author: claude-code
source: inferred
sources: ["HANDOFF-0166", "AUDIT-0453", "AUDIT-0459", "AUDIT-0461", "ADR-034", "kgme/checks/before_review.py", "kgme/checks/comments.py", "kgme/crew_io.py", "kgme/review_run.py", "tests/test_checks_moved.py", "tests/test_width.py"]
tier: 2
created: 2026-12-25T22:20:00-08:00
period: 2026-12-25
---

# HANDOFF-0166: the comment check refuses, plans are not patches, and two unreliable tests are fixed

All four items are done, so **landing this branch closes HANDOFF-0166.** A new comment or docstring now stops a review before it starts; one moved word for word only warns. The interrupt test was right to fail: it had found a real fault in how a crew stops.

## How item 1 was finished
AUDIT-0466 and AUDIT-0467 blocked because the check still only warned (finding F1). The arbiter pair asked for an addendum on 2026-12-25, and this is it:
1. `tests/fixtures/loop/builder_stub.py` and `tests/fixtures/loop/fake_codex.py` planted their seeded fault as a comment, which a refusing check stops before the toy reviewer. The seed is now a line of code, `SEED = 1`. Both files are outside the Outputs; the conductor allowed them on 2026-12-25, for the seed alone.
2. `comments.CHECK` left `ADVISORY` in `kgme/checks/before_review.py`. Only the situation check still warns by rule.
3. In `tests/test_checks_wired.py`, the `# why` case moved to the test of the refusing checks.

I searched `tests/` for other toy builders whose diff goes through the checks and adds a comment or a docstring, and found none. The `# SEED` lines left in `tests/test_loop.py` are hand-written patches given straight to the arbiters, so no check reads them.

## What was built
1. **A moved comment is told apart from a new one.**
   - A comment or docstring counts as moved only as often as the whole diff removes the same words. A second copy is new. So is a moved one with a changed word.
   - Spaces and line breaks are ignored, so a docstring that moves into a class still counts as moved.
   - The toy builders in `tests/test_crew_run.py` and `tests/test_crew_resume.py` now write a line of code, not a comment.
2. **A plan is not checked as a diff.** The crew's plan loop says that its review is a plan (`is_plan`). Nothing reads the text or the unit's name to decide. `kgme review` never says it, so a real diff given to it is always checked, even under a `:plan` name.
3. **A refused integration diff leaves a `gate:` note** marked `scope=checks`, as a task's does. No reviewer starts and no green gate is written.
4. **The approval test** finds its approval by its key.
5. **An interrupt during a crew's start stops every build.** See below.

## The comment check on the last thirty merges
Read from git alone, each as the branch's own diff, `d3ef6ea` to `9042484`, before the check refused. This is what it would have refused.

| | before | now |
|---|---|---|
| merges it would refuse | 1 | 1 |
| findings that would refuse | 33 | 1 |
| moved lines that only warn | 0 | 32 |

The merge is `95e77b4` (HANDOFF-0145). The finding left is the docstring of `kgme/cli_parser.py`, where two lines were rewritten in place. **The conductor judged on 2026-12-25 that it is not a false alarm**, so the count is zero: the handoff asks that a changed word be refused. The cost of refusing is that a builder who must correct an old docstring has to delete it or leave it alone.

## The interrupt test
- **How often it failed:** about 1 run in 20, in 1,500 runs beside one other test run. A single run alone passed.
- **Cause:** Ctrl-C can arrive while Python is still starting a build's thread. Python 3.13 then raises `RuntimeError: release unlocked lock` in place of `KeyboardInterrupt`. `run_builds` did not recognise it, so it stopped with an error and left the other builds running.
- **Fix:** `run_builds` in `kgme/crew_io.py` now treats that error as the interrupt it hides. Any other `RuntimeError` passes through as before. The old test is unchanged, and a new one produces the fault every time.
- **After:** 1,500 of 1,500 runs passed, beside three other test runs.

## Named, not edited
`tests/policy/test_agents_sessions.py:239` also takes the last event of the shared test ledger, there the last `session` note. Another run could turn it red. It is outside the Outputs and in the live agent suite. The other tests that read that ledger filter by their own run or unit, or use a ledger of their own.

## How it was tested
- **Red first:** 12 cases in `tests/test_checks_moved.py`, 9 in `tests/test_checks_wired.py`, and one each in `tests/test_width.py`, `tests/test_crew_run.py` and `tests/test_crew_integration_diff.py`. The others passed from the start and guard what must not change, such as a diff under a `:plan` name. The moved-line cases were also seen red with the new rule switched off. In the addendum, the `# why` case was red until the check left `ADVISORY`.
- **The sandbox** refuses writes to the main checkout's test ledger and refuses `ps`. So I ran the crew and loop tests through a scratch file that gives them a ledger of their own and, for the loop tests that plant the seed, an empty process list. The review's gate runs them as they are.
- **The merge count and the repeated runs** were scratch pytest files in `logs/scratch/`, not committed.

## How to check it
`uv run --frozen pytest -q tests/test_checks.py tests/test_checks_moved.py tests/test_checks_wired.py tests/test_crew_run.py tests/test_crew_resume.py tests/test_crew_integration_diff.py tests/test_width.py tests/test_loop.py tests/test_loop_codex.py`
