---
id: HANDOFF-0122
type: handoff
created: 2026-12-11T11:30:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T06:20:45-08:00
report: docs/audit/2026-12-14-open-and-land.md
depends_on: [HANDOFF-0102]
---

# Proposal 0122: a handoff opens on his word and green work lands itself (applies ADR-035 §2 and §3)

Second of two, after 0121. It changes the approval and merge code, so its own landing waits for `kgme approve`.

## Why
- Five reviewed branches waited seven days in December for Michou's merge. Sixty review audits are uncommitted and thirteen workspaces are open.
- Every adoption, merge, close and audit commit is his paste of a script the conductor writes and tests. The scripts live in scratch and are pruned after a day.
- HANDOFF-0102 gives the conductor a checked commit for its own documents and refuses an adoption move by design.

## What
1. **`kgme handoff open <id> --word "<his words>"`.** Run by the conductor after his go in session. It sets the proposal's `from` and `status`, moves it to the top of `docs/handoff/`, runs lint on that state, commits by pathspec, and writes one ledger event holding his words. On red lint it puts the file back and exits 1.
2. **`kgme land --handoff <id>`** refuses unless all of these hold:
   - the branch head has a PASS on record for that sha, after a green gate;
   - the reviewer's model id is not the builder's;
   - no path in the diff is one ADR-035 §1 names (the guard, the fences, `control/`, `kgme.toml`, `CLAUDE.md`, the charter, an ADR);
   - no file is changed both locally and on the branch.
3. **Then it lands.** It merges without committing, runs `make check`, commits on green and aborts on red. On green it commits the unit's review audits, sets the handoff done with its report, moves it to `done/`, removes the workspace and runs `kgme sync`.
4. **A protected diff** prints the one `kgme approve` line and exits 3.
5. **A crew or a loop that ends on PASS calls `kgme land` itself.**
6. **The fence** lets the conductor run `kgme handoff open` and `kgme land`. `kgme approve` and `kgme merge` stay refused.

Not verified: how `write_code_landing` in `kgme/approve.py` and the checks of HANDOFF-0102 can be reused. The builder reads both first and copies neither.

## Tests, red first
Each in a fixture repository with a fake upstream.
- Green, unprotected: merged, audits committed, handoff in `done/`, workspace gone. A second run says already landed and exits 0.
- Red check: nothing committed, tree clean.
- A diff touching `kgme.toml`: exit 3, nothing merged.
- Reviewer equal to builder, a PASS for another sha, a clashing local file: each refused with its reason.
- `handoff open` with red lint leaves the proposal where it was.

## Outputs
- `kgme/land.py`, `kgme/land_io.py`, `kgme/handoff_open.py`
- `kgme/cli.py`, `kgme/cli_parser.py`, `kgme/crew.py`, `kgme/loop.py`, `kgme/hermes_fence_policy.py`
- `tests/test_land.py`, `tests/test_handoff_open.py`, `tests/test_hermes_fence.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. One real handoff with an unprotected diff goes from his go to `done/` with no paste from him.
3. One diff touching `kgme.toml` stops at the approve line.

## Reversibility
Revert the commit. Merges it made stay; each is one `git revert -m 1`.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The conductor records his go; he no longer commits an adoption himself | 4 | 0.3 | 1.2 | no; listed |
| The protected list is ADR-035 §1's, not the longer critical list of HANDOFF-0108 | 4 | 0.3 | 1.2 | no; listed |
| Landing also removes the workspace | 2 | 0.3 | 0.6 | no; listed |
