---
id: AUDIT-0383
type: report
status: final
handoff: HANDOFF-0133
author: claude-code
source: inferred
sources: ["HANDOFF-0133", "AUDIT-0377", "ADR-016", "ADR-023", "ADR-034", "ADR-035", "kgme/caps.py", "kgme/lint.py", "kgme/vault.py", "kgme/status.py", "kgme/status_io.py", "tests/test_caps.py", "tests/test_status.py"]
tier: 2
created: 2026-12-14T22:32:11-08:00
period: 2026-12-14
---

# HANDOFF-0133: a close cannot push a handoff over its cap, and the status rows AUDIT-0377 left open

Built on `crew/HANDOFF-0133/build`, cut from `main` at `71f5f7c`. Seven files changed, plus this report. After the review, each file is committed on its own by pathspec.

## What changed
1. **The cap counts the body.** `caps.counted_length(text)` is the length of the text after the closing frontmatter line, using `frontmatter.split_frontmatter`. A file without frontmatter is counted whole. `check_caps` compares that number with the cap, and its message gives that number (`4001 characters, over the handoff cap of 4000`). The two close fields that land writes are in the frontmatter, so a close can no longer push a handoff over its cap. Tests: the helper `adr(created, length)` in `tests/test_caps.py` now sizes the body, not the whole file, and the two assertions that measured the whole file now use `counted_length`. Every other existing cap case is unchanged and still passes.
2. **A wait row cuts the reason, never the command.** `halt_lines` builds the fixed head (`- <unit> halted after `) and the tail (`: \`<command>\``) first. The reason gets what is left of `WAIT_CHARS`, never more than `WHY_CHARS`, and is cut with `…` when it is too long. `HANDOFF-0130:integration` with a 50-character reason now gives a 160-character row that ends with the whole command. When a unit is so long that nothing is left, the reason is empty and `render` still cuts the row to `WAIT_CHARS`, so `WORST_CHARS` and the 100-long-unit test still hold.
3. **The rename threshold is named.** `vault.RENAME_SIMILARITY = 90`, and `read_skill_log` passes `-M90%`. A skill that is 60% similar to another one deleted in the same commit keeps its own date. A move that changes one line of twenty (about 95% similar) still inherits the old date.
4. **F6.** `lint._is_instant` is now the public `lint.is_instant`. Its only callers were `lint.py` itself and `caps.py`, and both were switched before the old name was removed. `vault.read_skill_created` now uses a top-level `from kgme import caps`. **No cycle:** caps imports only lint and frontmatter, and neither of those imports vault. The import graph is unchanged, and `tests/test_caps.py` imports vault, caps and cli together. **F8.** In `status_io`, `say` is now `write_stderr`. It had three callers, all in that module, and nothing outside it used the name.

ADR-034: none of the code written here has a comment or a docstring, and the existing docstrings in `lint.py` and `vault.py` are unchanged. `lint.py` stays at 299 lines.

## Red first, then green
Each case was run with `uv run --frozen pytest -q FILE`, first before the code changed and then after.

| case | red | green |
|---|---|---|
| a handoff whose body is at the cap and whose whole file is over it; the same body one character over; the same length with no frontmatter (`test_a_handoff_cap_counts_the_body_and_a_file_without_frontmatter_counts_whole`) | `AssertionError: assert not ['docs/handoff/2026-12-11-x.md: cap [blocking] 4211 characters, over the handoff cap of 4000']` | no finding at the cap; `cap [blocking] 4001 characters, over the handoff cap of 4000` one over; `cap [advisory] 4001 …` for the file without frontmatter |
| a half-similar skill added in the commit that deletes another; then a near-pure move (`test_a_half_similar_skill_added_as_another_is_deleted_keeps_its_own_date`) | `AssertionError: assert datetime.datetime(2026, 11, 21, 9, 0, …) == datetime.datetime(2026, 12, 11, 9, 0, …)`: the new file inherited the deleted file's date | the new file is dated by its own commit, 2026-12-11; the near-pure move keeps 2026-12-11; `RENAME_SIMILARITY == 90` |
| a halt row for `HANDOFF-0130:integration` with a 50-character reason (`test_a_halt_row_for_an_integration_unit_keeps_its_whole_command`) | `assert (1 == 1 and False)`, row `- HANDOFF-0130:integration halted after cycle 3: F1 has stood blocking for three cycles no: \`kgme review override --handoff HANDOFF-0130:integration --reason "…` | the row ends with `` `kgme review override --handoff HANDOFF-0130:integration --reason "<why>"` ``, and its length is at most 160 |

Final runs: `tests/test_caps.py` 15 passed, `tests/test_status.py` 16 passed. Each new test builds its own tree and `kgme.toml` in `tmp_path` and carries `@pytest.mark.blocking`, like the tests around it. I could not run `make check` and ruff in this workspace because the allow list refuses them. The review gate runs both.

## Guard rule
Two edits put an import and its first use one edit apart. In `caps.py`, `split_frontmatter` was imported one edit before `counted_length` used it. In `vault.py`, `caps.skill_dates` was used one edit before the import that provides `caps` was added. In both cases the module could still be imported between the edits, because the name is only looked up when the function is called. Both renames kept the old and new names side by side (an alias line) until every caller had switched.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Rename threshold 90%: a move with small edits keeps its date, a half-similar replacement does not (`-M100%` would date even a one-line edit during a move as new, and blocking) | 2 | 0.3 | 0.6 | no, listed |
| A reason that is cut ends in `…` (it used to be cut without a mark) | 1 | 0.1 | 0.1 | no |
| `counted_length` is public in `caps.py`, so the tests measure what the check measures | 1 | 0.05 | 0.05 | no |

Listed for the approval screen (score 0.5 or more): the 90% threshold.
