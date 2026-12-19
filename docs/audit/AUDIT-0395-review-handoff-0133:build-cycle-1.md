---
id: AUDIT-0395
type: report
status: final
handoff: HANDOFF-0133:build
author: codex
source: inferred
sources: ["HANDOFF-0133:build", "staged diff sha256 e3a4818e0478b12e009dbbd80886f3c7e45f88b5f24f4cd6a8eaf06e10565fbf"]
tier: 2
created: 2026-12-18T22:51:35-08:00
period: 2026-12-18
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0133:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `e3a4818e0478b12e009dbbd80886f3c7e45f88b5f24f4cd6a8eaf06e10565fbf`. Verdict **PASS**: blocking 0, transient 1, cosmetic 2, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | transient | docs/audit/2026-12-14-cap-counts-the-body.md:41 | The task's acceptance check is `make check`, red before and green after. The report says the builder could not run `make check` or ruff because the workspace allow list refuses them. The only evidence is the two per-file pytest runs (15 and 16 passed). I could not run it either, since the sandbox is read-only. | Let the review gate run `make check` and treat its result as acceptance item 1. If it is green, add the gate's line to the report. |
| F2 | advisory | kgme/status.py:125 | "A wait row cuts the reason, never the command" holds for a unit of up to 46 characters. The fixed text is 68 characters plus twice the unit, so `room` reaches 0 at 46. Beyond that the row exceeds `WAIT_CHARS` and `render` (status.py:205) cuts the command from the right again. Real units (`HANDOFF-NNNN:<task>`) fit unless a task name passes 33 characters. The report states this case at line 26. | If a task name can ever be that long, shorten the head instead of the tail when `room` is 0. Otherwise leave it and note the 46-character bound in `docs/DEBT.md`. |
| F3 | advisory | docs/audit/2026-12-14-cap-counts-the-body.md:22 | "Each file is committed on its own by pathspec" repeats AUDIT-0377 F4. A head with `caps.py` committed before `lint.py` imports `is_instant`, which does not exist yet. The reverse order leaves `caps.py` importing the removed `_is_instant`. The same applies to `vault.py` against `tests/test_caps.py` (`RENAME_SIMILARITY`). | Commit the seven files as one commit, or one per What item, so every head imports and passes. |
| F4 | advisory | kgme/vault.py:27, kgme/vault.py:122 | `-M90%` changes the date of any skill already in history that was renamed at 50 to 89% similarity. Such a skill now dates from the rename commit, and if it is over the cap and the rename is after `[caps] since`, its finding turns from advisory to blocking. I could not read the git log to check whether one exists. | Run `kgme lint --all` on the merged tree, which the gate's `make check` should cover. If a skill flips, trim it or record it in the report. |
| F5 | advisory | kgme/caps.py:87 | The body count applies to every capped kind, not only handoffs, as What item 1 words it. Text placed in frontmatter (a long `sources:` list, a multi-line YAML string) is now outside every cap. This is the handoff's own decision, scored 1.2. | None for this diff. If frontmatter grows, a weekly review could add a separate, generous frontmatter cap. |
| F6 | cosmetic | tests/test_status.py:380 | The handoff asks for "a 50-character reason", and the test's reason is 51 characters (it asserts `> WHY_CHARS`). This is the stronger case, since it also exercises the `WHY_CHARS` cut. The report's table still calls it "a 50-character reason". | Say "51-character" in the report row, or leave it. |
| F7 | cosmetic | docs/audit/2026-12-14-cap-counts-the-body.md:41 | "Each new test builds its own tree and `kgme.toml` in `tmp_path`" is not exact. The half-similar test builds a git tree in `tmp_path` with no `kgme.toml`, because it reads no settings. The handoff's requirement is still met. | Reword to "its own tree, and its settings where it reads any". |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | transient | docs/audit/2026-12-14-cap-counts-the-body.md:41 | The task's acceptance check is `make check`, red before and green after. The report says the builder could not run `make check` or ruff because the workspace allow list refuses them. The only evidence is the two per-file pytest runs (15 and 16 passed). I could not run it either, since the sandbox is read-only. | Let the review gate run `make check` and treat its result as acceptance item 1. If it is green, add the gate's line to the report. |
| F2 | advisory | kgme/status.py:125 | "A wait row cuts the reason, never the command" holds for a unit of up to 46 characters. The fixed text is 68 characters plus twice the unit, so `room` reaches 0 at 46. Beyond that the row exceeds `WAIT_CHARS` and `render` (status.py:205) cuts the command from the right again. Real units (`HANDOFF-NNNN:<task>`) fit unless a task name passes 33 characters. The report states this case at line 26. | If a task name can ever be that long, shorten the head instead of the tail when `room` is 0. Otherwise leave it and note the 46-character bound in `docs/DEBT.md`. |
| F3 | advisory | docs/audit/2026-12-14-cap-counts-the-body.md:22 | "Each file is committed on its own by pathspec" repeats AUDIT-0377 F4. A head with `caps.py` committed before `lint.py` imports `is_instant`, which does not exist yet. The reverse order leaves `caps.py` importing the removed `_is_instant`. The same applies to `vault.py` against `tests/test_caps.py` (`RENAME_SIMILARITY`). | Commit the seven files as one commit, or one per What item, so every head imports and passes. |
| F4 | advisory | kgme/vault.py:27, kgme/vault.py:122 | `-M90%` changes the date of any skill already in history that was renamed at 50 to 89% similarity. Such a skill now dates from the rename commit, and if it is over the cap and the rename is after `[caps] since`, its finding turns from advisory to blocking. I could not read the git log to check whether one exists. | Run `kgme lint --all` on the merged tree, which the gate's `make check` should cover. If a skill flips, trim it or record it in the report. |
| F5 | advisory | kgme/caps.py:87 | The body count applies to every capped kind, not only handoffs, as What item 1 words it. Text placed in frontmatter (a long `sources:` list, a multi-line YAML string) is now outside every cap. This is the handoff's own decision, scored 1.2. | None for this diff. If frontmatter grows, a weekly review could add a separate, generous frontmatter cap. |
| F6 | cosmetic | tests/test_status.py:380 | The handoff asks for "a 50-character reason", and the test's reason is 51 characters (it asserts `> WHY_CHARS`). This is the stronger case, since it also exercises the `WHY_CHARS` cut. The report's table still calls it "a 50-character reason". | Say "51-character" in the report row, or leave it. |
| F7 | cosmetic | docs/audit/2026-12-14-cap-counts-the-body.md:41 | "Each new test builds its own tree and `kgme.toml` in `tmp_path`" is not exact. The half-similar test builds a git tree in `tmp_path` with no `kgme.toml`, because it reads no settings. The handoff's requirement is still met. | Reword to "its own tree, and its settings where it reads any". |

## Verdict

PASS

## Notes

- **Reviewed:** sha256 prefix `e3a4818e0478b12e`, matching `logs/scratch/review-handoff-0133-build.sha`. Nothing was run. The report's red and green quotes are the builder's evidence, not mine.
- **Item 1 (cap counts the body):**
  - `counted_length` uses `split_frontmatter`, so the count starts after the closing `---` line. A file with no fence, or an unclosed one, counts whole.
  - The message reports the counted number.
  - The new test covers the body at the cap with the whole file over it (no finding), one character over (blocking, 4001), and no frontmatter (advisory, 4001).
  - The two close fields sit in the frontmatter, so a close no longer moves the count.
- **Item 2 (wait row):**
  - I checked the arithmetic by hand for `HANDOFF-0130:integration`. The head is 40 characters, the tail is 76, and the room is min(50, 44) = 44, so the row is exactly 160 and ends with the whole command.
  - The red quote matches the old code: 166 characters cut to 160 loses `<why>"` and the backtick.
  - `WORST_CHARS` and the 100-character-unit test still hold, because `render` still cuts at `WAIT_CHARS`.
  - A cut reason now ends in `…`, which the builder scored 0.1.
- **Item 3 (rename threshold):**
  - `RENAME_SIMILARITY = 90` is passed as `-M90%` in an argument list.
  - The test's first case shares 12 of 20 lines (about 60%), which the old default of 50% treats as a rename. That is the red.
  - The second case shares 19 of 20 lines (about 95%) and keeps the inherited date.
  - The 90% value is on the approval list at 0.6.
- **Item 4 (F6 and F8):**
  - No `_is_instant` or `say(` remains under `kgme/` or `tests/`. The only `say` left is an unrelated one in a test fixture.
  - `vault.py` imports `caps` at the top. `caps` imports `lint` and `frontmatter`, and `lint` imports `schema` and `frontmatter`, so I see no cycle.
- **ADR-015 and ADR-034:**
  - The diff adds no comment, docstring, TODO, `shell=True` or dependency.
  - `lint.py` is 299 lines, `vault.py` 256, `status.py` 209 and `caps.py` 127.
  - `write_stderr` and `read_skill_log` follow the effect names.
  - The missing module docstrings on `caps.py` and `status.py` are not a finding under ADR-034.
- **Outputs:** the diff touches exactly the eight named paths.
- **Left to the gate:** ruff formatting and line length. The longest new line I counted is `vault.py:122`, at about 96 characters.
