---
id: AUDIT-0508
type: report
status: final
handoff: HANDOFF-0178:folders
author: codex
source: inferred
sources: ["HANDOFF-0178:folders", "staged diff sha256 205df05347c11665cde3a3bf51f50b0bcad1cb84f36dd48c403194b0e97b1c9e"]
tier: 2
created: 2026-12-30T21:38:53-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0178:folders, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `205df05347c11665cde3a3bf51f50b0bcad1cb84f36dd48c403194b0e97b1c9e`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F3 | advisory | kgme/layout_read.py:43 | The beside-check runs only when the main checkout's own name is in `home`, which is narrower than the handoff's "only when the checkout is the main one". Renaming `brain/` therefore switches the check off silently. The report records this under Decisions and Known limits, and the trial-clone reason holds. | Leave as built. For the weekly review: consider an advisory finding when a main checkout's name is not in `home`, so the switch-off is visible. |
| F4 | advisory | kgme/layout_read.py:52 | A `[layout]` section missing `home` or `brain` raises `KeyError`, which `kgme/commands/lint.py:91` does not catch. Lint then ends in a traceback, not the exit-2 line it gives for git failures. | Add `KeyError` to the caught tuple, or check the two keys in `read_findings` and raise `ValueError` naming the missing one. |
| F5 | advisory | kgme/commands/lint.py:91 | The exit-2 path ("the folders could not be read") has no test, though the report states it as a decision. A failed git call also prints only the command and exit status, not git's stderr, unlike the skills-dating branch at line 61. | Add one test with a non-git base expecting exit 2, and print the decoded `error.stderr` when the error is a `CalledProcessError`. |
| F6 | advisory | tests/test_layout.py:184 | The real-file test asserts tracked ⊆ `brain` only, so a listed name that git does not track passes. I could not confirm from the read-only sandbox that `.agents` is tracked; if it is not, the entry at kgme.toml:211 is a standing allowance for an unapproved folder. | Confirm with `git ls-files .agents` at the gate. Optionally assert that every hidden name in `brain` is tracked. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/layout_read.py:43 | The beside-check runs only when the main checkout's own name is in `home`, which is narrower than the handoff's "only when the checkout is the main one". Renaming `brain/` therefore switches the check off silently. The report records this under Decisions and Known limits, and the trial-clone reason holds. | Leave as built. For the weekly review: consider an advisory finding when a main checkout's name is not in `home`, so the switch-off is visible. |
| F2 | advisory | kgme/layout_read.py:52 | A `[layout]` section missing `home` or `brain` raises `KeyError`, which `kgme/commands/lint.py:91` does not catch. Lint then ends in a traceback, not the exit-2 line it gives for git failures. | Add `KeyError` to the caught tuple, or check the two keys in `read_findings` and raise `ValueError` naming the missing one. |
| F3 | advisory | kgme/commands/lint.py:91 | The exit-2 path ("the folders could not be read") has no test, though the report states it as a decision. A failed git call also prints only the command and exit status, not git's stderr, unlike the skills-dating branch at line 61. | Add one test with a non-git base expecting exit 2, and print the decoded `error.stderr` when the error is a `CalledProcessError`. |
| F4 | advisory | tests/test_layout.py:184 | The real-file test asserts tracked ⊆ `brain` only, so a listed name that git does not track passes. I could not confirm from the read-only sandbox that `.agents` is tracked; if it is not, the entry at kgme.toml:211 is a standing allowance for an unapproved folder. | Confirm with `git ls-files .agents` at the gate. Optionally assert that every hidden name in `brain` is tracked. |

## Verdict
PASS

## Notes
- **Reviewed patch:** sha256 prefix `205df05347c11665`, matching the `.sha` file. Nothing was run; the sandbox is read-only, so the red-then-green claims and the 140 passing tests are the builder's stated evidence, not mine.
- **Handoff's What:** all four items are built as specified, apart from the F1 narrowing.
- **Tests:** each of the seven lines under "Tests, red first" has a test in `tests/test_layout.py`. Three more cover tracked folders that are hidden, ignored or absent, the trial clone, and `--root`/`--base`.
- **Acceptance item 1 (`make check`):** this is the gate's to run. Two things I checked by reading that bear on it:
  - The fixture `kgme.toml` in the tests is the conftest fixture config plus `[layout]`. The fixture has no `[layout]` of its own, so there is no duplicate table.
  - Importing `LIVE` from `test_live_config` passes the `test_config_scan` rule as written, because `LIVE` is a `/` expression and not a root name.
- **Acceptance item 2:** I verified the builder's disposition. The report states it is pending and the conductor's after landing, and lists under Known limits that lint blocks every commit on `main` until `design/` and `kgme/` beside `brain/` are removed by Michou's line.
- **ADR-015:** all files are well under 300 lines. `layout.py` is pure, and the effects in `layout_read.py` are named `run_git` and `read_*`. Git is called with argument lists and a 60-second timeout. There is no `shell=True`, no TODO, no new dependency, and no comment or docstring in the new code.
- **Report-only:** the code never moves or deletes a folder. The first test asserts the offending folder is still there after lint.


## Ids given by code

F1 is F3
F2 is F4
F3 is F5
F4 is F6
