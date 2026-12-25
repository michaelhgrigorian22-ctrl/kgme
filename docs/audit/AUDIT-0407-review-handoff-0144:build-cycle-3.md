---
id: AUDIT-0407
type: report
status: final
handoff: HANDOFF-0144:build
author: codex
source: inferred
sources: ["HANDOFF-0144:build", "staged diff sha256 a7a6437e23804aae72df5cb6ae57f483866173db7e735b3d2ba4f5c6aaaf01b4"]
tier: 2
created: 2026-12-23T03:50:56-08:00
period: 2026-12-23
review_cycle: 3
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0144:build, cycle 3

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `a7a6437e23804aae72df5cb6ae57f483866173db7e735b3d2ba4f5c6aaaf01b4`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | Unchanged from cycle 2. `read_since` floors the message at the last event the yes answers, and the approval line must be newer than the same event (kgme/land_io.py:177, kgme/land_undo.py:48). | None. |
| F2 | blocking, resolved | kgme/commit.py:199 | An acceptance must start from an ADR committed as proposed and change its status line alone (`accepted_text`, `Entry.status_only` at kgme/commit_io.py:102). A new file already accepted, or an edited body, is refused before the yes is looked at. For `land`, the yes must be newer than every PASS in the cover and than the handoff's last PASS or undo (kgme/land_io.py:177), and the message behind it newer than the same event (`land.asks`, kgme/land.py:387). The three named tests state this. | None. |
| F3 | blocking, resolved | kgme/yes.py:75 | `after_context` now returns only the last non-blank line, and only when the block has more than one. The assistant's paragraph joined by one line break no longer counts (`context-joined`, `context-bracket`, `context-inline`, `context-alone`). The one remaining assumption, a wrapper holding no words of his, is stated accurately under Not verified. | Look at one real message before acceptance step 2 relies on a yes from this wrapper, as the report says. |
| F4 | advisory | kgme/land_io.py:1 | Unchanged and larger: `kgme/land.py` is 496 lines and `kgme/land_io.py` 567, against ADR-015's roughly 300. `commit.py` (309), `commit_io.py` (314), `review.py` (334) and `cli_parser.py` (337) are just over. In the report's Gaps. | A follow-up handoff that names the files to split into (the sheet and limit code out of `land.py`, with an io twin). |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Unchanged from cycle 2. Every non-approval exit goes through `refuse`, and no refusal carries the quote. | None. |
| F6 | advisory, resolved | kgme/land.py:23 | `kgme/review.py` is in `PROTECTED_FILES`, and `test_the_protected_set` names it. | None. |
| F7 | advisory, resolved | kgme/land_io.py:524 | `kgme land` refuses an undone head and names the route, which the sheet's Undo section also carries (`land.RELAND`). `test_an_undone_head_is_not_called_landed` states it. New commits on top of an undone branch are in the report's Gaps. | None. |
| F8 | advisory | kgme/yes.py:84 | Generated blocks are recognised only at the start of a message (`startswith(CONTEXT)`, `startswith(NOTICES)`). If Hermes ever stores his words first and a context block or notice after them, the whole text counts as his. This fails open, while the report says a wrong format assumption only refuses a real yes. Not known to occur; the Hermes source is outside the sandbox. | When `CONTEXT` or a notice opening appears after the start, count only the text before it; add one refused case. Correct the report's sentence. |
| F9 | advisory | kgme/review.py:275 | `--second` makes "PASS, then BLOCK on the same diff" reachable. `land.passes` reads PASSes only, so an unprotected diff still lands on the first PASS while the second review's blocking finding is open. So does a protected one with two PASSes and a third reviewer's BLOCK. Reasoned from the code, not run. | For the weekly review: have `kgme land` refuse a diff whose latest cycle on that sha blocks, or refuse `--second` on an unprotected diff. |
| F10 | advisory | kgme/commit_io.py:169 | A yes to `accept` has no floor like the one `land` and `undo` got. A proposed ADR can be edited and recommitted as proposed after his yes, then accepted on that older yes with a status-only commit. Inside the letter of What 7. | For the weekly review: require the `accept` yes to be newer than the last commit that touched the ADR. |

## Verdict

PASS

## Reviewer text

Review is done; I was checking the cycle-2 dispositions against the patch and the committed files before writing the table below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | Unchanged from cycle 2. `read_since` floors the message at the last event the yes answers, and the approval line must be newer than the same event (kgme/land_io.py:177, kgme/land_undo.py:48). | None. |
| F2 | blocking, resolved | kgme/commit.py:199 | An acceptance must start from an ADR committed as proposed and change its status line alone (`accepted_text`, `Entry.status_only` at kgme/commit_io.py:102). A new file already accepted, or an edited body, is refused before the yes is looked at. For `land`, the yes must be newer than every PASS in the cover and than the handoff's last PASS or undo (kgme/land_io.py:177), and the message behind it newer than the same event (`land.asks`, kgme/land.py:387). The three named tests state this. | None. |
| F3 | blocking, resolved | kgme/yes.py:75 | `after_context` now returns only the last non-blank line, and only when the block has more than one. The assistant's paragraph joined by one line break no longer counts (`context-joined`, `context-bracket`, `context-inline`, `context-alone`). The one remaining assumption, a wrapper holding no words of his, is stated accurately under Not verified. | Look at one real message before acceptance step 2 relies on a yes from this wrapper, as the report says. |
| F4 | advisory | kgme/land_io.py:1 | Unchanged and larger: `kgme/land.py` is 496 lines and `kgme/land_io.py` 567, against ADR-015's roughly 300. `commit.py` (309), `commit_io.py` (314), `review.py` (334) and `cli_parser.py` (337) are just over. In the report's Gaps. | A follow-up handoff that names the files to split into (the sheet and limit code out of `land.py`, with an io twin). |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Unchanged from cycle 2. Every non-approval exit goes through `refuse`, and no refusal carries the quote. | None. |
| F6 | advisory, resolved | kgme/land.py:23 | `kgme/review.py` is in `PROTECTED_FILES`, and `test_the_protected_set` names it. | None. |
| F7 | advisory, resolved | kgme/land_io.py:524 | `kgme land` refuses an undone head and names the route, which the sheet's Undo section also carries (`land.RELAND`). `test_an_undone_head_is_not_called_landed` states it. New commits on top of an undone branch are in the report's Gaps. | None. |
| F8 | advisory | kgme/yes.py:84 | Generated blocks are recognised only at the start of a message (`startswith(CONTEXT)`, `startswith(NOTICES)`). If Hermes ever stores his words first and a context block or notice after them, the whole text counts as his. This fails open, while the report says a wrong format assumption only refuses a real yes. Not known to occur; the Hermes source is outside the sandbox. | When `CONTEXT` or a notice opening appears after the start, count only the text before it; add one refused case. Correct the report's sentence. |
| F9 | advisory | kgme/review.py:275 | `--second` makes "PASS, then BLOCK on the same diff" reachable. `land.passes` reads PASSes only, so an unprotected diff still lands on the first PASS while the second review's blocking finding is open. So does a protected one with two PASSes and a third reviewer's BLOCK. Reasoned from the code, not run. | For the weekly review: have `kgme land` refuse a diff whose latest cycle on that sha blocks, or refuse `--second` on an unprotected diff. |
| F10 | advisory | kgme/commit_io.py:169 | A yes to `accept` has no floor like the one `land` and `undo` got. A proposed ADR can be edited and recommitted as proposed after his yes, then accepted on that older yes with a status-only commit. Inside the letter of What 7. | For the weekly review: require the `accept` yes to be newer than the last commit that touched the ADR. |

## Verdict
PASS

## Notes
- **What I reviewed:** `logs/scratch/review-handoff-0144-build.patch`, stated sha256 prefix a7a6437e23804aae. I did not recompute the hash or run any test; the sandbox is read-only. Every judgement here is from reading the patch and the committed files.
- **Docstrings:** the three new modules open with imports, as do `land.py` and `commit.py`. ADR-034 withdrew ADR-015's docstring clauses, so this is not a finding.
- **Acceptance coverage:** each of the handoff's seven "Tests, red first" lines has a test in the diff. Acceptance step 1 (`make check`) is the integration review's measure. Step 2 is live evidence, pending the landing, and the report says so.
- **Not verifiable here:** which `sessions.source` values Hermes writes. `HIS_SOURCES` trusts `local`, `gui` and `telegram`. If a one-shot Hermes run started from a builder's shell is stored as `local` with role `user`, its prompt would count as his words. Check this against the real database with the F3 look.
- **Behaviour change:** `kgme land` and `kgme land undo` now refuse to run from any copy of the code but the main checkout's (`read_foreign_rules`). The automatic landing after a crew (kgme/cli.py:492) therefore works only when the crew itself runs from main's copy.
- **Undo scope:** the newest-first order applies only to landings recorded by `kgme land`. Safety code that reached `main` by `kgme approve` or by hand is caught only when the revert conflicts.
