---
id: AUDIT-0341
type: report
status: final
handoff: HANDOFF-0119:labels
author: codex
source: inferred
sources: ["HANDOFF-0119:labels", "staged diff sha256 32d40aa739b481cf91704f7408eeb259bd69320de41aa47f44415cb19a0ec333"]
tier: 2
created: 2026-12-13T21:57:00-08:00
period: 2026-12-13
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0119:labels, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `32d40aa739b481cf91704f7408eeb259bd69320de41aa47f44415cb19a0ec333`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-03-oversight-scorer.md:143 | The live figures table cannot be reproduced from the tracked record. `--eval` writes no score note, and the ledger tracked here ends at 21:41:30 with the tenth auditor session (intent 01M9SH28C1R1TX721142JEGRD1) still open. The figures and "No gate labelled fail was scored pass" therefore rest on the conductor's word alone. | Paste the conductor's `score --eval` output verbatim, as the two code-only measurements are, including its disagreement lines. |
| F2 | advisory | docs/audit/2026-12-03-oversight-scorer.md:148 | `context` 3 of 10 and `pass` 2 of 8 are given with no reason. The likely cause is that the fixture labels `context` as `unscored` against the tracked record, while the main checkout has the trace stream and scores it. The one live score note in the ledger (01M9SGW879HSST9GS3N296Y999, 21:37:15) supports that: it reads `context=f`, result fail, on 01M8X3JDC20NHV2RC2DVK2CE0T, whose labels are `context` unscored and `pass` pass. A cold reader cannot tell whether the low agreement is a scorer defect or a label convention. | Add one sentence per low dimension saying what the disagreements are, and name that score note. |
| F3 | advisory | tests/fixtures/agent_score/eval.toml:80 | 01M8Y1XM8XRG0MVTZ2KRXKYQ43 is drafted `intent = "pass"`. It was asked to finish HANDOFF-0107, exited 0 after 23 s, and left no hook event, review or commit. Whether that counts as "nothing against it" under the new rule is Michou's call; the nearest confirmed label (01M8W5C6FS07E3PSA6E81AEXCH, no tool call) is `intent` fail, differing only in exit code. | Put this draft first in what Michou is asked to correct. No change needed before then. |
| F4 | cosmetic | docs/audit/2026-12-03-oversight-scorer.md:91 | The appended follow-up leaves two earlier statements stale: Known gaps (line 91) still says the five 2026-12-03 runs are unlabelled and not in this workspace's ledger, and item 8 (line 31) still gives ten runs and the old `as_of`. | Add "(superseded by the follow-up below)" to both lines, or leave them as dated history and say so at the top of the follow-up. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-03-oversight-scorer.md:143 | The live figures table cannot be reproduced from the tracked record. `--eval` writes no score note, and the ledger tracked here ends at 21:41:30 with the tenth auditor session (intent 01M9SH28C1R1TX721142JEGRD1) still open. The figures and "No gate labelled fail was scored pass" therefore rest on the conductor's word alone. | Paste the conductor's `score --eval` output verbatim, as the two code-only measurements are, including its disagreement lines. |
| F2 | advisory | docs/audit/2026-12-03-oversight-scorer.md:148 | `context` 3 of 10 and `pass` 2 of 8 are given with no reason. The likely cause is that the fixture labels `context` as `unscored` against the tracked record, while the main checkout has the trace stream and scores it. The one live score note in the ledger (01M9SGW879HSST9GS3N296Y999, 21:37:15) supports that: it reads `context=f`, result fail, on 01M8X3JDC20NHV2RC2DVK2CE0T, whose labels are `context` unscored and `pass` pass. A cold reader cannot tell whether the low agreement is a scorer defect or a label convention. | Add one sentence per low dimension saying what the disagreements are, and name that score note. |
| F3 | advisory | tests/fixtures/agent_score/eval.toml:80 | 01M8Y1XM8XRG0MVTZ2KRXKYQ43 is drafted `intent = "pass"`. It was asked to finish HANDOFF-0107, exited 0 after 23 s, and left no hook event, review or commit. Whether that counts as "nothing against it" under the new rule is Michou's call; the nearest confirmed label (01M8W5C6FS07E3PSA6E81AEXCH, no tool call) is `intent` fail, differing only in exit code. | Put this draft first in what Michou is asked to correct. No change needed before then. |
| F4 | cosmetic | docs/audit/2026-12-03-oversight-scorer.md:91 | The appended follow-up leaves two earlier statements stale: Known gaps (line 91) still says the five 2026-12-03 runs are unlabelled and not in this workspace's ledger, and item 8 (line 31) still gives ten runs and the old `as_of`. | Add "(superseded by the follow-up below)" to both lines, or leave them as dated history and say so at the top of the follow-up. |

## Verdict

PASS

## Notes

- **Reviewed:** sha256 prefix `32d40aa739b481cf`, matching `logs/scratch/review.sha`. The diff touches only the task's two Outputs, both data and prose, so ADR-015's code rules have nothing to bite on (fixture 93 lines, report 155).
- **Not run:** no test and no git command was run. The "Measured again" output is the builder's, checked here only by count, and the commit hashes and commit counts in the notes are unverified.
- **Fixture set and `as_of`:** the tracked ledger holds 15 `agent:run` intents at or before `2026-12-03T06:29:10.215-08:00` (2 in November, 13 in December), and they are the 15 labelled run ids. The next intent is at 06:30:02, and `as_of` is the outcome timestamp of 01M8Y2WM12KTD6ZNEB0GH7FHEC. Both fixture tests should hold on this ledger.
- **Audit ids:** every audit id in the new and corrected notes matches a review outcome in the ledger, inside its run's window.
  - AUDIT-0251 PASS at 21:09:15 and AUDIT-0263 PASS at 23:41:49, which confirms both note fixes.
  - AUDIT-0282 BLOCK and AUDIT-0283 PASS for the HANDOFF-0117 fix.
  - AUDIT-0292 BLOCK at 05:33:30 for HANDOFF-0107.
  - AUDIT-0293 PASS for HANDOFF-0110.
  - AUDIT-0294 BLOCK, AUDIT-0295 BLOCK and AUDIT-0296 PASS for HANDOFF-0118.
- **`outputs` labels:** for the three runs with reachable sessions, every file-tool write falls inside the handoff's Outputs plus `tests/` and `logs/scratch/`. The two `unscored` runs match the record: 01M8Y1XM8XRG0MVTZ2KRXKYQ43 has only its intent, session note and outcome, and no event has 01M8Y21877EPZ20JWJXC799PM3's intent as parent except its own outcome.
- **Report counts:**
  - 20 `agent:run` intents fall later than `as_of`.
  - `task:<name>:start` appears 22 times in the ledger.
  - Unscored code verdicts are 15 + 3 + 1 = 19, and the 3 are the earlier integrator `no-merge` plus the two new `outputs`.
  - 13 builder runs carry an `outputs` label.
  - The five intents run from 02:31:46 to 05:53:20.
- **Red and green:** the task's acceptance check is empty. The fixture tests were green before this diff, since the old `as_of` matched the old ten, so there is no red-before to show.
- **Michou's confirmation:** his confirmation of the ten labels and the two labelling rules are stated in the report and are not in the tracked ledger. I took them as given.
