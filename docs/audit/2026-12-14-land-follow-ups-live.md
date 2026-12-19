---
id: AUDIT-0388
type: report
status: final
handoff: HANDOFF-0134
author: claude-code
source: inferred
sources: ["HANDOFF-0134", "HANDOFF-0130", "HANDOFF-0137", "ADR-004", "ADR-015", "ADR-016", "ADR-023", "ADR-034", "kgme/land.py", "kgme/land_io.py", "tests/test_land.py"]
tier: 2
created: 2026-12-15T00:35:00-08:00
period: 2026-12-14
---

# HANDOFF-0134: the close waits for the index, is linted, and names the builder's report

Built on `crew/HANDOFF-0134/build`, cut from `main` at `b97ad58`. Built alone, without proposal 0131, as the conductor directed. Changed: `kgme/land.py`, `kgme/land_io.py`, `tests/test_land.py`. The CLI modules are untouched. `run_land` has no new parameter. Lint reads the `settings` it already takes.

## Why, again
The close failed on a held `index.lock` under `land:HANDOFF-0130` at 20:27:38 on 12-14. It failed again at 23:36:01 under `land:HANDOFF-0137`. The first new test reproduced it: `fatal: Unable to create '…/.git/index.lock': File exists.`

## What changed
1. **The close waits for the index.** `land_io.run_index_git` runs the git commands of the close: `mv` and `add` of the handoff, `add` of the audits, and `commit`.
   - While git answers that `index.lock` exists, it retries every `INDEX_POLL` (0.25 s) for up to `INDEX_WAIT` (30 s). After that it raises as before, and the outcome reads `filing failed`.
   - `land.index_held` recognises the lock by git's own message, `index.lock': File exists`. The commands run with `LC_ALL=C` so that message is always in English.
   - Any other git error is not retried. The existing test that raises `index.lock exists` by hand still fails on its first run, as it should.
   - A close that waited says so in its outcome on the ledger: `after N.Ns waiting for the index lock`.
2. **The close is linted before anything is moved.** `write_handoff` computes the closed text, then `check_close` lints it before the `git mv`. The audits are staged only after that.
   - `land.close_findings` applies the rules of `kgme lint` to the closed handoff at its `done/` path: `lint.lint_files` with the registered tracks, plus `check_caps` with `[caps]`. Only blocking findings count. A `ValueError` from a half-written `[tracks]` or `[caps]` table is reported the same way.
   - On red, nothing in the checkout has been touched: the handoff stays open at the top with any local edits byte for byte. `run_locked` returns exit 1 with status `error` and the words `proven=<head> landed …; the close is not filed, lint is red: <finding lines>; fix it and run kgme land again to close`.
   - The merge stays. The `proven=` token lets the next call finish the close.
   - If an earlier failed close left the handoff in `done/` uncommitted, it is linted there and left as it is.
   - The filed review audits are not linted: the review writes them as they are, and lint is limited to what the close itself edits.
3. **The report field names the handoff's own report.**
   - `read_merge_of` finds the merge commit of the head on `main`'s first-parent line, both for a fresh landing and an earlier one.
   - `read_added_reports` lists the `.md` files that merge adds under the audit folder and reads them from the merge commit.
   - `land.own_report` picks the one whose frontmatter has `handoff: <id>`. Without exactly one such report, `report:` names the PASS audit, as before.
   - `completed:` still comes from the PASS audit's `created:`, the existing convention that a handoff completes at its PASS. It falls back to the chosen report's `created:` only when the PASS audit file is missing.

## Tests, red first
`uv run --frozen pytest -q tests/test_land.py` before the build: `3 failed, 56 passed`.
- `test_a_close_waits_for_an_index_held_after_the_merge_commit`: a post-commit hook holds `index.lock` for 2 s after the merge commit, once.
  - Red: `filing failed: fatal: Unable to create '…/index.lock': File exists.`
  - Green: one call ends ok, the outcome names the wait, and the land outcomes are `["ok"]`.
- `test_a_close_that_turns_lint_red_keeps_the_merge_and_the_handoff_open`: the handoff carries an unstaged local edit, and a `[caps]` handoff cap is exceeded only by the closed text.
  - Red: the close was filed, exit 0.
  - Green: exit 1 and the finding is named. The merge is on `HEAD`. The handoff is at the top, byte for byte as it was edited, and still tracked there. Nothing is in `done/`, and the index is clean. With the cap removed, a second call closes it. The outcomes are `["error", "ok"]`.
- `test_a_diff_that_adds_its_own_report_is_named_by_the_done_handoff`: the branch adds `docs/audit/2026-12-14-toy.md` with `handoff: HANDOFF-0900`.
  - Red: `report:` named the PASS audit AUDIT-0002.
  - Green: it names the toy report, and `completed:` is the PASS audit's `created:`.

After the build: `tests/test_land.py` 59 passed. `tests/test_land.py` with `tests/test_land_after.py`: 80 passed.

## Review
- Cycle 0 did not reach review: `make check` was red on `ruff format` of one test signature. Fixed.
- Cycle 1 (AUDIT-0392) returned BLOCK.
  - **F1 (blocking):** a red close restored the handoff from `HEAD` and lost an unstaged local edit. Fixed from a red test: the lint now runs before anything is moved (item 2), and the red-close test now carries an edit.
  - **F2 (advisory):** the index wait was silent. Fixed: the wait is named in the outcome.
  - **F3 (advisory):** lint ran after the move, and a `ValueError` from config could escape. Fixed as described in item 2.
  - **F4 (advisory):** `completed:` took the builder's report date. Fixed: it keeps the PASS audit's `created:`, and the test asserts it.
  - **F5:** split the module, add docstrings. Rejected by the conductor's ruling.
  - **F6 (advisory):** the lock message depends on the locale. Fixed with `LC_ALL=C`.

## Acceptance
1. `make check`: run by the review gate, outside the sandbox.
2. **Pending:** the next real landing closes in one call. This can only be shown by a real landing after this merges.

## Decisions (ADR-023)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Lint the closed handoff in-process with the lint and caps rules, not by running `kgme lint` | 2 | 0.2 | 0.4 | no |
| Retry only on git's own index-lock message, for up to 30 s | 1 | 0.1 | 0.1 | no |
| `completed:` keeps the PASS audit's `created:` when `report:` names the builder's report | 2 | 0.2 | 0.4 | no |
| A red close keeps the merge and leaves the handoff open (from the handoff) | 3 | 0.3 | 0.9 | no, listed |
| The report field prefers the builder's report (from the handoff) | 2 | 0.3 | 0.6 | no, listed |

The first decision has a reason. Running `kgme lint` as a command would lint the whole tree with the real repository's config. That fails in every fixture, including `tests/test_land_after.py`, which is not an Output. The failure that happened was the handoff's own cap, and that is what is now linted.

## How to check it
`uv run --frozen pytest -q tests/test_land.py`
