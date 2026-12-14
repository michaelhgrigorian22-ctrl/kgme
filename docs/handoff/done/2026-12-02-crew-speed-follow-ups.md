---
id: HANDOFF-0118
type: handoff
created: 2026-12-02T23:55:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-03T06:28:44-08:00
report: docs/audit/2026-12-03-crew-speed-follow-ups.md
depends_on: [HANDOFF-0114, HANDOFF-0115, HANDOFF-0116]
---

# Proposal 0118: the follow-ups the crew-speed reviews left open

Drafted by the conductor at the end of the night run of 2026-12-02. Each item is an advisory the reviewer raised and the arbiter accepted for later, or a gap the run hit. None changes behaviour a user sees.

## Why
- **Three advisories were accepted, not fixed.** Each needed a file outside its handoff's Outputs, or was too large to fold into a review cycle.
  - AUDIT-0254 F5: the gate's tree reaches its ledger note through mutable module state (`GATE_TREES` in `kgme/review_io.py`), against ADR-015. HANDOFF-0114 could not pass it directly because `kgme/cli.py` was not one of its files.
  - AUDIT-0258 F7: `kgme/crew_resume.py` is 530 lines and holds four jobs: decisions, rendering, ledger reconciliation and process clean-up. ADR-015's guideline is about 300.
  - AUDIT-0262 F9: `read_power` runs a process inside `kgme/crew_cost.py`, which is otherwise pure.
- **No builder can be given the `Makefile`.** `parse_outputs` drops a top-level name without an extension (`kgme/loop_outputs.py:53`), and `kgme workspace create` refused it. HANDOFF-0117's one-line change to the `check` target had to be made by Michou's hand before any builder could start.

## What
1. **The tree is passed, not stored.** `review_io.run_make_check` returns the tree with its result, `kgme/cli.py` hands it to `review_run.write_gate`, and `GATE_TREES` is deleted. The crew's own gate route does the same.
2. **`kgme/crew_resume.py` is split along its jobs.** The decisions stay pure in `crew_resume.py`. Ledger reconciliation and process clean-up move to an effects module. Rendering moves beside the crew's other text. No behaviour changes, and the 17 tests of `tests/test_crew_resume.py` pass unedited apart from imports.
3. **`read_power` moves to `kgme/crew_io.py`.** `crew_cost.py` keeps the parsing and the arithmetic.
4. **`Makefile` can be an Output.** `parse_outputs` keeps the top-level name `Makefile`. Any other extensionless top-level name is still dropped.

## Tests, red first
- A gate run twice in one process on two trees writes each note with its own tree, with no module state read (item 1).
- `kgme/review_io.py` has no module-level mutable mapping (item 1).
- `crew_cost.py` imports no `subprocess` (item 3).
- `parse_outputs` on a section naming `Makefile` and `LICENSE` returns `Makefile` only (item 4).

## Outputs
- `kgme/cli.py`, `kgme/review_io.py`, `kgme/review_run.py`, `kgme/crew_io.py`
- `kgme/crew_resume.py`, `kgme/crew_resume_io.py` (new), `kgme/crew_cost.py`
- `kgme/loop_outputs.py`
- `tests/test_crew_trial_tree.py`, `tests/test_crew_resume.py`, `tests/test_crew_cost.py`, `tests/test_loop_outputs.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. `kgme workspace create` accepts `Makefile` among a task's Outputs.
3. No module under `kgme/` named in Outputs is over 400 lines except `kgme/crew_io.py`, which this proposal does not shrink.

## Reversibility
Four separate commits, one per item. Each reverts alone.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| `Makefile` by name, not every extensionless top-level file | 2 | 0.3 | 0.6 | no, listed |
| A builder may edit the `Makefile` at all, since it defines the gate | 3 | 0.4 | 1.2 | no, listed |
| `kgme/crew_io.py` (over 1,000 lines) is left for its own handoff | 2 | 0.3 | 0.6 | no, listed |
| The four items ride in one handoff | 1 | 0.2 | 0.2 | no |

## Needs from Michou
Nothing beyond adoption. The second listed decision is the one to look at: if the `Makefile` should stay his alone, item 4 is dropped and the gap is recorded in `docs/DEBT.md` as intended.
