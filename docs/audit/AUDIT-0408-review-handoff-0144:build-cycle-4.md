---
id: AUDIT-0408
type: report
status: final
handoff: HANDOFF-0144:build
author: codex
source: inferred
sources: ["HANDOFF-0144:build", "staged diff sha256 1f5845e36582aabdf2d3e341667bc183c604a51a446194593b495cf656f203f9"]
tier: 2
created: 2026-12-23T04:20:28-08:00
period: 2026-12-23
review_cycle: 4
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0144:build, cycle 4

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `1f5845e36582aabdf2d3e341667bc183c604a51a446194593b495cf656f203f9`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | Unchanged by this diff. `read_since` still floors the message at the event the yes answers. | None. |
| F2 | blocking, resolved | kgme/commit.py:199 | Unchanged by this diff, apart from the refusal wording at kgme/commit.py:206, which now names the new condition. | None. |
| F3 | blocking, resolved | kgme/yes.py:78 | Ruling executed. `after_context` returns the text after the last line that equals `[This response was interrupted by a user correction.]` exactly, and nothing when that line is absent. An inline closing line, a different closing line, a closing line with nothing after it and an assistant text that quotes the line are each refused (`context-closing-inline`, `context-other-closing`, `context-closing-last`, `context-closing-quoted`). The old last-line rule is gone. The format itself rests on the conductor's three messages, as the report says. | None. |
| F4 | advisory | kgme/land_io.py:1 | Still open and larger: `kgme/land.py` is 526 lines and `kgme/land_io.py` 579, against ADR-015's roughly 300. `kgme/commit_io.py` is now 322. In the report's Gaps. | A follow-up handoff that names the files to split into. |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Unchanged by this diff. | None. |
| F6 | advisory, resolved | kgme/land.py:23 | Unchanged by this diff. | None. |
| F7 | advisory, resolved | kgme/land_io.py:535 | Unchanged by this diff. | None. |
| F8 | blocking, resolved | kgme/yes.py:85 | Ruling executed. `before_opening` cuts at a context header or notice opening found after the first character, and `his_parts` reads only what is before the cut, also inside a wrapper and between markers. The four named cases are refused, as are `later-notice-after-closing` and `tool-notice-before-markers`. The report's "refused, not invented" sentence now covers only the two assumptions it names, and both do refuse. | None. |
| F9 | blocking, resolved | kgme/land.py:144 | Ruling executed. `standing_blocks` keeps each reviewer's last verdict per diff sha. `read_refusal` returns exit 2 on a BLOCK over the whole diff before any cover is looked at, and gives a blocked part no hashes, so its PASS cannot count. Real BLOCK outcomes are written with `status="ok"` and ` BLOCK sha=` (kgme/review_run.py:284-292), and real intents carry `reviewer=` (kgme/review_run.py:228), so the code reads real ledger lines, not only the fixtures. A BLOCK with no reviewer is keyed by its own event id and never cleared. | None. |
| F10 | blocking, resolved | kgme/commit_io.py:164 | Ruling executed. The yes line carries `at=`, his message's time. `read_answered` accepts only when that is strictly newer than the committer time of the last first-parent commit that touched the ADR. A merge counts at the merge's own time, and a line with no time never counts. Re-running `kgme yes accept` on the old message records the old time again, so it does not get past the floor. | None. |
| F11 | advisory | kgme/commit_io.py:166 | The floor reads the committer date (`%ct`), which whoever makes the commit can set through `GIT_COMMITTER_DATE`, as the new test itself does. An edit committed with a date before his yes would pass on the old yes. It takes a deliberate act, not an accident. | For the weekly review: compare against the ledger time of the `kgme commit` outcome that landed the edit, or refuse when the ADR's last commit has no `kgme commit` outcome on record. |
| F12 | advisory | kgme/land_io.py:185 | When a BLOCK on one part costs the second reviewer its full cover of a protected diff, `kgme land` exits 3 with the "needs two models" line and does not name the BLOCK. The whole-diff and uncovered paths do name it. The landing is still refused. | Append the collected `met` lines to the exit 3 message. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/yes_io.py:85 | Unchanged by this diff. `read_since` still floors the message at the event the yes answers. | None. |
| F2 | blocking, resolved | kgme/commit.py:199 | Unchanged by this diff, apart from the refusal wording at kgme/commit.py:206, which now names the new condition. | None. |
| F3 | blocking, resolved | kgme/yes.py:78 | Ruling executed. `after_context` returns the text after the last line that equals `[This response was interrupted by a user correction.]` exactly, and nothing when that line is absent. An inline closing line, a different closing line, a closing line with nothing after it and an assistant text that quotes the line are each refused (`context-closing-inline`, `context-other-closing`, `context-closing-last`, `context-closing-quoted`). The old last-line rule is gone. The format itself rests on the conductor's three messages, as the report says. | None. |
| F4 | advisory | kgme/land_io.py:1 | Still open and larger: `kgme/land.py` is 526 lines and `kgme/land_io.py` 579, against ADR-015's roughly 300. `kgme/commit_io.py` is now 322. In the report's Gaps. | A follow-up handoff that names the files to split into. |
| F5 | advisory, resolved | kgme/yes_io.py:116 | Unchanged by this diff. | None. |
| F6 | advisory, resolved | kgme/land.py:23 | Unchanged by this diff. | None. |
| F7 | advisory, resolved | kgme/land_io.py:535 | Unchanged by this diff. | None. |
| F8 | blocking, resolved | kgme/yes.py:85 | Ruling executed. `before_opening` cuts at a context header or notice opening found after the first character, and `his_parts` reads only what is before the cut, also inside a wrapper and between markers. The four named cases are refused, as are `later-notice-after-closing` and `tool-notice-before-markers`. The report's "refused, not invented" sentence now covers only the two assumptions it names, and both do refuse. | None. |
| F9 | blocking, resolved | kgme/land.py:144 | Ruling executed. `standing_blocks` keeps each reviewer's last verdict per diff sha. `read_refusal` returns exit 2 on a BLOCK over the whole diff before any cover is looked at, and gives a blocked part no hashes, so its PASS cannot count. Real BLOCK outcomes are written with `status="ok"` and ` BLOCK sha=` (kgme/review_run.py:284-292), and real intents carry `reviewer=` (kgme/review_run.py:228), so the code reads real ledger lines, not only the fixtures. A BLOCK with no reviewer is keyed by its own event id and never cleared. | None. |
| F10 | blocking, resolved | kgme/commit_io.py:164 | Ruling executed. The yes line carries `at=`, his message's time. `read_answered` accepts only when that is strictly newer than the committer time of the last first-parent commit that touched the ADR. A merge counts at the merge's own time, and a line with no time never counts. Re-running `kgme yes accept` on the old message records the old time again, so it does not get past the floor. | None. |
| F11 | advisory | kgme/commit_io.py:166 | The floor reads the committer date (`%ct`), which whoever makes the commit can set through `GIT_COMMITTER_DATE`, as the new test itself does. An edit committed with a date before his yes would pass on the old yes. It takes a deliberate act, not an accident. | For the weekly review: compare against the ledger time of the `kgme commit` outcome that landed the edit, or refuse when the ADR's last commit has no `kgme commit` outcome on record. |
| F12 | advisory | kgme/land_io.py:185 | When a BLOCK on one part costs the second reviewer its full cover of a protected diff, `kgme land` exits 3 with the "needs two models" line and does not name the BLOCK. The whole-diff and uncovered paths do name it. The landing is still refused. | Append the collected `met` lines to the exit 3 message. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `1f5845e36582aabd`, matching the `.sha` file beside it.
- **Nothing was run.** The sandbox is read-only, so every finding is reasoned from the patch and the committed files. The "red first" claims and the acceptance check (`tests/test_yes.py`, `tests/test_land_two.py`, `tests/test_land_undo.py`) are not confirmed by execution.
- **Scope of the diff:** it changes only F3, F8, F9 and F10 and the report lines that describe them, as the builder states.
- **Summary format change:** every caller of `yes.summary_of` in `kgme/` and `tests/` passes the new `at` argument. No other code parses the `message=` part of the summary.
- **F9 fails closed in three ways a cold reader should know:**
  - A reviewer is matched by the case-folded name, not by `same_model`, so a PASS under an alias does not clear a BLOCK.
  - A BLOCK on a diff that was later committed as one part of the branch stays on that part for good. The landing then needs a PASS over a range that spans it, or over the whole diff.
  - A BLOCK with no reviewer on record is cleared only by changing the diff.
- **F10 scope:** the commit floor is taken on the first-parent line of the checkout where `kgme commit` runs. The report words this as "on `main`".
- **Docstrings:** the new functions carry none, which the builder puts on ADR-034. No finding is raised on that.
- **Still pending:** acceptance step 2 (one safety change landed from a chat with no terminal, then undone). It belongs to the integration review and needs the landing.
