---
id: AUDIT-0453
type: report
status: final
handoff: HANDOFF-0158
author: claude-code
source: inferred
sources: ["HANDOFF-0158", "HANDOFF-0164", "HANDOFF-0160", "AUDIT-0411", "AUDIT-0427", "ADR-034", "ADR-041", "kgme/checks/before_review.py", "kgme/checks/patch.py", "tests/test_checks_wired.py"]
tier: 2
created: 2026-12-25T21:05:00-08:00
period: 2026-12-25
---

# HANDOFF-0158, part A: the checks run before every review

Every review now runs five code checks on its diff before a reviewer starts. **Three of them refuse: unsafe calls, tests on live state, and outcomes with no intent. Two only warn, because they gave false alarms on past merges: comments, and the five situations.**

Items 1, 2, 3, 8, 9 and 10 are built. **Items 4 to 7 are not built here.** By the conductor's ruling they are HANDOFF-0164, because landing this branch closes this handoff.

## What was built
1. **Checks 2, 4, 6, 7 and 8 before a reviewer (item 1).** They run inside the review cycle that the Claude, Codex and Nous routes share, for first and second reviews, the crew's integration review, and `--skip-check`.
   - `kgme review` and a crew's Codex task also run them before `make check`.
   - A refusal prints file, line and reason and exits 2, the code of a red gate. It writes no cycle, verdict or audit.
   - A check that raises refuses and names itself, even one that only warns. A diff that cannot be read is refused too.
   - The gate is unchanged, so a documents-only diff keeps its short one.
2. **Only added or changed lines are refused (item 2).** A finding on an untouched line that the diff causes, such as a deleted line that read an exit code, is now printed as advisory. Before, it had the same class as the rest.
3. **The plan check warns (item 3).** `kgme crew` prints its findings and keeps them beside the plan as `plan-<n>-warnings.txt`. `kgme crew check-plan` prints them too. Neither refuses for them, nor if the check itself fails.
4. **The reviewer's prompt (item 8).** The edit was accepted. The request for docstrings is replaced by "no comment or docstring in new code (ADR-034; never ask for one)".
5. **Leftovers (item 9).** The `situation` marker is registered. `gzip.open` and seven like it are read by their mode argument. A first word that is not a mode, such as a file name, no longer counts as one.
6. **Two PASSes (item 10)** for `kgme/gate.py`, `gate_run.py`, `review_run.py`, `review_io.py`, `kgme/checks/` and the `Makefile`, and, as AUDIT-0427 recommends, `nous_review.py`, `nous_send.py` and `review_trial.py`.

## What fired on past merges
Each merge was read from git as the branch's own diff. The ten run from `c2ffb5f` to `b493bdb`, the thirty from `553c4ff` to `b493bdb`.

| check | last 10 merges | last 30 | false alarms | now |
|---|---|---|---|---|
| 2 unsafe calls | 3 | 25 | none by its rule | refuses |
| 4 live state | 0 | 0 | none | refuses |
| 6 outcome with no intent | 0 | 1 | none | refuses |
| 7 comments | 0 | 33 | 32, all in one merge | warns |
| 8 situations | 25 | 105 | at least 3 in the last 10 | warns |

- **Check 2:** all 25 are real calls with no timeout or an unread exit code, and 19 are in tests. One was moved from another file, not new.
- **Check 7:** the 32 are old comments and docstrings that `95e77b4` (HANDOFF-0145) moved out of `kgme/cli.py` and `kgme/cli_parser.py`. That merge is the 14th back, outside the ten. Refusing also turned toy crews red in `tests/test_crew_resume.py`, `test_width.py` and `test_crew_integration_diff.py`, which are outside this task's Outputs.
- **Check 8:** the three clear false alarms are `kgme/rules_io.py:189` and `kgme/alert_io.py:151`, where taking a lock counts as a write, and `kgme/review_run.py:257`, where only the text of an existing ledger line changed. I did not judge the other 22 one by one. None of these branches could have passed, since the marker was not in use.

**To make one refuse again,** take its name out of `ADVISORY` in `kgme/checks/before_review.py`. For check 7, first let it recognise a moved line and change the toy builders' comment-only files. For check 8, stop counting locks and edits of an existing write.

## A folder I read that the guard refuses
The task allowed the recorded patches under `logs/scratch/evidence` if I could read them. My first replay read them, and the saved crew plans, through a pytest script. Only later did the guard refuse a direct read of both folders. I stopped, disabled that script, and based the table above on git alone. Nothing was changed there.

That run is the only count I have for item 3: the plan check fired 49 times on 30 of 40 saved plans. At least 19 are false alarms: 16 name a Hermes folder outside this repository, and 3 name new files under `tests/`, where a builder may always write. **The conductor should confirm this** with `kgme crew check-plan <file>` before deciding.

## Choices to know about
- **Check 7 warns by a ruling of the arbiter pair** on finding F1, on 2026-12-25, after AUDIT-0457 and AUDIT-0458 blocked on it. Item 1 and ADR-034 say it refuses, and its false alarms lie outside the ten merges. Both arbiters ruled it advisory for this diff, with the follow-up named below.
- **Check 8 warns, and an untouched line is never refused, by the task's own words:** "If a check gives a false alarm there, make it advisory and say so" and "judge only the lines the diff adds or changes". The price is real: a deleted line that breaks an old call only warns, and the reviewer does not see the warning.
- **A Codex task refused by the checks leaves a red `gate:` note,** marked `scope=checks`. The crew restarts the builder with the findings. Without a note it could do so forever; with it, three refusals whose count does not fall halt the task. `kgme review` writes nothing on a refusal.
- **The integration review is checked after its gate,** not before. The tasks' own diffs were checked first.
- **`kgme review trial` is not checked.** It measures a reviewer on old, faulty diffs.
- **A text with no `diff --git` line has nothing to check.** Plans reach the reviewer this way. A half-formed diff is refused.
- **A new file is read from the diff itself, a changed one from git** by the ids in the diff. So `--patch` with a changed file is refused where git does not hold both versions.

## Left for others
- **A follow-up handoff that makes check 7 refuse,** by the ruling. The conductor opens it; I may not write there. It names `tests/test_crew_resume.py`, `tests/test_width.py` and `tests/test_crew_integration_diff.py`, and `tests/test_crew_run.py`, which holds the shared toy builder. It makes a moved line advisory, changes the toy files that hold only a comment, and takes `comments.CHECK` out of `ADVISORY`.
- **Acceptance step 2, the conductor's:** the next three builder tasks, and what fired.
- **`kgme/commands/review.py` and `kgme/crew_io.py` are not in the two-PASS list,** though they start the gate and the review. The handoff does not name them. I suggest adding them.
- **`docs/readers/review-loop.md`** does not mention the checks yet. It is outside the Outputs.
- **This branch was reviewed by the old code** in the main checkout, so stubs prove the wiring.

## How it was tested
- **Red first:** `tests/test_checks_wired.py` could not import its modules, and 13 new cases in `tests/test_checks.py` and `tests/test_land_two.py` failed. Four test functions came after the code: the three refusing checks, the two warning ones, `check-plan`, and a check that raises, which I rewrote.
- **The first gate was red, by my change:** four tests in `tests/test_loop.py`, whose toy builder works in a repository of its own, so git had no text for its new file. New files are now read from the diff. The test for that was red first.
- **Green now:** those files, and the landing, crew, gate and rules tests I ran.
- **Red in this sandbox:** tests that write the main checkout's test ledger, in `test_review_run.py`, `test_crew_run.py`, `test_loop.py`, `test_loop_codex.py` and `test_crew_cost.py`, and one in `test_atlas.py` that makes a folder outside the workspace. The first two were red before my change.
- **Not run here:** `tests/test_crew_plan.py` and `tests/test_merge_gate.py`. The guard refused two of my commands because of names inside test files.
- **The review's gate, outside the sandbox, ran all of these files.** Its first run failed only the four tests above. Its second was green, and the review of AUDIT-0457 followed it.

## How to check it
`uv run --frozen pytest -q tests/test_checks_wired.py tests/test_checks.py`

## How to remove it
Delete `before_review.py`, `patch.py`, `patch_io.py` and `plan_warnings.py` under `kgme/checks/`, their calls in `kgme/review_run.py`, `kgme/commands/review.py` and `kgme/crew_io.py`, and `tests/test_checks_wired.py`.
