---
id: AUDIT-0450
type: report
status: final
handoff: HANDOFF-0160:launcher
author: codex
source: inferred
sources: ["HANDOFF-0160:launcher", "staged diff sha256 d21b669b3b9c815f624aaaa86722bb2a291a5a99923528e6ffb0988a02c8241c"]
tier: 2
created: 2026-12-25T19:48:00-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0160:launcher, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `d21b669b3b9c815f624aaaa86722bb2a291a5a99923528e6ffb0988a02c8241c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:182 | `opened_lines` counts covering lines only in the main checkout's deny list, and only in the plain form `Edit(/folder/...)`. A covering line of another form, or one in the level template's own list, still denies the path while the start note records `opened`. The path stays closed, so only the record is wrong. | Count over the merged list, and record `opening_error` when a line of another form could cover the path. |
| F2 | advisory | kgme/session.py:163 | The launcher calls the guard hook's private `_read_path_problem` and `_read_handoff_problem`. A rename would raise an uncaught `AttributeError` and stop the launch. It fails closed, and the report discloses it. | In a later handoff, give both functions public names. |
| F3 | advisory | kgme/session.py:1 | The file is now 416 lines against ADR-015's limit of about 300. The report discloses it. | Through a later handoff, move `read_covered`, `read_opening_problem` and `read_opening` to their own module. |
| F4 | advisory | kgme/session.py:142 | A page created after launch under the freed line has no deny line. The guard refuses it to the file tools, and a test shows that. A program started from Bash is held only by the sandbox and the merge gate. Item 1 asks for this design, and the report states the gap. | Measure in a live cell whether the sandbox stops a Bash-created `docs/*.md`, and record the result in `docs/DEBT.md`. |
| F5 | advisory | kgme/rules_io.py:261 | A role that names topics used to be refused on a broken page and now starts without rules. This follows item 4, but it moves from fail-closed to fail-open for such roles. | None in this diff. Decide at the weekly review whether such a role should refuse when `rules_error` is set. |
| F6 | cosmetic | kgme/checks/stale_rule.py:48 | `pattern_problem` calls `space_problem(pattern)` twice. | Bind the result once. |
| F7 | cosmetic | docs/audit/2026-12-25-rules-page-in-place.md:61 | "How to check it" gives a `-k` selection, not the task's acceptance command. | Use `uv run --frozen pytest -q tests/test_rules_in_place.py tests/test_rules.py tests/test_stale_rule.py`. |
| F8 | advisory | kgme/rules.py:22 | `publish` is held with the `un` and `re` prefixes, but `sign` and `submit` are not held with `un`. So "unsigned" or "unsubmitted" in a rule outside the held topics needs no quote. Item 2 says "their forms", and whether a negation counts is arguable. | Allow an `(un)?` prefix on both, with a test case for each. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:182 | `opened_lines` counts covering lines only in the main checkout's deny list, and only in the plain form `Edit(/folder/...)`. A covering line of another form, or one in the level template's own list, still denies the path while the start note records `opened`. The path stays closed, so only the record is wrong. | Count over the merged list, and record `opening_error` when a line of another form could cover the path. |
| F2 | advisory | kgme/session.py:163 | The launcher calls the guard hook's private `_read_path_problem` and `_read_handoff_problem`. A rename would raise an uncaught `AttributeError` and stop the launch. It fails closed, and the report discloses it. | In a later handoff, give both functions public names. |
| F3 | advisory | kgme/session.py:1 | The file is now 416 lines against ADR-015's limit of about 300. The report discloses it. | Through a later handoff, move `read_covered`, `read_opening_problem` and `read_opening` to their own module. |
| F4 | advisory | kgme/session.py:142 | A page created after launch under the freed line has no deny line. The guard refuses it to the file tools, and a test shows that. A program started from Bash is held only by the sandbox and the merge gate. Item 1 asks for this design, and the report states the gap. | Measure in a live cell whether the sandbox stops a Bash-created `docs/*.md`, and record the result in `docs/DEBT.md`. |
| F5 | advisory | kgme/rules_io.py:261 | A role that names topics used to be refused on a broken page and now starts without rules. This follows item 4, but it moves from fail-closed to fail-open for such roles. | None in this diff. Decide at the weekly review whether such a role should refuse when `rules_error` is set. |
| F6 | cosmetic | kgme/checks/stale_rule.py:48 | `pattern_problem` calls `space_problem(pattern)` twice. | Bind the result once. |
| F7 | cosmetic | docs/audit/2026-12-25-rules-page-in-place.md:61 | "How to check it" gives a `-k` selection, not the task's acceptance command. | Use `uv run --frozen pytest -q tests/test_rules_in_place.py tests/test_rules.py tests/test_stale_rule.py`. |
| F8 | advisory | kgme/rules.py:22 | `publish` is held with the `un` and `re` prefixes, but `sign` and `submit` are not held with `un`. So "unsigned" or "unsubmitted" in a rule outside the held topics needs no quote. Item 2 says "their forms", and whether a negation counts is arguable. | Allow an `(un)?` prefix on both, with a test case for each. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **Reviewed patch:** sha256 prefix `d21b669b3b9c815f`, which matches the `.sha` file. I ran no tests, so the red-before and green-after claims and `make check` rest on the report and the review's gate.
- **Opening logic:** I read it against the guard's `exact_entry`, `is_human_path`, `is_never_opened`, `_read_path_problem` and `_read_handoff_problem`. Every doubt path I traced returns no swaps, so the full deny list is carried. The one guard check left out is the ledger's `loose` note, and the report says so.
- **Test coverage:** each bullet under "Tests, red first" has a matching test in the diff.
- **Part 2 is not here:** `docs/rules.md` and handoff acceptance lines 2 and 3 are outside this task. The report says part 2 moved to HANDOFF-0161, but I found that id nowhere else among this workspace's `.md` and `.jsonl` files. Before landing closes HANDOFF-0160, the integration review should confirm that HANDOFF-0161 exists in the main checkout.
- **Newly held topics:** adding `land` and `review` to the held topics affects only `kgme rule set`, not parsing. The page text in AUDIT-0429 therefore still parses without per-rule quotes.
- **Docstrings:** the new functions have none, which I did not count as a finding because `code.comments` (ADR-034) replaced that part of ADR-015.
