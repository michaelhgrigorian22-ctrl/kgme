---
id: HANDOFF-0165
type: handoff
created: 2026-12-25T21:20:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T23:10:21-08:00
report: docs/audit/2026-12-25-cheap-models-write-code.md
depends_on: [HANDOFF-0158]
---

# Proposal 0165: cheap models write the code, from tests written first

Replaces Part A of HANDOFF-0127, whose class rules are out of date since every Nous model took the class `code` on 2026-12-25. Its Part B, a Nous worker, comes after this one.

## Why
Michou, 2026-12-25: "deep seek and glm should never be reviewing", and "we have cheap models put down code and expensive models review". In the trial that day neither raised a known serious mistake as serious (0 of 5 and 0 of 6). Every builder still runs on Opus. The cheap lane in `kgme/cheap.py` already gives a `code` model a copy with no `memory/` and no `logs/`, and brings the change home as a patch. But it starts from `main`, takes one red command, and knows no handoff.

## What
1. **The lane takes a task.** `kgme session work --model cheap --handoff <id> --task <task>` exports the task's own branch, so tests committed there come along. The prompt is the handoff, the task's Outputs and its acceptance command, which must be red before the start.
2. **The tests come first and are closed to the worker.** A strong model writes and commits them in the workspace. A patch that touches a test the command names is refused whole.
3. **The patch comes home checked.** It is applied in the task's workspace only if every path is in the Outputs and none is under `memory/` or `logs/`, and it is left staged. The acceptance command runs there again.
4. **Safety code stays with a strong builder.** A task whose Outputs hold a path that needs two PASSes is refused to a `code` model.
5. **Two tries, then up.** After two runs that end red, the lane stops and says so. The conductor gives the task to a strong builder, with the last patch and its output.
6. **An open-weight model never reviews.** `kgme review` refuses one as first or second reviewer, whatever `nous_reviewers` holds, and `kgme land` counts no PASS from one. The families are a list in code: deepseek, glm, qwen, kimi, minimax. The trial command still accepts them.
7. **Each run is measured:** model, tries, seconds, tokens where the provider gives them, green or not, and later the review's verdict. `kgme session work --table` prints it.

## Tests, red first
- The export holds a file that is only on the task's branch, and nothing under `memory/notes` or `logs/`.
- An acceptance command that is already green: nothing starts.
- A patch with one path outside the Outputs, or one closed test: nothing is applied.
- Outputs with `kgme/land.py`: refused, and the stub never starts.
- Two red runs: stopped, with both recorded.
- `nous:deepseek/...` and `nous:z-ai/...` as reviewer: refused before any send, also when listed. A PASS of theirs in the ledger: `kgme land` refuses it.
- `--red` alone works as it does today.

## Outputs
- `kgme/cheap.py`, `kgme/worker_lane.py`, `kgme/session.py`, `kgme/commands/session.py`
- `kgme/review.py`, `kgme/commands/review.py`, `kgme/land.py`
- `tests/test_worker_lane.py`, `tests/test_land_two.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. One small real task is built by the cheap model and passes a strong review, or the report says why not. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
