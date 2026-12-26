---
id: AUDIT-0487
type: report
status: final
handoff: HANDOFF-0170
author: claude-code
source: inferred
sources: ["HANDOFF-0170", "ADR-034", "kgme/review_run.py", "kgme/review.py", "tests/test_review_open_weight.py"]
tier: 2
created: 2026-12-26T02:49:00-08:00
period: 2026-12-26
---

# HANDOFF-0170: no route lets an open-weight model review

Both items are built. `run_cycle` refuses an open-weight reviewer as its first act, and a family name at the end of a longer word counts.

## The refusal is a return code, not an exception
The instruction asked for the error that callers of `run_cycle` already handle. No caller catches an exception from it; they act on its return code. The guard prints the reason, with `review.NEVER_REVIEWS` in it, and returns 3, the code for a halt.

- **Why not raise:** the crew would end in a traceback, with its intent left open in the ledger.
- **Why not 2, as `kgme review` returns:** a Codex task reads 2 as "again" and would start its builder again without end.

## How each route ends
- **Plan:** stops after one plan, nothing is dispatched.
- **Task:** the loop closes as halted after one builder, with no commit.
- **Integration:** not green, and the throwaway worktree is removed.
- **`kgme loop`:** its builder calls `kgme review`, which already refuses with 2 before the gate.

The reason is printed but is not in the ledger: there the plan and the task say "no cycle recorded". Carrying it over needs a change in `kgme/crew_io.py`, outside the Outputs.

## Routes that start a model without `run_cycle`
- **`kgme review trial`** calls the reviewer itself, so it still takes these models. Unchanged.
- **The arbiters** (`run_arbiters` in `kgme/review_run.py`) start the models of `[models] arbiters`. They rule on findings and give no PASS, but nothing refuses an open-weight name there. Not changed: the handoff names `run_cycle` only.

## Names
The start boundary is gone from the pattern; the end boundary is as it was. A closed model whose name part ends in a family name, such as a made-up `delphi-2`, would now be refused too. The five closed names are tested with and without `nous:`.

## Tests
Red first, 34: the refusal on three units, three names, dry and real (18), the plan (3), the task (3), the integration (3), the joined names (7). The task test first failed on `ps`, which the sandbox denies; with the process list stubbed it was red again without the guard, for the right reason. The closed names and a closed reviewer were green before and after.

Stub names changed in existing tests, no assertion touched:
- `tests/test_checks_wired.py`, `ROUTES`: `nous:z-ai/glm-5.3` is now `nous:acme/frontier-9`.
- `tests/test_nous_route.py`, `test_a_name_that_is_no_model_is_refused_before_anything`: `nous :z-ai/glm-9` and ` nous:glm-9` are now `nous :acme/far-9` and ` nous:far-9`.

## How to check it
`uv run --frozen pytest -q tests/test_review_open_weight.py`
