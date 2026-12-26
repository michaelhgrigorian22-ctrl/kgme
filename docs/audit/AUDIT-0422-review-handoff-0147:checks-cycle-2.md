---
id: AUDIT-0422
type: report
status: final
handoff: HANDOFF-0147:checks
author: codex
source: inferred
sources: ["HANDOFF-0147:checks", "staged diff sha256 da248be71115455a59529ece5be9b6ac5dd6e360c0629cf97bb90d2878a26ecd"]
tier: 2
created: 2026-12-25T15:42:13-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0147:checks, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `da248be71115455a59529ece5be9b6ac5dd6e360c0629cf97bb90d2878a26ecd`. Verdict **PASS**: blocking 0, transient 1, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | tests/test_checks.py:136 | The 24 item 1 cases now sit in `tests/test_checks.py` (lines 136 to 249), which the task's acceptance command runs. `tests/test_accept.py` is not in the reviewed patch, whose 16 paths all fall inside the task's Outputs. | None for this patch; see F13 for the file still in the index. |
| F2 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:137 | The report now states the choice: a judged line closes with no verdict on record, and part two decides whether a missing verdict stops the close. | None. |
| F3 | advisory | tests/test_checks.py:1 | The file is now 551 lines against ADR-015's roughly 300, up from 412 because closing F1 moved 114 lines in. Every module under `kgme/checks/` is within the limit (largest 188, `situations.py`). The report says so at line 150. | Split along the check seams in part two, once Outputs allow more than one test file. |
| F4 | advisory, resolved | tests/test_checks.py:112 | Three bad-input tests carry `@pytest.mark.situation("malformed-input")` (lines 112, 200, 218), so item 8 passes on the diff's own parsers. `pyproject.toml:35-41` does not register the marker and sets no `--strict-markers` or `filterwarnings`, so the result is three warnings, as the report says at line 136. | Register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:148 | Unchanged and stated: red-first held for items 4, 5 and 8 only, and items 2, 3, 6 and 7 rest on their planted cases. | None possible; the integration review weighs those four. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:152 | `make check` is still not shown green in the diff. The disposition says the review's gate runs it outside the sandbox before the reviewer starts; I found no record of that run in `logs/scratch/` and could not run it in this read-only sandbox. | The conductor confirms the gate's `make check` result before the merge. |
| F7 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:37 | The replay table names both commits of all 14 diffs, so the same diffs can be read again. I did not verify that the commits exist, because I ran no git command. The script itself remains scratch. | Keep the replay as a command in part two. |
| F8 | advisory, resolved | kgme/checks/plan.py:22 | `plan.py` no longer imports `kgme.crew`; it declares `Task` as a `Protocol` whose eight fields match `kgme/crew.py:41-52`. Only the test imports `kgme.crew`. | None. |
| F9 | cosmetic, resolved | kgme/checks/comments.py:54 | A comment finding takes its place from `syntax.where_line`, and `tests/test_checks.py:478` asserts `<module>` and `A.go`. | None. |
| F10 | cosmetic, resolved | kgme/checks/places.py:106 | `read` is `Callable[[ast.AST], set[str]]`, and `change.spot` types `node` as `ast.expr \| ast.stmt` (`change.py:67`). | None. |
| F11 | advisory, resolved | kgme/checks/situations.py:108 | `open` with a writing mode counts as a write, tested at `tests/test_checks.py:541`. `mkdir`, `.write(` on an open file, `asyncio` subprocesses and `Path.walk` are in the report's Gaps (lines 140 to 141). | None. |
| F12 | advisory | kgme/checks/situations.py:114 | `opens_to_write` reads the first argument of any attribute call named `open` as the mode. That is right for `Path.open`, but for `gzip.open("data.gz")`, `io.open("wax.txt")` or `webbrowser.open(url)` the first argument is a name, and any constant containing `w`, `a`, `x` or `+` counts as a write. It fires only with a second write in the same function or inside a loop. | In part two, use position 0 only when the receiver is not an imported module, or list this under Check 8 in Gaps. |
| F13 | advisory | tests/test_accept.py:1 | The file is still on disk and staged in this worktree's index (`A tests/test_accept.py` in git status). A commit taken from the index, not the saved patch, would include it, and `crew.merge_gate` would refuse the branch. The failure is safe, but it costs a cycle. | Whoever holds the level unstages and deletes it before the commit, or the commit is built from the patch. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | tests/test_checks.py:136 | The 24 item 1 cases now sit in `tests/test_checks.py` (lines 136 to 249), which the task's acceptance command runs. `tests/test_accept.py` is not in the reviewed patch, whose 16 paths all fall inside the task's Outputs. | None for this patch; see F13 for the file still in the index. |
| F2 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:137 | The report now states the choice: a judged line closes with no verdict on record, and part two decides whether a missing verdict stops the close. | None. |
| F3 | advisory | tests/test_checks.py:1 | The file is now 551 lines against ADR-015's roughly 300, up from 412 because closing F1 moved 114 lines in. Every module under `kgme/checks/` is within the limit (largest 188, `situations.py`). The report says so at line 150. | Split along the check seams in part two, once Outputs allow more than one test file. |
| F4 | advisory, resolved | tests/test_checks.py:112 | Three bad-input tests carry `@pytest.mark.situation("malformed-input")` (lines 112, 200, 218), so item 8 passes on the diff's own parsers. `pyproject.toml:35-41` does not register the marker and sets no `--strict-markers` or `filterwarnings`, so the result is three warnings, as the report says at line 136. | Register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:148 | Unchanged and stated: red-first held for items 4, 5 and 8 only, and items 2, 3, 6 and 7 rest on their planted cases. | None possible; the integration review weighs those four. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:152 | `make check` is still not shown green in the diff. The disposition says the review's gate runs it outside the sandbox before the reviewer starts; I found no record of that run in `logs/scratch/` and could not run it in this read-only sandbox. | The conductor confirms the gate's `make check` result before the merge. |
| F7 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:37 | The replay table names both commits of all 14 diffs, so the same diffs can be read again. I did not verify that the commits exist, because I ran no git command. The script itself remains scratch. | Keep the replay as a command in part two. |
| F8 | advisory, resolved | kgme/checks/plan.py:22 | `plan.py` no longer imports `kgme.crew`; it declares `Task` as a `Protocol` whose eight fields match `kgme/crew.py:41-52`. Only the test imports `kgme.crew`. | None. |
| F9 | cosmetic, resolved | kgme/checks/comments.py:54 | A comment finding takes its place from `syntax.where_line`, and `tests/test_checks.py:478` asserts `<module>` and `A.go`. | None. |
| F10 | cosmetic, resolved | kgme/checks/places.py:106 | `read` is `Callable[[ast.AST], set[str]]`, and `change.spot` types `node` as `ast.expr \| ast.stmt` (`change.py:67`). | None. |
| F11 | advisory, resolved | kgme/checks/situations.py:108 | `open` with a writing mode counts as a write, tested at `tests/test_checks.py:541`. `mkdir`, `.write(` on an open file, `asyncio` subprocesses and `Path.walk` are in the report's Gaps (lines 140 to 141). | None. |
| F12 | advisory | kgme/checks/situations.py:114 | `opens_to_write` reads the first argument of any attribute call named `open` as the mode. That is right for `Path.open`, but for `gzip.open("data.gz")`, `io.open("wax.txt")` or `webbrowser.open(url)` the first argument is a name, and any constant containing `w`, `a`, `x` or `+` counts as a write. It fires only with a second write in the same function or inside a loop. | In part two, use position 0 only when the receiver is not an imported module, or list this under Check 8 in Gaps. |
| F13 | advisory | tests/test_accept.py:1 | The file is still on disk and staged in this worktree's index (`A tests/test_accept.py` in git status). A commit taken from the index, not the saved patch, would include it, and `crew.merge_gate` would refuse the branch. The failure is safe, but it costs a cycle. | Whoever holds the level unstages and deletes it before the commit, or the commit is built from the patch. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **Reviewed patch:** sha256 prefix `da248be71115455a`, matching the `.sha` file beside it. It holds 16 files: the report, 14 modules under `kgme/checks/`, and `tests/test_checks.py`.
- **Not run:** I ran no pytest and no git command, so "green after" rests on the gate. The report's count of 138 tests does match a hand count of the parametrised cases, and tracing the moved item 1 cases and the new F9 and F11 tests through the code found no mismatch.
- **Scope:** items 9 and 10 and all wiring are absent by the conductor's ruling, and the report says at its top that nothing calls these checks yet. The handoff's Outputs outside this task (`kgme/commands/accept.py`, `kgme/gate.py`, and the rest) are the integration review's measure.
- **Docstrings:** the diff carries no comment and no docstring, which follows ADR-034 decisions 2 and 6 and item 7 of the handoff. I did not hold ADR-015's module-docstring line against it, since ADR-034 is the later rule and the handoff names docstring requests as wrong findings.
- **The diff under its own rules:** I found no unsafe call, no test that opens live state, no comment, and no unmarked situation in the added code. The only tool-read line is `# fmt: skip` at `tests/test_checks.py:392`.
- **For part two:** the report (line 125) lists seven places and ten December ledger lines where an outcome names no intent. Those must be settled before the event validator refuses them, or a workspace quarantine would fail to record itself.
