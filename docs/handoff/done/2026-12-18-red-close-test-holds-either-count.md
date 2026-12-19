---
id: HANDOFF-0141
type: handoff
created: 2026-12-18T23:22:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-18T23:38:26-08:00
report: docs/audit/2026-12-18-red-close-test-holds-either-count.md
depends_on: []
---

# Proposal 0141: the land test of a red close holds whichever way the cap counts

Drafted by the conductor on 12-18 after the landing of HANDOFF-0133 stopped. It names one test file and no protected path, so a green build lands itself.

## Why
- **The landing of HANDOFF-0133 was red on the merged tree at 23:04 on 12-18,** one test of 1,600: the red-close test in `tests/test_land.py`, which arrived with HANDOFF-0134 the same evening. The ledger's land outcome reads "not landed", and main was left untouched.
- **The two builds contradict each other.** The test makes a close turn lint red by letting the close's two added frontmatter fields push the handoff over its cap. HANDOFF-0133 makes the cap count the body only, so those fields can no longer breach it, and the close succeeds where the test expects a refusal. Each branch was green alone.

## What
1. **The red-close test makes lint fail at the close by a route that does not depend on how the cap counts.** It still asserts everything it asserts today after the refusal: the merge kept, the handoff open and tracked, nothing staged, and a second landing that closes.
2. **The test passes on main as it is tonight, and with the cap counting the body only.** The builder shows the second by running that one test with the body-only count patched in, and says in the report how.

## Tests, red first
The test is green on main today and red only on the merged tree, so red first is shown with the patched count of item 2.

## Outputs
- `tests/test_land.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The landing of HANDOFF-0133 passes its check on the merged tree. The conductor runs it after this lands.

## Reversibility
Revert the one commit.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The fix goes in the test, not in the cap | 2 | 0.2 | 0.4 | no |

## Needs from Michou
Nothing. It is opened on his words of 12-18: "Just finish everything on deck for KGME."
