---
id: AUDIT-0504
type: report
status: final
handoff: HANDOFF-0177:disagree
author: codex
source: inferred
sources: ["HANDOFF-0177:disagree", "staged diff sha256 d19712d058755dbb013a4f42f539f19c1499e83022b770a726ee0165f272224c"]
tier: 2
created: 2026-12-30T20:48:20-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0177:disagree, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `d19712d058755dbb013a4f42f539f19c1499e83022b770a726ee0165f272224c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F4 | advisory | kgme/loop.py:276 | A `--second` PASS given in a later loop run reads "ended" when it reuses the pair's gate. `commands/review.py:181` writes no new gate note in that case, so `close_status` sees no green gate in `after` and never reaches `pass_hold`. The rule predates this diff, and the handoff's test (the `--second` in the same run) passes by reading. | For the weekly review: let a PASS whose intent names a gate found in `before` count that gate as green, or record the limit in `docs/DEBT.md`. |
| F5 | advisory | kgme/loop.py:219 | `pair_gap` counts any PASS on record for the diff as one of the two, including a PASS that `land.passes` would refuse (the reviewer is the builder, or no green gate came before it). Such a run reads "ready" and `kgme land` still refuses it. That is outside items 1 and 2, which name `standing_blocks` and `pair_of` only. | For the weekly review: decide whether "ready" should also ask `land.pass_reason`. No change in this task. |
| F6 | advisory | kgme/loop.py:210 | `kgme/loop.py` and `kgme/review_run.py` were already far over ADR-015's 300 lines, and the diff adds about 50 lines of pure logic to the first. The handoff's Outputs name these files, so the placement is correct here. | For the weekly review: move the five pure close functions (`diff_of`, `last_pass`, `pair_gap`, `pass_hold`, `ended_reason`) and `close_status` to a module of their own in a later handoff. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/loop.py:276 | A `--second` PASS given in a later loop run reads "ended" when it reuses the pair's gate. `commands/review.py:181` writes no new gate note in that case, so `close_status` sees no green gate in `after` and never reaches `pass_hold`. The rule predates this diff, and the handoff's test (the `--second` in the same run) passes by reading. | For the weekly review: let a PASS whose intent names a gate found in `before` count that gate as green, or record the limit in `docs/DEBT.md`. |
| F2 | advisory | kgme/loop.py:219 | `pair_gap` counts any PASS on record for the diff as one of the two, including a PASS that `land.passes` would refuse (the reviewer is the builder, or no green gate came before it). Such a run reads "ready" and `kgme land` still refuses it. That is outside items 1 and 2, which name `standing_blocks` and `pair_of` only. | For the weekly review: decide whether "ready" should also ask `land.pass_reason`. No change in this task. |
| F3 | advisory | kgme/loop.py:210 | `kgme/loop.py` and `kgme/review_run.py` were already far over ADR-015's 300 lines, and the diff adds about 50 lines of pure logic to the first. The handoff's Outputs name these files, so the placement is correct here. | For the weekly review: move the five pure close functions (`diff_of`, `last_pass`, `pair_gap`, `pass_hold`, `ended_reason`) and `close_status` to a module of their own in a later handoff. |

## Verdict

PASS

## Notes

I reviewed sha256 prefix d19712d058755dbb, which matches the `.sha` file. Nothing was run; every conclusion below comes from reading the patch against `kgme/land.py`, `kgme/review.py`, `kgme/review_pair.py`, `kgme/review_run.py` and `kgme/commands/review.py`.

- **Item 1 (landing's rule):** `pass_hold` calls `land.standing_blocks` and `land.block_on` unchanged on the diff of the last PASS, over the events before and during the run. No second rule is written. Passing `history` as `before` at both call sites is what makes a BLOCK from an earlier run count, as it does for `kgme land`.
- **Item 2 (a pair needs both):** I traced all four orders:
  - (dead, PASS) was the live bug and now ends through `pair_gap`.
  - (PASS, dead) ended before and now names the lost reviewer.
  - A `--second` PASS by the lost model completes the pair.
  - A repeat PASS by the kept model does not, because `same_model` treats it as one reviewer.
  - A pair announced on an old diff does not hold a PASS on a new one.
- **Item 3 (the reason):** `ended_reason` names the blocker or the missing reviewer. It keeps the general sentence when a red gate or another diff came after the last PASS, or when there is no PASS.
- **Item 4 (`recorded_whole`):** the check now runs on every route, before the first write, and on the head with its gate and pair tokens. That is stricter than the Nous-only check it replaces, so removing that one loses nothing. A name with a space fails because `REVIEWER_TOKEN` stops at the first whitespace.
- **Item 5 (`--second` ids):** `read_kept_rows` keeps an id only if the unit never used it, or the last audit has it at the same `file:line`. A reused id therefore moves to the next free number before `apply_rulings`, which closes the case where an old ruling covered a new finding. The report discloses the residual (same id and same `file:line` for a different finding); I agree it is advisory.
- **Deviation from "like a pair":** an unused id stays as written, where a pair would renumber it. The report gives the reason (a test outside Outputs expects it), and it does not weaken the handoff's aim.
- **Tests:** each of the eight lines in the handoff's test list has a test in `tests/test_loop_pair.py` (277 lines). The `tests/test_loop.py` change is the helper only, with no assertion touched.
- **Acceptance:** item 1 (`make check`) rests on the review gate; the report says the builder's sandbox could not run ruff, and 28 tests fail there before and after for permission reasons. Item 2 is the conductor's, after landing.
- **ADR-015:** the new code has no `shell=True`, no TODO, no new dependency, no comment or docstring. The one subprocess in the tests takes an argument list with a timeout. The one new effect is named `read_kept_rows`; the new functions in `loop.py` are pure.


## Ids given by code

F1 is F4
F2 is F5
F3 is F6
