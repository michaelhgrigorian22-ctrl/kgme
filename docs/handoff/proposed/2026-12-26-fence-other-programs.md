---
id: HANDOFF-0169
type: handoff
created: 2026-12-26T01:18:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: [HANDOFF-0168]
---

# Proposal 0169: the fence of the Nous route also closes other programs

## Why
AUDIT-0480 F10: the acceptance run on the Nous route is fenced for files and the network, but the sandbox profile starts from allow. Code a model wrote can still ask a program outside the sandbox, the clipboard through `pbpaste` first of all, and its output is sent to Nous. F9: no test runs the form real tasks use, `uv run --frozen pytest` in an export under the closed home. No model runs through the route until both are closed (the conductor, 2026-12-26).

## What
1. **No way to other programs.** In the profile of the Nous route, deny looking up services of other processes, sending Apple events, and opening other applications. Where the interpreter or uv needs a system service, name it in a short allow list in code, each entry shown to be needed by a run that fails without it.
2. **No clipboard.** `pbpaste` in an acceptance command gives nothing.
3. **The real form runs.** `uv run --frozen pytest -q` on a test file, with project discovery, runs in an export under the closed home, and a red test there gives pytest's own output, not an error of uv or of the interpreter.
4. The Ollama route and `--red` stay as they are.

## Tests, red first
- An acceptance command that puts a known text on a private pasteboard or reads the general one: no content comes back. The test never prints what the real clipboard holds, and never changes it.
- `osascript` to another application, and `open`: refused.
- The real form, once green and once red, in an export made by `write_export`.

## Outputs
- `kgme/cheap.py`, `kgme/worker_lane.py`, `kgme/nous_worker.py`
- `tests/test_nous_worker.py`, `tests/test_nous_fence.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. HANDOFF-0167 runs through the route. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
