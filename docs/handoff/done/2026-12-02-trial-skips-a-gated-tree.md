---
id: HANDOFF-0114
type: handoff
created: 2026-12-02T19:50:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-02T21:43:19-08:00
report: docs/audit/2026-12-02-trial-skips-a-gated-tree.md
depends_on: [HANDOFF-0113]
---

# Proposal 0114: the merge trial does not check a tree its gate just passed

Drafted by the conductor on Michou's word of 2026-12-02. Second of five: 0113, 0114, 0115, 0112, 0116.

## Why
- **With one task at a time, the trial repeats the gate.** A task's branch is made from the integration head (`kgme/workspace.py:152`), and with `[crew] parallel = 1` that head does not move while the task builds. So the trial's merge (`kgme/crew_io.py:411`) should produce the tree the task's last gate ran on. In the 14:58 crew the gate was green at 15:30:59 and the trial ran `make check` again from 15:32 to 15:44, twelve minutes.
- **That repeat is where the task was lost.** The second run drew at 30 frames a second, one comparison failed by 0.4 ms, and a task with a PASS was quarantined (proposal 0112, second addendum).
- **The match is assumed, not checked.** The gate runs in the workspace's working tree; the trial runs in a clean clone of the commit. Nothing today records what tree a gate ran on, so nothing can show the two are the same. The conductor has not compared them.
- **The refusal says nothing.** The trial captures `make check`'s output and drops it (`kgme/crew_io.py:440`). The crew printed "make check is red on the merge result" and the cause had to be read out of pytest's temporary folder.

## What
1. **A gate records the tree it ran on.** The `gate:` note gains `tree=<hash>`: the git tree of the workspace's tracked and untracked, non-ignored files at the moment the gate starts, written through a temporary index so the real index is untouched.
2. **The merge gate compares before it runs.** When the trial merge's tree equals the tree of a green gate on that task's unit, and that gate ran the check the trial would run (`check=`, from 0113), the trial skips `make check`. It still runs the task's acceptance command in the clean clone, which is seconds. The gate line reads `trial <sha>: tree <hash> green at gate N, make check not repeated`.
3. **Any difference runs the trial whole, as today.** A moved base (`parallel` above 1), a file changed after the gate, a gate that ran a narrower check: the trees or the checks differ and nothing is skipped.
4. **A red trial keeps its output.** The last 4,000 characters go to `logs/scratch/crew/<run>/trial-<task>.txt`, and the refusal names the failing tests the way a red gate does (`review.gate_failures`).
5. **What is no longer checked per task, stated:** that the committed tree passes in a clean clone with a fresh environment. The integration gate still checks exactly that, once, on the whole (`kgme/crew_io.py:889`).

## Tests, red first
- A gate writes `tree=` and the hash matches `git rev-parse <commit>^{tree}` after the task's commit, on a toy repository.
- Equal trees and equal checks: the trial runs no `make check` and runs the acceptance command.
- A file edited after the gate: the trial runs `make check`.
- A gate with `check=task` and a trial that needs `check=full`: the trial runs `make check`.
- A red trial writes its output file and the refusal names the failing test.

## Outputs
- `kgme/review_io.py`, `kgme/review_run.py`, `kgme/review.py`
- `kgme/crew_io.py`
- `tests/test_crew_trial_tree.py` (new)
- one report under `docs/audit/`

## Michou's part (diffs pending, his paths)
- `docs/readers/review-loop.md`: the merge gate's paragraph gains the comparison and what it leaves to the integration gate.

## Acceptance test
1. A crew task at `parallel = 1` integrates with "make check not repeated" on its gate line.
2. The crew's integration gate still runs `make check`.
3. `make check` passes.

## Reversibility
One comparison in `run_merge_gate`. Removing it restores a full trial for every task.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The clean-clone check moves from every task to the integration gate | 3 | 0.4 | 1.2 | no, listed |
| The per-task trial needs the task check, not the full one, once 0113 has landed | 3 | 0.4 | 1.2 | no, listed |
| The tree is hashed through a temporary index, not by committing early | 2 | 0.2 | 0.4 | no |
| The trial's output file moves here from proposal 0112's second addendum | 1 | 0.2 | 0.2 | no |

## Needs from Michou
Nothing beyond adoption. The two listed decisions are for the approval screen.
