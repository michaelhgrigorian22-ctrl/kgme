---
id: AUDIT-0386
type: report
status: final
handoff: HANDOFF-0137:build
author: codex
source: inferred
sources: ["HANDOFF-0137:build", "staged diff sha256 1c1f29878eaae90c3a915b6eaca8b6f7e6a1900899a4659f2f7e8ee41c1780cb"]
tier: 2
created: 2026-12-14T23:23:51-08:00
period: 2026-12-14
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0137:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `1c1f29878eaae90c3a915b6eaca8b6f7e6a1900899a4659f2f7e8ee41c1780cb`. Verdict **PASS**: blocking 0, transient 1, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | transient | docs/audit/2026-12-14-slice-tests-off-the-live-tree.md:77 | The task's acceptance check is `make check`, red before and green after. The report says neither `ruff` nor `make check` ran because the builder's session refused them; its green evidence is the slice suite alone (30 passed). I could not run them either. By reading, the longest added line is 98 characters against a limit of 100, and I see nothing in the diff that ruff's E, F, W, I, UP or B rules would flag. | The gate runs `make check` on the branch before the landing and its result is added to the report. |
| F2 | advisory | tests/test_atlas_slice.py:333 | `test_c3_f9_…` and the `--around . --budget 1000` step of `test_c4_f10_…` (line 349) still depend on the live tree: each needs the first seed by path to fit 1,000 tokens with its lists whole. If enough documents name that file, both fail the same way `main` just did. They fall outside item 1's wording, since they name no seed, and the builder recorded the decision at 0.2. | Move both to a small tree under `tmp_path` in a follow-up, or assert only fit and the last line. |
| F3 | advisory | tests/test_atlas_slice.py:3 | The module docstring still says the HANDOFF-0047 slice names `kgme/session.py` "within the default budget" and cites `--budget 500`; no test asserts the first any more. ADR-034 forbids adding docstrings, so the builder left it alone. | Leave it to ADR-034's removal script, or strike the clause when Michou asks. |
| F4 | advisory | tests/test_atlas_slice.py:378 | The file is 378 lines, up from 331, against ADR-015's limit of about 300. It was already over before this diff. | Split the review-cycle tests (`test_c1_…` to `test_c5_…`) into their own file in a later handoff. |
| F5 | advisory | tests/test_atlas_slice.py:112 | The new forty-documents case takes its slice at `WHOLE`, so it would pass with any number of documents. It meets the handoff's wording ("the assertions of item 1 still hold") but never exercises a cut on that tree. | Optionally add a default-budget read of the same tree that asserts fit and the last line only. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | transient | docs/audit/2026-12-14-slice-tests-off-the-live-tree.md:77 | The task's acceptance check is `make check`, red before and green after. The report says neither `ruff` nor `make check` ran because the builder's session refused them; its green evidence is the slice suite alone (30 passed). I could not run them either. By reading, the longest added line is 98 characters against a limit of 100, and I see nothing in the diff that ruff's E, F, W, I, UP or B rules would flag. | The gate runs `make check` on the branch before the landing and its result is added to the report. |
| F2 | advisory | tests/test_atlas_slice.py:333 | `test_c3_f9_…` and the `--around . --budget 1000` step of `test_c4_f10_…` (line 349) still depend on the live tree: each needs the first seed by path to fit 1,000 tokens with its lists whole. If enough documents name that file, both fail the same way `main` just did. They fall outside item 1's wording, since they name no seed, and the builder recorded the decision at 0.2. | Move both to a small tree under `tmp_path` in a follow-up, or assert only fit and the last line. |
| F3 | advisory | tests/test_atlas_slice.py:3 | The module docstring still says the HANDOFF-0047 slice names `kgme/session.py` "within the default budget" and cites `--budget 500`; no test asserts the first any more. ADR-034 forbids adding docstrings, so the builder left it alone. | Leave it to ADR-034's removal script, or strike the clause when Michou asks. |
| F4 | advisory | tests/test_atlas_slice.py:378 | The file is 378 lines, up from 331, against ADR-015's limit of about 300. It was already over before this diff. | Split the review-cycle tests (`test_c1_…` to `test_c5_…`) into their own file in a later handoff. |
| F5 | advisory | tests/test_atlas_slice.py:112 | The new forty-documents case takes its slice at `WHOLE`, so it would pass with any number of documents. It meets the handoff's wording ("the assertions of item 1 still hold") but never exercises a cut on that tree. | Optionally add a default-budget read of the same tree that asserts fit and the last line only. |

## Verdict

PASS

## Notes

- **Reviewed:** sha256 prefix `1c1f29878eaae90c`, matching the `.sha` file. Nothing was run; every judgement is from reading the patch, the test file, `kgme/atlas_slice.py`, `kgme/atlas_read.py`, `pyproject.toml`, `kgme.toml` and the `Makefile`.
- **What 1:** the six tests the report lists are the ones that named a seed or list entry on the clone, and each now passes `budget=WHOLE` (10,000,000 tokens). I read all 30 tests and found no other assertion of that kind at the default budget. `test_a_slice_names_nothing_under_memory_or_logs` holds at any size.
- **What 2:** the new default-budget test asserts only that the text fits and that the last line is `Cut at …` or `Complete: …`. `kgme.toml` sets `slice_budget = 3000`, equal to `SLICE_BUDGET`, so the comparison is sound today; the old test carried the same coupling.
- **What 3:** the report's search list matches the file.
- **New case:** it builds under `tmp_path`, so it is not a checkout. The report explains why it counts only `docs/readers/` entries: the handoff itself also names both seeds, which gave 41 on the first build.
- **Acceptance 2:** the report quotes the two tests red on `d4820c0`, then green, and the new case.
- **ADR-015 and ADR-034:** `write_tree` is an effect with the right prefix and type hints; it has no docstring, which ADR-034 requires. Every new test carries `@pytest.mark.blocking`. No TODO, no `shell=True`, no new dependency, no new subprocess.
- **Outputs:** only the two paths the task names are in the diff. The report's frontmatter matches its sibling audits, and `AUDIT-0385` is not used elsewhere under `docs/`.
