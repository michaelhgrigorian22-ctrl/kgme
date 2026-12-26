---
id: AUDIT-0436
type: report
status: final
handoff: HANDOFF-0159:suffix
author: codex
source: inferred
sources: ["HANDOFF-0159:suffix", "staged diff sha256 fd57f833ff3520722c3043eb22adf01e5ed5574f83c5a0302fdc4207c5c96299"]
tier: 2
created: 2026-12-25T17:40:36-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0159:suffix, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `fd57f833ff3520722c3043eb22adf01e5ed5574f83c5a0302fdc4207c5c96299`. Verdict **PASS**: blocking 0, transient 1, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:82 | The existing docstring of `is_folder` still says an entry is a folder when it "has no suffix", which `Makefile` now contradicts. The diff leaves it untouched and the report discloses this under "Known limits", citing ADR-034. | None in this diff: ADR-034 decision 6 refuses a diff that adds a docstring, and decision 7 removes existing ones by script. Carry it to the weekly review. |
| F2 | advisory | kgme/session_logic.py:33 | `FILES_WITHOUT_SUFFIX` duplicates `BARE_NAMES` in `kgme/loop_outputs.py:38`. The test at tests/test_outputs_no_suffix.py:96 pins one direction only (every `BARE_NAMES` entry is a file to the renderer). A name added here alone would be dropped by `parse_outputs` at top level with no failing test. The report states this limit. | Consider asserting the two tuples are equal, or one shared constant in a pure module, in a follow-up. |
| F3 | advisory | docs/audit/2026-12-25-file-without-suffix.md:2 | `AUDIT-0433` is the only id above 0430 in this worktree. Ids are allocated across worktrees (`kgme/audit_ids.py`), so its uniqueness cannot be confirmed from here. | The integration review or `make check` on main confirms no other audit carries 0433. |
| F4 | transient | tests/test_outputs_no_suffix.py:1 | The acceptance check was not run, because the review sandbox is read-only. Red-before and green-after were established by reading the code only. | The gate runs `uv run --frozen pytest -q tests/test_outputs_no_suffix.py` and `make check` outside the sandbox. |

## Verdict

PASS

## Reviewer text

Checks done; writing up the review now.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:82 | The existing docstring of `is_folder` still says an entry is a folder when it "has no suffix", which `Makefile` now contradicts. The diff leaves it untouched and the report discloses this under "Known limits", citing ADR-034. | None in this diff: ADR-034 decision 6 refuses a diff that adds a docstring, and decision 7 removes existing ones by script. Carry it to the weekly review. |
| F2 | advisory | kgme/session_logic.py:33 | `FILES_WITHOUT_SUFFIX` duplicates `BARE_NAMES` in `kgme/loop_outputs.py:38`. The test at tests/test_outputs_no_suffix.py:96 pins one direction only (every `BARE_NAMES` entry is a file to the renderer). A name added here alone would be dropped by `parse_outputs` at top level with no failing test. The report states this limit. | Consider asserting the two tuples are equal, or one shared constant in a pure module, in a follow-up. |
| F3 | advisory | docs/audit/2026-12-25-file-without-suffix.md:2 | `AUDIT-0433` is the only id above 0430 in this worktree. Ids are allocated across worktrees (`kgme/audit_ids.py`), so its uniqueness cannot be confirmed from here. | The integration review or `make check` on main confirms no other audit carries 0433. |
| F4 | transient | tests/test_outputs_no_suffix.py:1 | The acceptance check was not run, because the review sandbox is read-only. Red-before and green-after were established by reading the code only. | The gate runs `uv run --frozen pytest -q tests/test_outputs_no_suffix.py` and `make check` outside the sandbox. |

## Verdict

PASS

## Notes

- **Reviewed diff:** sha256 prefix `fd57f833ff352072`, matching `logs/scratch/review-handoff-0159-suffix.sha`.
- **The change:** one constant and two lines in `is_folder` (`kgme/session_logic.py:33`, `:84-85`). It matches the handoff's What:
  - **What 1:** the match is exact and on the last part of the path, so `Makefile` and `kgme/Makefile` are files.
  - **What 2:** `Makefile/`, `Makefile/x`, `Makefile/.`, `makefile`, `Makefile2`, `xMakefile` and `LICENSE` stay folders, and the function reads no disk.
  - **What 3:** `render` and `git_rules` then emit the exact-path rules in both forms: `Edit(/<ws>/Makefile)`, `git add -- Makefile`, `git add -- <ws>/Makefile`, and the two `git commit --only … -m *` rules.
- **Builder's request agrees with its rules:** `ClaudeAdapter.request` calls the same `is_folder`, and the last test pins that.
- **Red before, green after, by reading:** the file holds 18 cases. Six fail on the old code: the two parametrised exact-path cases, the five-rules case, the `BARE_NAMES` case, the disk case and the request case. The other 12 hold unchanged behaviour. This matches the report's count.
- **Test walk-through:** I traced each assertion against `control/policy/sessions/loose.json`, `is_allowed` and `matches` in `kgme/checks/plan.py`, and the `crew.Task` field order, and found no assertion that would fail on the new code.
- **Handoff's "Tests, red first":** every bullet has a test.
- **Acceptance items:** item 1 (`make check`) is the gate's, and item 2 is the conductor's, as the report says. Neither is this task's measure.
- **ADR-015:**
  - `session_logic.py` is 165 lines and stays pure.
  - The test file is 119 lines; its `read_rules` helper reads the committed template, consistent with its name.
  - The diff adds no dependency, no subprocess, no `TODO` and no `shell=True`.
  - Every test carries the `blocking` marker, which `pyproject.toml` registers.
- **Docstrings:** the diff adds none. ADR-034 (accepted, amends ADR-015) forbids new ones and says a reviewer no longer asks for them, so I raised no finding on it despite the review brief's wording.
- **Report's caller table:** I spot-checked `is_folder` in `kgme/checks/outputs.py`, `located` in `kgme/checks/plan.py`, and `BARE_NAMES` and `is_inside` in `kgme/loop_outputs.py`; each matches the code. I did not verify the rows for `crew.py`, `atlas_slice.py`, `atlas_read.py`, `commit_io.py`, `merge_rules.py`, `toolbox_read.py`, `coherence.py` or the Codex adapter.
- **Commit rule wildcard:** `-m *` is the same form every other file Output already gets, so this diff does not widen it.
