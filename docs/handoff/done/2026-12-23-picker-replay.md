---
id: HANDOFF-0142
type: handoff
created: 2026-12-23T01:01:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-23T02:03:45-08:00
report: docs/audit/2026-12-23-picker-replay.md
depends_on: []
---

# Proposal 0142: replay past prompts through a cheap model, before any picker is built (tests ADR-038)

Stands alone and changes nothing live. It shares the CLI module with 0107 and 0108, so it is built after they land.

## Why
- **Nobody has measured what a cheap model gets right on Michou's prompts.**
- **The data is thin.** Counted 2026-12-23 in the two Hermes databases: 957 user turns, most answered with tools. Distinct prompts answered in text alone: about 97 from KGME, School and the thesis, and 107 more from the home folder.
- So this can measure the pass rate and test the grader. It cannot prove the 95% over 200 of ADR-038 §5.

## What
1. **`kgme picker replay --db <path> --cwd <folder> --limit <n>`,** `--db` and `--cwd` repeatable. It opens each database read-only and takes user turns answered without a tool call, once per distinct text, with the conversation before them cut to a fixed size. A folder not named is never read. `--dry-run` prints counts and calls no model.
2. **Two calls per prompt,** both `claude -p` with no tools, one turn, in an empty folder: the cheap model answers, the grader returns pass or fail with one line of reason. The grader never sees the recorded reply. Neither call may load the home instruction files; the builder finds the flag in the command's help (not verified).
3. **Rows go to the scratch folder,** untracked. The ledger gets counts and model ids, never prompt text. A rerun skips finished rows.
4. **`kgme picker label`** shows Michou 30 answers without the grade and records his pass or fail.
5. **`kgme picker fit`** trains a regularised logistic regression in plain Python on hashed words, lengths and turn position, leaving one session out at a time. It prints the pass rate with its interval, agreement with his labels, and the share of prompts sent cheap at 95% passing.

## Reading the result
- Grader and Michou agree on fewer than 26 of 30: fix the grading prompt and rerun before reading anything else.
- Cheap model passes 95% or more: use it for all text turns, no classifier.
- Under 20%: stop.
- Between: a live picker is proposed if the classifier can send at least 20% of prompts cheap at 95% passing. Otherwise he chooses between collecting more and stopping.

## Tests, red first
- A fixture database: a tool turn, a duplicate and an unnamed folder are all left out.
- The database is unchanged after a run.
- A stubbed model: two calls per prompt, none on a rerun, none on a dry run.
- No prompt text in any ledger event.
- `fit` separates a separable fixture and reports no gain on random labels.

## Outputs
- `kgme/picker.py`, `kgme/picker_io.py`, `kgme/cli.py`
- `tests/test_picker.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The conductor's dry run on the real databases prints counts by folder.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Home-folder chats are read too, on the Claude plan (recommended: left out, as they may hold Tier 1 figures) | 4 | 0.4 | 1.6 | yes; Michou: include them for now (note 01MAH2Z2WED3G2NC44HFJCZVVV) |
| Haiku is the cheap model, already on the Claude plan | 3 | 0.3 | 0.9 | no, listed |
| No embedding model yet: it is an install | 3 | 0.3 | 0.9 | no, listed |

## Needs from Michou
His go, and 30 labels after the replay. Answered 2026-12-23: the home-folder chats are in.
