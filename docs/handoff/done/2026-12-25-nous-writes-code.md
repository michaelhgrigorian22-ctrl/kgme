---
id: HANDOFF-0168
type: handoff
created: 2026-12-25T23:55:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-26T01:14:54-08:00
report: docs/audit/2026-12-25-nous-writes-code.md
depends_on: [HANDOFF-0155, HANDOFF-0165]
---

# Proposal 0168: a Nous model writes the code, as text

Takes the place of Part B of HANDOFF-0127. No Hermes worker with tools is needed.

## Why
The first real run of HANDOFF-0165 ended in three seconds with no token used: Ollama answered 402, no credit. The lane counted it as a try, though the model never ran. Michou pays for Nous, which serves DeepSeek and GLM, and opened it for code on 2026-12-25: "we have cheap models put down code and expensive models review". KGME already sends text to Nous models for reviews, with a filter for `memory/` and `logs/`. The same route can carry a building task: the model answers with edits, and KGME applies them. The model holds no tool and touches no file.

## What
1. **`kgme session work --model nous:<id> --handoff <id> --task <task>`** runs a task of the lane through Nous. Everything before the start and after the patch stays as HANDOFF-0165 built it: the refusals, the export, the closed tests, the patch home, the ledger, the table.
2. **What is sent:** the rules of the answer form, the handoff, the task's Outputs that exist, the closed test files, and the output of the failing acceptance command. It goes through the checks a Nous review goes through: the model's class, kept names, Tier 1 paths. A text that is too large is refused, not cut.
3. **What comes back:** edits in one plain form, each with a path, the old text and the new text. The old text must stand exactly once in the file; an empty old text makes a new file. One edit that does not parse, does not match, or names a path the lane refuses, and none is applied. A reply is never run or read as anything but edits.
4. **Rounds.** KGME applies the edits in the export, runs the acceptance command in the sandbox, and on red sends the output or the refusal back. At most four rounds make one try. Two tries, as today.
5. **A model that never answered is not a try.** An API error, no credit, a refused login or a timeout before the first answer is recorded as not started. A run already recorded as red with no token used is not counted either.
6. **The sandbox denies writes to `.git`** in the export and in the workspace, during every acceptance run. Both reviewers of HANDOFF-0165 left this open.

## Tests, red first
- A stubbed model that answers right in round one, and one that is right in round three: green, with the patch staged.
- An edit whose old text stands twice, or not at all, or whose path is closed or outside the Outputs, or climbs out with `..`: nothing is applied, and the next round says why.
- A kept name in the text: nothing is sent.
- A 402 on the first call: not started, and the tries stay as they were. The red run of 2026-12-25 with no token is not counted.
- Four red rounds: one try, red, and nothing left in the workspace.
- An acceptance command that writes to `.git`: refused by the sandbox.
- The Ollama route and `--red` work as they do today.

## Outputs
- `kgme/nous_worker.py`, `kgme/worker_lane.py`, `kgme/cheap.py`, `kgme/session.py`, `kgme/commands/session.py`, `kgme/land.py`
- `tests/test_nous_worker.py`, `tests/test_worker_lane.py`, `tests/test_land_two.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. HANDOFF-0167 is built through it by a Nous model, or the report of that task says why not. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
