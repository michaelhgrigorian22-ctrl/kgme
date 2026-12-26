---
id: HANDOFF-0170
type: handoff
created: 2026-12-26T02:32:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-26T03:02:41-08:00
report: docs/audit/2026-12-26-no-open-weight-review.md
depends_on: [HANDOFF-0165]
---

# Proposal 0170: no route lets an open-weight model review

## Why
Michou, 2026-12-25: "deep seek and glm should never be reviewing". HANDOFF-0165 holds that in `kgme review` and in `kgme land`. A crew starts its plan, task and integration reviews without `kgme review`, so an open-weight model named there would still run, though `kgme land` counts no PASS from it. The names are also matched as whole words, so `codellama` and `deephermes` pass.

## What
1. **`run_cycle` in `kgme/review_run.py` refuses an open-weight reviewer** before it sends, writes a cycle or starts a process, with the same reason as `kgme review`. Every route goes through it. `kgme review trial` still takes these models.
2. **Joined names count.** A family's name at the end of a name part counts too, as in `codellama` and `deephermes`. The Claude names, `openai/gpt-6.3-astra` and `gpt-5.6-sol` are never caught.

## Tests, red first
- `run_cycle` with a DeepSeek name, on the plan, task and integration units: refused, the stub reviewer never starts, and no cycle is in the ledger.
- `codellama`, `deephermes` and `nous:nousresearch/deephermes-4`: open-weight. The five closed names above: not.

## Outputs
- `kgme/review_run.py`, `kgme/review.py`
- `tests/test_review_open_weight.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
