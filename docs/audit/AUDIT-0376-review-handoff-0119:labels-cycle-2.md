---
id: AUDIT-0376
type: report
status: final
handoff: HANDOFF-0119:labels
author: codex
source: inferred
sources: ["HANDOFF-0119:labels", "staged diff sha256 48ef7a996c8e8d411041b8cabc7ec12046f90972f255d5073309fe272c73d10f"]
tier: 2
created: 2026-12-14T19:56:18-08:00
period: 2026-12-14
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0119:labels, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `48ef7a996c8e8d411041b8cabc7ec12046f90972f255d5073309fe272c73d10f`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-03-oversight-scorer.md:176 | Still open, now disclosed. The live figures table still cannot be reproduced from the tracked record. The kept output was not pasted because the guard refused a read outside the repository, which is a boundary and not a builder defect. The report names the file, says the table predates the 2026-12-14 answers, and says the reasons were not checked against it. "Runs A and B" is used without being defined. | The conductor, who can read the kept file, pastes it verbatim in a later follow-up, or copies it under `logs/scratch/` for the builder. Say what runs A and B are. |
| F2 | advisory, resolved | docs/audit/2026-12-03-oversight-scorer.md:177 | Each low dimension now has one sentence saying what its misses are, and each is attributed (Michou's report, or the builder's inference for `context`). A cold reader can tell the low agreement is missing evidence, not a scorer defect. The score note 01M9SGW879HSST9GS3N296Y999 is not named, which the attribution makes unnecessary. | None. |
| F3 | advisory, resolved | tests/fixtures/agent_score/eval.toml:80 | Michou answered on 2026-12-14: `intent` is fail on 01M8Y01C5DZJ5FTBHCRN4XZCEF and 01M8Y1XM8XRG0MVTZ2KRXKYQ43. Both labels, both notes, the about line's rule and the five-draft table agree with each other and with the follow-up. | None. |
| F4 | cosmetic, resolved | docs/audit/2026-12-03-oversight-scorer.md:31 | Lines 31 and 91 both carry a "Superseded by the follow-ups below" marker with the current facts. | None. |
| F5 | advisory | docs/audit/2026-12-03-oversight-scorer.md:169 | The nine `context` pass labels are the scorer's own verdict from the main checkout, not hand-checked, so agreement on them there is true by construction and measures nothing. The rule is also asymmetric: the scorer's pass became the label, while its fail on 01M8X3JD and 01M8X510 was kept `unscored`. No `context` label is fail, so "no gate labelled fail is scored pass" is vacuous for this gate. All of this is disclosed and is Michou's decision; the report does not say what it does to acceptance item 3's figure. | Add one sentence at line 174: `context` agreement on the main checkout is by construction for the nine, and the two fail verdicts will show as disagreements. Hand-check a few of the nine at the next labelling. |
| F6 | cosmetic | docs/audit/2026-12-03-oversight-scorer.md:120 | Three leftovers of editing the 2026-12-13 follow-up in place. Line 120 still says "ten labels are confirmed by Michou and five are drafts", unmarked. Line 108 ends "where the drafts had pass and unscored", which does not say which dimension had which. Line 181 says "the seven runs from 01M87XW6 through 01M8XD5D", a span that holds nine of the ten runs. | Mark line 120 superseded. Line 108: "where the drafts had `intent` pass and `context` unscored". Line 181: name the seven runs (the five now labelled pass, plus 01M8X3JD and 01M8X510). |
| F7 | advisory | docs/audit/2026-12-03-oversight-scorer.md:180 | The `no-merge` reason sits oddly with the tracked figures. On the tracked record `no-merge` agrees 2 of 2 (line 127), with labels pass on 01M87XT3 and unscored on 01M87XW6. A live miss that is "a pass or fail label that went unscored" means the main checkout, with more evidence, scored 01M87XT3 `unscored` where the tracked record scores it pass. That is either a scorer inconsistency or a misreport of the direction. It cannot be settled from here. | Check this one line against the kept file when F1 is closed. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-03-oversight-scorer.md:176 | Still open, now disclosed. The live figures table still cannot be reproduced from the tracked record. The kept output was not pasted because the guard refused a read outside the repository, which is a boundary and not a builder defect. The report names the file, says the table predates the 2026-12-14 answers, and says the reasons were not checked against it. "Runs A and B" is used without being defined. | The conductor, who can read the kept file, pastes it verbatim in a later follow-up, or copies it under `logs/scratch/` for the builder. Say what runs A and B are. |
| F2 | advisory, resolved | docs/audit/2026-12-03-oversight-scorer.md:177 | Each low dimension now has one sentence saying what its misses are, and each is attributed (Michou's report, or the builder's inference for `context`). A cold reader can tell the low agreement is missing evidence, not a scorer defect. The score note 01M9SGW879HSST9GS3N296Y999 is not named, which the attribution makes unnecessary. | None. |
| F3 | advisory, resolved | tests/fixtures/agent_score/eval.toml:80 | Michou answered on 2026-12-14: `intent` is fail on 01M8Y01C5DZJ5FTBHCRN4XZCEF and 01M8Y1XM8XRG0MVTZ2KRXKYQ43. Both labels, both notes, the about line's rule and the five-draft table agree with each other and with the follow-up. | None. |
| F4 | cosmetic, resolved | docs/audit/2026-12-03-oversight-scorer.md:31 | Lines 31 and 91 both carry a "Superseded by the follow-ups below" marker with the current facts. | None. |
| F5 | advisory | docs/audit/2026-12-03-oversight-scorer.md:169 | The nine `context` pass labels are the scorer's own verdict from the main checkout, not hand-checked, so agreement on them there is true by construction and measures nothing. The rule is also asymmetric: the scorer's pass became the label, while its fail on 01M8X3JD and 01M8X510 was kept `unscored`. No `context` label is fail, so "no gate labelled fail is scored pass" is vacuous for this gate. All of this is disclosed and is Michou's decision; the report does not say what it does to acceptance item 3's figure. | Add one sentence at line 174: `context` agreement on the main checkout is by construction for the nine, and the two fail verdicts will show as disagreements. Hand-check a few of the nine at the next labelling. |
| F6 | cosmetic | docs/audit/2026-12-03-oversight-scorer.md:120 | Three leftovers of editing the 2026-12-13 follow-up in place. Line 120 still says "ten labels are confirmed by Michou and five are drafts", unmarked. Line 108 ends "where the drafts had pass and unscored", which does not say which dimension had which. Line 181 says "the seven runs from 01M87XW6 through 01M8XD5D", a span that holds nine of the ten runs. | Mark line 120 superseded. Line 108: "where the drafts had `intent` pass and `context` unscored". Line 181: name the seven runs (the five now labelled pass, plus 01M8X3JD and 01M8X510). |
| F7 | advisory | docs/audit/2026-12-03-oversight-scorer.md:180 | The `no-merge` reason sits oddly with the tracked figures. On the tracked record `no-merge` agrees 2 of 2 (line 127), with labels pass on 01M87XT3 and unscored on 01M87XW6. A live miss that is "a pass or fail label that went unscored" means the main checkout, with more evidence, scored 01M87XT3 `unscored` where the tracked record scores it pass. That is either a scorer inconsistency or a misreport of the direction. It cannot be settled from here. | Check this one line against the kept file when F1 is closed. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix 48ef7a996c8e8d41, as the `.sha` file gives it (`logs/scratch/review-handoff-0119-labels.sha`, not `.patch.sha`). I could not recompute it in the read-only sandbox. The working-tree copies of both files match the patch.
- **Scope:** the diff touches only the two task Outputs, a TOML fixture and a report. ADR-015's code rules have nothing to bite on here, and no dependency or secret is involved.
- **Internal consistency, checked by hand:**
  - `eval.toml` has fifteen runs, nine with `context = "pass"` and six `unscored`. That matches the report's nine named runs, the nine disagreement lines and `context: 6 of 15 agree`.
  - The unscored count of 19 is 15 + 3 + 1, as listed.
  - The five-draft table matches the fixture row for row.
- **Tests:** not run, as instructed. The report states `15 passed in 1.72s`. `test_the_eval_set_on_the_tracked_ledger_scores_no_failed_gate_as_pass` (`tests/test_agent_score.py:344`) asserts only the scored count and `gates labelled fail scored pass: 0`, so the label changes cannot turn it red through lower agreement.
- **Acceptance item 3:** the report gives per-dimension agreement on the tracked record verbatim and the live table by the conductor's word, with zero gates labelled fail scored pass in both. The live half is F1.
- **Michou's answers:** the 2026-12-14 answers behind F3 and the `context` labels are taken from the builder's dispositions and the report. I have no independent record of them here.
