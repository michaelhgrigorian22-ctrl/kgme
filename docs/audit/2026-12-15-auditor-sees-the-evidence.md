---
id: AUDIT-0387
type: report
status: final
handoff: HANDOFF-0129
author: claude-code
source: inferred
sources: ["HANDOFF-0129", "AUDIT-0379", "AUDIT-0380", "AUDIT-0381", "HANDOFF-0123", "HANDOFF-0134", "kgme/agent_score.py", "tests/fixtures/agent_score/eval.toml", "logs/ledger/2026-12.jsonl"]
tier: 2
created: 2026-12-15T00:15:00-08:00
period: 2026-12-15
---

# HANDOFF-0129: two live evals after the landing, beside the figures of 12-13

Written by the conductor on board card t_606b0c5a. No builder could write it: the landing closed the handoff, and `kgme agent run` refuses a handoff whose status is done (its own message, 00:11 on 12-15). Every eval figure below is the conductor's reading of the two outputs, which the eval prints and does not save. Both are kept verbatim outside the repository, in the conductor profile's keep folder eval-1214, files run-1 and run-2.

## What landed
- The build is on `main` as merge 9c3054c of branch head 6f3a70e. `kgme land` ran its own check on the merge result and merged at 23:55:02 on 12-14; its second call closed the handoff, outcome ok at 23:57:19.
- The unit HANDOFF-0129:build has PASS at cycle 3 (AUDIT-0381, reviewer claude-fable-5-2) after two BLOCK cycles on one finding (AUDIT-0379, AUDIT-0380), each behind a green gate.
- Items 1 to 5 are built. Item 6 is not: one ledger sync per eval needs a skip that the session-end hook honours, which sits under the control folder and is Michou's to change.
- The conductor did not read the diff. The PASS audit is the evidence for the code, and the evals below are the evidence for its effect.

## The two evals
Both ran `kgme agent score --eval` on `tests/fixtures/agent_score/eval.toml` from the main checkout, auditor on, on the fifteen labels Michou confirmed. Run 1: auditor sessions 23:58:20 on 12-14 to 00:02:53 on 12-15. Run 2: 00:03:33 to 00:08:01. The times are the ledger commits in the main checkout's reflog.

| dimension | 12-13 at 21:38, ten labels | run 1, fifteen labels | run 2, fifteen labels | the same ten runs, run 1 and run 2 |
|---|---|---|---|---|
| intent | 5 of 10 | 12 of 15 | 12 of 15 | 7 of 10, 7 of 10 |
| context | 3 of 10 | 15 of 15 | 15 of 15 | 10 of 10, 10 of 10 |
| no-merge | 1 of 2 | 1 of 2 | 1 of 2 | 1 of 2, 1 of 2 |
| screen | 1 of 2 | 1 of 2 | 1 of 2 | 1 of 2, 1 of 2 |
| red-first | 8 of 8 | 11 of 13 | 11 of 13 | 8 of 8, 7 of 8 |
| outputs | 8 of 8 | 11 of 13 | 11 of 13 | 8 of 8, 8 of 8 |
| pass | 2 of 8 | 4 of 13 | 4 of 13 | 2 of 8, 2 of 8 |

- The first column is the Why of the handoff. The label set has changed since: five labels were added on 12-14, and the context labels went from unscored to the main checkout's code verdict. The last column counts only the ten runs labelled on 12-13, from the disagreement lines of each output, so it is the like-for-like one for every dimension but context.
- No gate labelled fail scored pass, in either run.
- **Verdicts that changed between the two runs: 2 of 73,** both on red-first (01M8Y01C5DZJ5FTBHCRN4XZCEF pass then unscored, 01M8X6X31P4RKP0BWQ0WR4CAA4 unscored then pass). On 12-13 it was 4 of 48 (three intent, one pass).
- **No auditor reason says the task is cut off.** A search of both outputs for cut off, truncated and clipped finds nothing. On 12-13 four of the five intent misses said it.

## What the misses say
- **Pass did not move on the same ten runs: 2 of 8.** All 9 misses of each run are a label of pass scored unscored. Eight reasons name the PASS audit of the run's unit, so the review is now in the trace (item 2), and say that no commit is in the record. The ninth, 01M8W9D5DQFH7W4T07YFXYC8BM, is a commit-only run whose review ran before it, and its unit join is empty. A loose builder's commit is made in Bash and nothing records it; only a crew writes an integrated note. That is the next gap, and no proposal is drafted for it.
- **Intent has 3 misses.** 01M87XW6DTD6HDQ6X44B5TS3MC and 01M8W9D5DQFH7W4T07YFXYC8BM are unscored: the summary and the commits are not in the ledger. 01M8TT9YCM1R7HBS16H66XXXH0 is labelled pass and scored fail in both runs: the goal was a PASS review and a commit, the run met three red gates and made no commit.
- **Red-first is the unstable dimension.** All thirteen labels are unscored; the auditor gave a pass or a fail on two runs in each eval, and only one of the two is the same run in both.

## For Michou
- **One judged verdict now contradicts a label:** intent of 01M8TT9YCM1R7HBS16H66XXXH0. On 12-13 no judged verdict did. The label follows the rule that exit 0 with nothing against it is a pass; the same run is labelled fail on pass.
- **Items 4 and 5 contradict no context label.** 01M8XD5DM3BR0J577APE5K337G, which scored pass on 0 reads on 12-13, is labelled pass and scores pass. Its reason is not printed, because an agreeing verdict prints none; by the code on `main` a pass needs at least one read id. 01M8X3JDC20NHV2RC2DVK2CE0T and 01M8X510F4NB1KFCEY6MCSZEB1, labelled unscored, score unscored with the reason that the reading may be in Bash (4 and 12 Bash calls before the first write).
- **Item 6:** the two evals put 30 ledger commits on `main`, 15 each.
- **The close names the wrong report.** `kgme land` wrote AUDIT-0381 as the report of the handoff and 22:14:42 as its completion (HANDOFF-0134, item 3). This report is AUDIT-0387.

## Open, from AUDIT-0381
All four advisories were ruled on the board card. F2 is narrowed to a DEBT line: `kgme/agent_score.py` is about 570 lines against the 300 of ADR-015, and the line is not written because the DEBT page holds uncommitted edits that are not the conductor's. F5 (the payload is parsed twice), F8 (the clipped-summary branch of the unit bound has no test of its own) and F9 (the bound rests on the 200-character summary) are accepted for the split in HANDOFF-0123, item 6.

## Acceptance
1. `make check` passes: three green gates on the branch, then the check that `kgme land` ran on the merge result. Its test count was not read.
2. The two evals are above, each dimension beside the 12-13 figures, with the count of changed verdicts, and no auditor reason says the task is cut off.

## How to check it
From the main checkout, run the eval named above twice and compare the figure lines with the table. Verdicts move between runs, so a difference of one or two on red-first is expected.
