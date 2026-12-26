---
id: AUDIT-0463
type: report
status: final
handoff: HANDOFF-0166
author: claude-code
source: inferred
sources: ["HANDOFF-0166", "AUDIT-0453", "AUDIT-0459", "AUDIT-0461", "ADR-034", "kgme/checks/comments.py", "kgme/crew_io.py", "kgme/review_run.py", "tests/test_checks_moved.py", "tests/test_width.py"]
tier: 2
created: 2026-12-25T22:20:00-08:00
period: 2026-12-25
---

# HANDOFF-0166: plans are not patches, two unreliable tests are fixed, and the comment check still warns

Items 2, 3 and 4 are done. **Item 1 is done except its last step: the comment check knows a moved line, but it still only warns.** Making it refuse would turn tests red whose toy builders I may not edit. The interrupt test was right to fail: it had found a real fault in how a crew stops.

## What is left, and the exact change
`tests/fixtures/loop/builder_stub.py` and `tests/fixtures/loop/fake_codex.py` plant their seeded fault as a comment, `return a + b  # SEED`. Their diffs go through the checks, so a refusing comment check stops them before the toy reviewer. That breaks the tests in `tests/test_loop.py` and `tests/test_loop_codex.py` that need the seed to be reviewed. I found this by reading the files, because those tests cannot run in this sandbox. Both files are outside the Outputs, so I stopped there.

**The arbiter pair ruled on this on 2026-12-25 (finding F1, after AUDIT-0466 and AUDIT-0467 blocked on it): items 2 to 4 land now, and HANDOFF-0166 stays open on item 1 until an addendum does the steps below.** So landing this branch must not close the handoff.

To finish, in one change:
1. In those two files, write the seed as code, not as a comment.
2. Take `comments.CHECK` out of `ADVISORY` in `kgme/checks/before_review.py`.
3. In `tests/test_checks_wired.py`, move the `# why` case from the test of the two warning checks to the test of the refusing ones.

With steps 2 and 3 in place and step 1 not, `test_checks*.py`, `test_width.py`, `test_crew_resume.py`, `test_crew_run.py`, `test_crew_integration_diff.py`, `test_crew_vendor.py` and `test_crew_trial_tree.py` were green.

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
Read from git alone, each as the branch's own diff, `d3ef6ea` to `9042484`. This is what would be refused if the check refused.

| | before | now |
|---|---|---|
| merges it would refuse | 1 | 1 |
| findings that would refuse | 33 | 1 |
| moved lines that only warn | 0 | 32 |

The merge is `95e77b4` (HANDOFF-0145). The finding left is the docstring of `kgme/cli_parser.py`, where two lines were rewritten in place. I do not count it as a false alarm: the handoff asks that a changed word be refused, and AUDIT-0453 did not count it either. **The conductor judges this.** The cost of refusing is that a builder who must correct an old docstring has to delete it or leave it alone.

## The interrupt test
- **How often it failed:** about 1 run in 20, in 1,500 runs beside one other test run. A single run alone passed.
- **Cause:** Ctrl-C can arrive while Python is still starting a build's thread. Python 3.13 then raises `RuntimeError: release unlocked lock` in place of `KeyboardInterrupt`. `run_builds` did not recognise it, so it stopped with an error and left the other builds running.
- **Fix:** `run_builds` in `kgme/crew_io.py` now treats that error as the interrupt it hides. Any other `RuntimeError` passes through as before. The old test is unchanged, and a new one produces the fault every time.
- **After:** 1,500 of 1,500 runs passed, beside three other test runs.

## Named, not edited
`tests/policy/test_agents_sessions.py:239` also takes the last event of the shared test ledger, there the last `session` note. Another run could turn it red. It is outside the Outputs and in the live agent suite. The other tests that read that ledger filter by their own run or unit, or use a ledger of their own.

## How it was tested
- **Red first:** 12 cases in `tests/test_checks_moved.py`, 9 in `tests/test_checks_wired.py`, and one each in `tests/test_width.py`, `tests/test_crew_run.py` and `tests/test_crew_integration_diff.py`. The others passed from the start and guard what must not change, such as a diff under a `:plan` name. I rewrote the moved-line cases once the check stayed advisory, and saw them red again with the new rule switched off.
- **The sandbox** refuses writes to the main checkout's test ledger, so I ran `tests/test_crew_run.py` through a scratch file that gives it a ledger of its own. The review's gate runs it as it is.
- **The merge count and the repeated runs** were scratch pytest files in `logs/scratch/`, not committed.

## How to check it
`uv run --frozen pytest -q tests/test_checks.py tests/test_checks_moved.py tests/test_checks_wired.py tests/test_crew_run.py tests/test_crew_resume.py tests/test_crew_integration_diff.py tests/test_width.py`
