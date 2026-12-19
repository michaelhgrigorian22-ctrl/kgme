---
id: HANDOFF-0128
type: handoff
created: 2026-12-13T21:37:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-18T22:52:24-08:00
report: docs/audit/2026-12-14-kgme-commit-follow-ups.md
depends_on: [HANDOFF-0102]
---

# Proposal 0128: the follow-ups the review of `kgme commit` left open

Drafted by the conductor; it stands alone. Each item is an advisory of AUDIT-0340 (PASS, cycle 3) that the arbiter accepted for later, reasoned from the code at head 1fd0a37 and not run.

## Why
- **AUDIT-0340 F7 (first in AUDIT-0338 F7).** Check (e) refuses an ADR only when its committed status is `accepted`, as ADR-030 §2(e) reads. The schema's order is `proposed`, `accepted`, `superseded`, and the constitution says an ADR is never edited once accepted, so a superseded ADR is editable through the gate. None holds that status today (33 files: 32 accepted, 1 proposed).
- **AUDIT-0340 F6 (first in AUDIT-0338 F6).** Two paths lose a landed commit's record. The outcome writer can raise `ValueError` (the ledger refuses a summary lengthened by redaction), leaving an intent with no outcome. And a failure in reading the head or in the push wait gives an `error` outcome with no sha.
- **AUDIT-0340 F10.** Git output is read in text mode, so a lone carriage return in a removed line ends it. A committed line holding one before `diff --git ` puts the scanner in header mode, and that hunk's added lines go unscanned. Only another committer can create that state.
- **AUDIT-0340 F11.** The test file is 364 lines against ADR-015's about 300.

## What
1. **An ADR passes (e) only when every side that exists reads `proposed`,** the rule `check_handoff` already applies to a proposal. A committed ADR with any other status, or with frontmatter that does not parse, is Michou's.
2. **A landed commit is always on the record.** Once `git commit` returns, the outcome is `ok` and carries the sha, or says the sha could not be read. A failed push wait goes into the payload with its reason and `pushed` null.
3. **The outcome writer has a fallback.** When the full outcome is refused, a second is appended with a fixed short summary, the short sha and no payload. If that fails too, the sha goes to stderr and the exit is 2.
4. **(d) holds a named file's committed text to the line-boundary rule of its working text,** so no removed line can be split.
5. **The tests split in two:** pure cases in a new file, fixture cases in the old one, shared helpers in a tools module. Each file ends under 300 lines.

## Tests, red first
- An ADR committed as `superseded`, and one whose committed frontmatter does not parse: an edit to each is `BLOCK` on (e). A proposed ADR still commits.
- The push wait patched to raise after the commit: outcome `ok`, the sha in the payload, exit 0.
- The ledger refusing the first outcome: one intent, one outcome, and it names the sha.
- A file committed by plain git with a lone carriage return before `diff --git `, then edited to drop that line and add a zero-width character in the same hunk: `BLOCK` on (d).

## Outputs
- `kgme/commit.py`, `kgme/commit_io.py`
- `tests/test_commit.py`, `tests/test_commit_pure.py` (new), `tests/committools.py` (new)
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.
3. `kgme commit --check docs/STATUS.md` still prints `PASS`.

## Reversibility
One commit per item; item 5 moves tests only.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Every committed ADR status but `proposed` is refused: narrower than ADR-030 §2(e) reads, which its §4 lets an agent propose | 3 | 0.3 | 0.9 | no, listed |
| The working side follows the same rule: a draft ADR is withdrawn by deleting it | 2 | 0.3 | 0.6 | no, listed |
| Item 4 is the reviewer's first fix; a file committed with such a character is his to repair | 2 | 0.2 | 0.4 | no |

## Needs from Michou
Adoption after HANDOFF-0102 is merged. Strike item 1 to keep (e) as ADR-030 reads. The conductor adds item 1's line to the reader of `kgme commit` after the build.
