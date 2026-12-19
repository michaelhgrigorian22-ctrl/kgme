---
id: HANDOFF-0133
type: handoff
created: 2026-12-14T20:34:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-18T22:51:35-08:00
report: docs/audit/2026-12-14-cap-counts-the-body.md
depends_on: [HANDOFF-0130]
---

# Proposal 0133: a close cannot push a handoff over its cap, and the status rows AUDIT-0377 left open

First of two from the first self-landing; 0134 is the protected half. Drafted by the conductor. It names no protected path, so a green build lands itself.

## Why
- **Lint on `main` went red on 12-14 at 20:28.** Land closed HANDOFF-0130 by adding its two close fields: 3,958 characters became 4,062, over the handoff cap of 4,000, blocking because the file was created on the caps day. Land's check ran before the close. With lint red, the commit, open and land commands all refuse. The fix on the day is a hand trim of that file, Michou's pasted line (keep folder trim-0130).
- **The cap measures the whole file** (the length call in the caps check), frontmatter included. ADR-035 caps prose; the close fields are written by code.
- **AUDIT-0377 F1.** A wait row is cut from the right, so a unit of 22 characters or more loses the end of its command. Every crew ends on a 24-character unit.
- **AUDIT-0377 F6, F7, F8.** A private name imported across modules and one import inside a function; the rename threshold of the skill dating is git's default and unpinned; one effect is not named as one.

## What
1. **The cap counts the body:** the text after the closing frontmatter line. A file without frontmatter counts whole.
2. **A wait row cuts the reason, never the command.**
3. **The rename threshold is a named constant with a test** for a half-similar file added in the commit that deletes another.
4. **F6 and F8** as the audit words them.

## Tests, red first
- A handoff whose body is under the cap and whose whole file is over it: no finding. The same body one character over: the finding.
- A halt row for an integration unit with a 50-character reason ends with its whole command.
- The half-similar case of item 3.
- Each test builds its own tree and settings in a temporary folder.

## Outputs
- `kgme/caps.py`, `kgme/lint.py`, `kgme/vault.py`, `kgme/status.py`, `kgme/status_io.py`
- `tests/test_caps.py`, `tests/test_status.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.

## Reversibility
Revert the merge.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The cap counts the body, not the frontmatter | 3 | 0.4 | 1.2 | his go opens it |
| A half-similar file does not inherit a deleted skill's date | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
His go. Strike item 1 to keep the cap on the whole file; land then needs 0134's lint step before any close.
