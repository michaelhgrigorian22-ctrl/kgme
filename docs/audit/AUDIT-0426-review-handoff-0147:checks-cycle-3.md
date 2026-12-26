---
id: AUDIT-0426
type: report
status: final
handoff: HANDOFF-0147:checks
author: codex
source: inferred
sources: ["HANDOFF-0147:checks", "staged diff sha256 c28a4e3ec87175f9287d8a23d932997e621e2624308cecb093e06e7561d07c3c"]
tier: 2
created: 2026-12-25T16:01:10-08:00
period: 2026-12-25
review_cycle: 3
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0147:checks, cycle 3

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `c28a4e3ec87175f9287d8a23d932997e621e2624308cecb093e06e7561d07c3c`. Verdict **PASS**: blocking 0, transient 1, cosmetic 1, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | tests/test_accept.py:1 | The 24 item 1 tests are back in `tests/test_accept.py`, byte for byte the block removed from `tests/test_checks.py` (old lines 136 to 247) plus a four-line copy of `said`. The handoff names the file in its Outputs (line 44), but the task's Outputs as given to this review do not. The builder cites a conductor ruling of 2026-12-25; I found no record of it under `logs/`. The task's acceptance command `uv run --frozen pytest -q tests/test_checks.py` no longer runs any item 1 test; only `make check` and the report's own command (line 155) do. | The conductor confirms the ruling on record and adds `tests/test_accept.py` to the task's acceptance command, or the integration review runs both files. |
| F2 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:137 | Unchanged by this patch: the report states that a judged line closes with no verdict on record. | None. |
| F3 | advisory | tests/test_checks.py:1 | The file is 436 lines on disk, down from 551 and still over ADR-015's roughly 300. `tests/test_accept.py` is 122. The report says so at line 150. | Split along the check seams in part two. |
| F4 | advisory, resolved | tests/test_checks.py:110 | The three `@pytest.mark.situation("malformed-input")` marks are now at `tests/test_checks.py:110` and `tests/test_accept.py:76` and `:94`. `pyproject.toml:35-41` still does not register the marker, so the result is the three warnings the report states at line 136. | Register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:148 | Unchanged and stated: red-first held for items 4, 5 and 8 only. | None possible; the integration review weighs items 2, 3, 6 and 7. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:152 | `make check` is still not shown green. `logs/scratch/` holds only the patch and its `.sha`, with no record of the gate's run, and I could not run it in this sandbox. | The conductor confirms the gate's `make check` result before the merge. |
| F7 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:37 | Unchanged by this patch. | None. |
| F8 | advisory, resolved | kgme/checks/plan.py:22 | Unchanged by this patch; not re-read this cycle. | None. |
| F9 | cosmetic, resolved | kgme/checks/comments.py:54 | Unchanged by this patch; its test is now at `tests/test_checks.py:363`. | None. |
| F10 | cosmetic, resolved | kgme/checks/places.py:106 | Unchanged by this patch; not re-read this cycle. | None. |
| F11 | advisory, resolved | kgme/checks/situations.py:108 | Unchanged by this patch; its test is now at `tests/test_checks.py:426`. | None. |
| F12 | advisory | kgme/checks/situations.py:114 | Unchanged by this patch and still open: `gzip.open("data.gz")` and similar module-level `open` calls can be read as a write. | In part two, narrow it or list it under Check 8 in Gaps. |
| F13 | advisory | kgme/crew.py:387 | The file is now meant to be committed, so last cycle's fix no longer applies. The risk it named is now certain unless the plan changes: `merge_gate` refuses every changed path outside `task.outputs` (`kgme/crew.py:385-387`, called at `kgme/crew_io.py:537`), and a mechanical refusal quarantines the task. The allowance for `tests/` in `read_stray_writes` (`kgme/crew_io.py:600`) covers uncommitted files only. | The conductor adds `tests/test_accept.py` to the task's Outputs in the plan before the merge. |
| F14 | cosmetic | docs/audit/2026-12-25-checks-before-reviewers.md:8 | The report's `sources:` names `tests/test_checks.py` but not `tests/test_accept.py`, which now holds the item 1 tests. | Add the path to `sources:`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | tests/test_accept.py:1 | The 24 item 1 tests are back in `tests/test_accept.py`, byte for byte the block removed from `tests/test_checks.py` (old lines 136 to 247) plus a four-line copy of `said`. The handoff names the file in its Outputs (line 44), but the task's Outputs as given to this review do not. The builder cites a conductor ruling of 2026-12-25; I found no record of it under `logs/`. The task's acceptance command `uv run --frozen pytest -q tests/test_checks.py` no longer runs any item 1 test; only `make check` and the report's own command (line 155) do. | The conductor confirms the ruling on record and adds `tests/test_accept.py` to the task's acceptance command, or the integration review runs both files. |
| F2 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:137 | Unchanged by this patch: the report states that a judged line closes with no verdict on record. | None. |
| F3 | advisory | tests/test_checks.py:1 | The file is 436 lines on disk, down from 551 and still over ADR-015's roughly 300. `tests/test_accept.py` is 122. The report says so at line 150. | Split along the check seams in part two. |
| F4 | advisory, resolved | tests/test_checks.py:110 | The three `@pytest.mark.situation("malformed-input")` marks are now at `tests/test_checks.py:110` and `tests/test_accept.py:76` and `:94`. `pyproject.toml:35-41` still does not register the marker, so the result is the three warnings the report states at line 136. | Register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:148 | Unchanged and stated: red-first held for items 4, 5 and 8 only. | None possible; the integration review weighs items 2, 3, 6 and 7. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:152 | `make check` is still not shown green. `logs/scratch/` holds only the patch and its `.sha`, with no record of the gate's run, and I could not run it in this sandbox. | The conductor confirms the gate's `make check` result before the merge. |
| F7 | advisory, resolved | docs/audit/2026-12-25-checks-before-reviewers.md:37 | Unchanged by this patch. | None. |
| F8 | advisory, resolved | kgme/checks/plan.py:22 | Unchanged by this patch; not re-read this cycle. | None. |
| F9 | cosmetic, resolved | kgme/checks/comments.py:54 | Unchanged by this patch; its test is now at `tests/test_checks.py:363`. | None. |
| F10 | cosmetic, resolved | kgme/checks/places.py:106 | Unchanged by this patch; not re-read this cycle. | None. |
| F11 | advisory, resolved | kgme/checks/situations.py:108 | Unchanged by this patch; its test is now at `tests/test_checks.py:426`. | None. |
| F12 | advisory | kgme/checks/situations.py:114 | Unchanged by this patch and still open: `gzip.open("data.gz")` and similar module-level `open` calls can be read as a write. | In part two, narrow it or list it under Check 8 in Gaps. |
| F13 | advisory | kgme/crew.py:387 | The file is now meant to be committed, so last cycle's fix no longer applies. The risk it named is now certain unless the plan changes: `merge_gate` refuses every changed path outside `task.outputs` (`kgme/crew.py:385-387`, called at `kgme/crew_io.py:537`), and a mechanical refusal quarantines the task. The allowance for `tests/` in `read_stray_writes` (`kgme/crew_io.py:600`) covers uncommitted files only. | The conductor adds `tests/test_accept.py` to the task's Outputs in the plan before the merge. |
| F14 | cosmetic | docs/audit/2026-12-25-checks-before-reviewers.md:8 | The report's `sources:` names `tests/test_checks.py` but not `tests/test_accept.py`, which now holds the item 1 tests. | Add the path to `sources:`. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **Reviewed patch:** sha256 prefix `c28a4e3ec87175f9`, matching the `.sha` file. It has three paths: the report, `tests/test_accept.py` (new, 122 lines) and `tests/test_checks.py` (115 lines and two imports removed).
- **The move is clean.** By my count of parametrized cases the two files hold 24 and 114 tests, 138 together as the report says. `tests/test_checks.py` keeps no reference to `acceptance` or `Result`. I ran nothing, so the count is from reading.
- **The PASS will not merge as the plan stands (F13).** The branch is refused by the merge gate until the task's Outputs include `tests/test_accept.py`. It is advisory because the refusal is safe and reversible, and the fix is the conductor's, not the builder's.
- **The ruling behind F1 is taken on the builder's word.** I searched `logs/` for `test_accept` and found nothing. The handoff itself does name the file, so the diff is right against the handoff either way.
- **Docstrings and comments:** none were added and none are asked for, per ADR-034 as the dispositions state.
- **Not re-verified this cycle:** nothing under `kgme/checks/` is in the patch, so F8, F10 and F12 are carried from the last cycle without a fresh read.
- **Acceptance items:** the handoff's item 1 (`make check`) rests on F6, and item 2 (the replay) is in the report at lines 36 to 64, unchanged.
