---
id: HANDOFF-0123
type: handoff
created: 2026-12-11T16:35:00-08:00
from: michou
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: [HANDOFF-0107, HANDOFF-0110, HANDOFF-0118, HANDOFF-0119]
---

# Proposal 0123: the follow-ups the reviews of 0107, 0110, 0118 and 0119 left open

First of two; 0126 (the guard lock-out) is the second and waits for approval. Each item is a finding the arbiter accepted for later. None changes behaviour a user sees.

## Why
- **AUDIT-0293 (0110).** F1: the audit-id allocator swallows any git failure from the worktree listing and drops the worktree floor without a word. F3: the reservation pattern takes four or more digits while the folder scan and the schema take exactly four. F4: two of its tests run git on the real repository.
- **AUDIT-0296 (0118).** F1: `kgme/cli.py` (498 lines) and `kgme/review_run.py` (598) are over the 400 that 0118's acceptance 3 set. F2: the resume rendering stayed in the decisions module, because `kgme/workspace.py` imports it and was not an Output. F4: the resume effects module is 396 lines and holds three jobs.
- **AUDIT-0303 (0119).** F4: the scorer's pure module is 457 lines. F10: it imports `kgme/loop_outputs.py`, which has effects.
- **AUDIT-0304 (0107).** F8: three fixes in the diff lane have no test. F4: the registry reader sits in `kgme/cheap.py` (491 lines).

## What
1. **The allocator tolerates one case only,** a folder that is not a repository. Any other git failure propagates.
2. **One id width, four digits,** in the reservation pattern, the folder scan and the schema.
3. **The allocator's tests run on a git fixture** in a temporary folder.
4. **The arbiter functions leave `kgme/review_run.py` and the review command leaves `kgme/cli.py`,** each for a new module. Both files end under 400 lines.
5. **Resume rendering moves to its own module,** and `kgme/workspace.py` imports it from there. The interrupt path (the five functions AUDIT-0296 F4 names) moves to its own module.
6. **The scorer splits along its seam:** trace, facts and checks stay; replies, reports and agreement move. The two pure names it takes from `kgme/loop_outputs.py` move to `kgme/paths.py`.
7. **Four tests** as AUDIT-0304 F8 lists them.
8. **The registry reader moves to `kgme/toolbox_read.py`.**

## Tests, red first
- A worktree listing that times out makes the reservation raise (item 1).
- One test holds the three widths equal (item 2).
- The allocator's tests pass with the real repository's worktree listing patched to raise (item 3).
- The four tests of item 7.
- Items 4, 5, 6 and 8 move code only: the existing suites pass with imports changed and nothing else.

## Outputs
- `kgme/audit_ids.py`, `kgme/review_io.py`, `kgme/schema.py`, `tests/test_audit_ids.py`
- `kgme/review_run.py`, `kgme/review_arbiter.py` (new), `kgme/cli.py`, `kgme/cli_review.py` (new)
- `kgme/crew_resume.py`, `kgme/crew_resume_text.py` (new), `kgme/crew_resume_io.py`, `kgme/crew_interrupt.py` (new), `kgme/workspace.py`
- `kgme/agent_score.py`, `kgme/agent_score_report.py` (new), `kgme/agent_score_io.py`, `kgme/loop_outputs.py`, `kgme/paths.py`
- `kgme/cheap.py`, `kgme/toolbox_read.py`, `kgme/session.py`, `kgme/diff_lane.py`, `tests/test_model_classes.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. No module named in Outputs is over 400 lines, `kgme/cheap.py` excepted.

## Reversibility
One commit per path. An item reverts as the group of files it touched.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Four digits everywhere, not a wider id | 2 | 0.3 | 0.6 | no, listed |
| `kgme/cheap.py` loses the reader and is not split further here | 2 | 0.3 | 0.6 | no, listed |
| Eight items ride in one handoff, for the planner to split | 1 | 0.2 | 0.2 | no |

## Needs from Michou
Adoption, after the five waiting branches are on `main`. AUDIT-0303 F8 (the scorer's live run) is not in here: the conductor runs it once 0119 has landed.
