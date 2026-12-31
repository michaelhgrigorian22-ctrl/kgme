---
id: AUDIT-0507
type: report
status: final
handoff: HANDOFF-0178:folders
author: codex
source: inferred
sources: ["HANDOFF-0178:folders", "staged diff sha256 205df05347c11665cde3a3bf51f50b0bcad1cb84f36dd48c403194b0e97b1c9e"]
tier: 2
created: 2026-12-30T21:38:14-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0178:folders, cycle 1

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `205df05347c11665cde3a3bf51f50b0bcad1cb84f36dd48c403194b0e97b1c9e`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/layout_read.py:44 | A main checkout whose own name is not in `home` reads nothing beside it. This narrows the handoff's "only when the checkout is the main one". The reason is sound, since a `trial` clone would otherwise block every landing on its own name, and the report states both the decision and the limit. The cost is that renaming `brain/` turns the sibling check off without any message. | Keep it as is. For the weekly review: a narrower exemption would skip only when no sibling is named in `home`, or only for clones under the temporary folder. |
| F2 | advisory | kgme/layout_read.py:196 | A `[layout]` with only one of `home` or `brain` raises `KeyError`. The handler at `kgme/commands/lint.py:91` does not catch it, so `kgme lint` ends in a traceback. It still fails closed. | Catch `KeyError` there and exit 2 with the message. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/layout_read.py:44 | A main checkout whose own name is not in `home` reads nothing beside it. This narrows the handoff's "only when the checkout is the main one". The reason is sound, since a `trial` clone would otherwise block every landing on its own name, and the report states both the decision and the limit. The cost is that renaming `brain/` turns the sibling check off without any message. | Keep it as is. For the weekly review: a narrower exemption would skip only when no sibling is named in `home`, or only for clones under the temporary folder. |
| F2 | advisory | kgme/layout_read.py:196 | A `[layout]` with only one of `home` or `brain` raises `KeyError`. The handler at `kgme/commands/lint.py:91` does not catch it, so `kgme lint` ends in a traceback. It still fails closed. | Catch `KeyError` there and exit 2 with the message. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `205df05347c11665`, taken from the `.sha` file beside the patch. I did not recompute it.
- **Tests:** I ran no tests, `ruff` or `kgme lint`, because the sandbox is read-only. The report's "140 pass" and "seen red first" claims are unverified here. The report also says `ruff` and `kgme lint` were refused in the builder's sandbox, so the gate has to run both.
- **Coverage:** each line of the handoff's test list has a test in `tests/test_layout.py`. Acceptance item 1 (`make check`) is left to the gate. Acceptance item 2 is the conductor's after landing, as the disposition says, and the report marks it pending.
- **Landing order:** `design/` and `kgme/` must be removed from beside `brain/` before this lands. Otherwise `kgme lint` blocks on the main checkout, including the live-tree lint test there.
- **Clones and worktrees:** the merge and crew trial clones are named `trial`, so their siblings are not judged. The integration `candidate` is a worktree, so it is not treated as a main checkout. Folders inside each are still checked.
- **ADR-015:** the new files are well under 300 lines and add no dependency, comment, docstring or `TODO`. The subprocess call takes an argument list and has a timeout, and the effects are in `run_*` and `read_*` functions apart from the pure `layout.py`.
