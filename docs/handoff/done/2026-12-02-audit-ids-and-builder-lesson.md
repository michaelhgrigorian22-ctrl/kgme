---
id: HANDOFF-0110
type: handoff
created: 2026-12-02T00:40:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-03T05:52:24-08:00
report: docs/audit/2026-12-03-audit-id-allocator.md
depends_on: []
---

# Proposal 0110: One allocator for AUDIT ids, and the builder's first lesson

## Why
- **Audit ids collide.** `kgme review` takes one more than the highest id in the main checkout's audit folder (`kgme/review_run.py:255-257`, `kgme/review_io.py:201-208`). A builder reads "the next free AUDIT id" from its own worktree. Neither sees the other. Live twice: AUDIT-0176 (`docs/DEBT.md`, Engine) and AUDIT-0210 on 2026-12-01 (`docs/STATUS.md`, item 1). The conductor now reserves ids by hand from AUDIT-0240.
- **Lint catches it only after the fact.** `unique-id` is blocking across one tree (`kgme/lint.py:139-146`), so it fires once both files share a checkout, at the merge.
- **Builders stop on a first refusal.** Both HANDOFF-0105 sessions did, without running the review command on their first line. The ledger outcome of 2026-12-01T00:17:57-08:00 reads "the session ended without a final PASS on a green gate". `skills/kgme-builder/lessons.md` is 0 bytes, and the skill never names it.

## What
1. **One allocator, a ledger reservation.** A new module reserves an id as one `note` event (`job: audit`, `key: audit-id:AUDIT-NNNN`) in the main checkout's ledger. Next id = 1 + the highest of three sources: reservations in the ledger, ids in the main checkout's audit folder, ids in every worktree's `docs/audit/` (`read_worktrees`, `kgme/workspace.py:153-166`).
2. **Atomic by an outer lock.** `ledger.append` locks one write only (`kgme/ledger.py:134-151`), so read-then-append can race. The allocator holds `flock` on `logs/scratch/audit-id.lock` in the main checkout across the read and the append.
3. **`kgme review` uses it.** `run_cycle` calls the allocator where it calls `read_next_audit_number` today. That function stays only as the folder scan the allocator reads.
4. **A builder uses it.** New subaction beside `rule` and `override` (`kgme/cli_parser.py:127-134`), printing the id alone:
   `uv run --frozen --project <main checkout> kgme review audit-id`
   It already matches the loose rule and the sandbox exclusion `kgme review *`, which `session_logic.render` fills from the template (`kgme/session_logic.py:41-77`). So no function and no template changes, and a session started before this lands can run it.
5. **Rejected: scan only.** Two scans at once read the same highest id, and an id handed out before its file exists is invisible. The scan stays as a floor only: it covers workspaces made before this change and the hand-reserved ids.
6. **Failure modes.**
   - Two at once: the lock serialises them.
   - A holder dies: the kernel drops the lock.
   - A reserved id never used: a gap. Lint checks uniqueness, not sequence.
   - `kgme clean scratch` removes the lock file: it is made again.
   - `--test-streams`: the test ledger and test scratch (`kgme/review_io.py:55-58`).
7. **No new lint rule.** `unique-id` already fails a duplicate anywhere under `docs/audit/`. A test pins that for two reports.
8. **The lesson.** `skills/kgme-builder/lessons.md` becomes exactly:
   ```
   # lessons: kgme-builder
   - **A refusal is a correction, not a stop.** Read it, rerun the command in the exact form your first line gives, and continue: the level matches those forms and no other.
   - **The review command on your first line is the route.** A session that ends without running it is an error, whatever it built.
   ```
9. **The skill.** `skills/kgme-builder/SKILL.md` gains "See `lessons.md` beside this file, and keep it short." and one sentence in step 2: a report takes its id from the command in item 4, never from a scan.
10. **Who writes it.** `skills/` is not in `kgme.toml [hooks] human_paths`, so a builder writes both files as Outputs. The conductor writes only under `docs/`.

## Tests, red first
In the new test file, with streams under `tmp_path`:
- **Pure next:** the highest of the three sources plus one. Empty sources give 1.
- **Reservation:** one call appends one note with the key above. A second call gives the next id with no audit file written.
- **Two writers:** eight processes, 25 reservations each, give 200 distinct, contiguous ids (modelled on `tests/test_ledger_concurrency.py`).
- **Worktree floor:** a fixture worktree holds a report with id AUDIT-0240. The next id from the main checkout is AUDIT-0241.
- **Review:** a cycle's audit carries a reserved id. An id reserved between two cycles is skipped, not reused.
- **Command:** `kgme review audit-id` prints `AUDIT-NNNN` alone, exit 0, from the main checkout and from a fixture workspace.
- **Level:** the rendered loose settings allow that exact command and exclude it from the sandbox.
- **Lint pin:** two files under `docs/audit/` with one AUDIT id give one blocking `unique-id`.
- **Skill:** the lessons file is not empty, and the skill names it and the command.

## Outputs
- `kgme/audit_ids.py`, `kgme/review_run.py`, `kgme/review_io.py`, `kgme/cli.py`, `kgme/cli_parser.py`.
- `tests/test_audit_ids.py`.
- `skills/kgme-builder/lessons.md`, `skills/kgme-builder/SKILL.md`.
- One report under `docs/audit/`, its id from `kgme review audit-id`. It carries the two diffs below.

## Michou's part
- Apply the report's diff to `docs/readers/review-loop.md`: The cycle and The crew name the allocator and the builder's command.
- Apply the report's diff to `docs/DEBT.md`: remove the Engine line on review audit ids, citing the commit.
- Run `kgme skills install` if a skill is installed as a copy.

## Acceptance test
1. `make check` passes.
2. `kgme review audit-id` run twice in the main checkout prints two consecutive ids above AUDIT-0240, and the ledger holds two `audit-id:` notes.
3. A loose builder in a workspace runs the command in item 4 and is not refused.
4. The next `kgme review` writes an audit with an id above both.

## Reversibility
Revert the commit. Reservation notes stay in the ledger and are ignored. Ids already issued stay valid. No configuration changes.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Ledger reservation with a worktree floor, not scan only | 3 | 0.2 | 0.6 | no; listed |
| `kgme review audit-id`, not a new `kgme audit next` that needs a template diff in `control/` | 2 | 0.3 | 0.6 | no; listed |
| No "id was never reserved" lint rule; `unique-id` is enough | 2 | 0.3 | 0.6 | no; listed |
| The lesson's wording | 2 | 0.3 | 0.6 | no; listed |
| The lock file lives in the main checkout's scratch | 1 | 0.1 | 0.1 | no |

## Needs from Michou
- Adopt: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
- Order: this and HANDOFF-0102 both change `kgme/cli.py` and `kgme/cli_parser.py`. Build one after the other.
- Seen, not fixed here: the same `kgme review *` rule lets a loose builder run `kgme review override` (`kgme/cli.py:180-182`).
