---
id: HANDOFF-0134
type: handoff
created: 2026-12-14T20:36:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-15T01:05:41-08:00
report: docs/audit/2026-12-14-land-follow-ups-live.md
depends_on: [HANDOFF-0122]
---

# Proposal 0134: what the first live landing showed in the land code

Second of two from the first self-landing, after 0133. Drafted by the conductor. It edits the land modules, so its own landing stops at the approve line. Build it with proposal 0131 in one workspace, for one approval.

## Why
All read in the ledger under job land:HANDOFF-0130 on 12-14.
- **The close met a held index.** The merge commit was made at 20:27:38 and the close failed in the same second: the outcome reads filing failed on the index lock, status error. The likely holder is the post-commit hook of that merge commit; not verified. A second land call at 20:28:56 finished it.
- **The close is not linted.** Land ran its check on the merged tree, then added two fields to the handoff and committed. That file went over its cap and lint on `main` was red and pushed (proposal 0133).
- **The report field names a review.** Land wrote the PASS audit AUDIT-0377 as the report of HANDOFF-0130. The builder's report is AUDIT-0375, in the same merge.

## What
1. **The close waits for the index:** it retries on a held index lock for a bounded time before it reports a failure.
2. **The close is linted before it is committed.** On red, land puts the handoff back where it was, keeps the merge, says which finding, and exits non-zero. A second run closes once lint is green.
3. **The report field names the handoff's own report** when the landed diff adds one audit whose frontmatter names the handoff; otherwise the PASS audit, as now.

## Tests, red first
Each in a fixture repository with a fake upstream.
- A hook that holds the index for two seconds after the merge commit: one land call ends ok.
- A close that would turn lint red: the handoff stays open at the top, the merge stays, exit non-zero; green lint and a second call close it.
- A diff that adds its own report: the done handoff names it.

## Outputs
- `kgme/land.py`, `kgme/land_io.py`, `tests/test_land.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The next real landing closes in one call.

## Reversibility
Revert the commit.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A red close keeps the merge and leaves the handoff open | 3 | 0.3 | 0.9 | no, listed |
| The report field prefers the builder's report | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
His go, and his approval at the landing.
