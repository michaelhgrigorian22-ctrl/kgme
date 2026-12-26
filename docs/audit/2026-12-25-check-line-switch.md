---
id: AUDIT-0431
type: report
status: final
handoff: HANDOFF-0157
author: claude-code
source: inferred
sources: ["HANDOFF-0157", "HANDOFF-0145", "AUDIT-0410", "AUDIT-0425", "ADR-016", "ADR-034", "Makefile", "kgme/gate.py", "kgme/gate_run.py", "kgme/review_io.py", "tests/test_gate_run.py", "tests/test_smoke.py", "tests/test_check_leaves_design.py", "tests/test_hook_error_check.py"]
tier: 2
created: 2026-12-25T17:30:00-08:00
period: 2026-12-25
---

# HANDOFF-0157: `make check` uses the parallel runner

**`make check` now runs its tests side by side, and collects the same 2,371 tests as before.** One line of the `Makefile` changed. Run 1 of the three that acceptance asks for is green, in 534 seconds. **Runs 2 and 3 are pending: they are the conductor's,** and their result is read in the ledger, in the gate notes of `HANDOFF-0157:line`. This report is final for the change, not for those two runs.

## The line
Old, kept here so that going back is one edit (and the matching one to `CHECK_LINE` in `tests/test_smoke.py`):

```
	uv run pytest -q tests -m "not agents" --ignore-glob="tests/test_design_*.py"
```

New, as AUDIT-0410 gives it:

```
	uv run python -P -m kgme.gate_run $(if $(GATE_SCOPE),--scope $(GATE_SCOPE)) -- pytest -q tests -m "not agents" --ignore-glob="tests/test_design_*.py"
```

| Line | Tests collected on this tree |
|---|---|
| Old | 2,371 (51 more deselected as `agents`) |
| New, no scope | 2,371 |
| New, `GATE_SCOPE=diff` | 2,371 |

Both counts include the 7 tests this build added. The new line's count was taken by calling the runner's own collection step with the arguments `make` prints.

## Tests added
- **`tests/test_smoke.py`** pins the test line of `check` character for character, and that there is only one.
- **`tests/test_gate_run.py`** closes AUDIT-0425 F11. It asks `make -n check` for the line, with and without a scope, and gives those arguments to `gate_run.main`:
  - they reach pytest exactly as the old line gave them;
  - on a small fixture suite the result is 0 when all pass and 1 when one fails, the same as serial pytest;
  - an `agents` test and a `test_design_*` file are left out.

All 7 were red on the old line first.

**The brief said a smoke test already pinned the arguments of `make check`. There was none in `tests/test_smoke.py`,** so the pin there is new. Two other tests touch the subject, and both pass unchanged: `tests/test_check_leaves_design.py` looks for the design exclusion in the line, and `tests/test_hook_error_check.py` pins how a review calls `make check`.

## Gates
| Run | By | Result | Seconds | Load |
|---|---|---|---|---|
| 1 | the gate of the review AUDIT-0435, 2026-12-25 17:23, outside the sandbox | green, every test side by side | 534, the whole `make check` | about 6 to 9 over one minute, four other builders running |
| 2 | the conductor | pending | pending | pending |
| 3 | the conductor | pending | pending | pending |

The old line, the same afternoon, for comparison:

| Beside it | Seconds |
|---|---|
| Nothing else running | 973 |
| Other work | 1,027 to 1,399 |

- **Source:** the gate notes in the ledger, as the conductor gave them to the builder, with the load. The builder's level cannot read the main checkout's ledger, so the builder did not check them there.
- **Runs 2 and 3 are the conductor's.** Their result is read in the gate notes of `HANDOFF-0157:line` in the ledger, not here.
- **After run 1, one test and one helper name in `tests/test_gate_run.py` changed, and this report,** to answer AUDIT-0435. The `Makefile` and the runner did not. The gate of the review that follows runs on the final tree and leaves its own note in the same place.

## The alone list
Unchanged. No test has been seen to fail only side by side so far.

## How to check it
`uv run pytest -q tests/test_smoke.py tests/test_gate_run.py`, then `make check`.
