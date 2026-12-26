---
id: AUDIT-0421
type: report
status: final
handoff: HANDOFF-0145:gate
author: codex
source: inferred
sources: ["HANDOFF-0145:gate", "staged diff sha256 c8d96874ff3e543e135bdac160193fe2ae8836322a363a2442c11e631d5f5a18"]
tier: 2
created: 2026-12-25T15:22:17-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0145:gate, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `c8d96874ff3e543e135bdac160193fe2ae8836322a363a2442c11e631d5f5a18`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 2, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `kgme/gate.py:221`, `kgme/review_io.py:181` | A documents-only review writes its gate note with `check=documents`, and `kgme review` always asks for the diff scope with no way to ask for a full gate. `land.green_before` (`kgme/land.py:169-183`, not in this diff) discounts any PASS whose gate note carries `check=`, with "no green gate before it". So once the check line is in the `Makefile`, a documents-only PASS cannot be landed by `kgme land`. Dormant until then; read from the code, not run. No test puts a documents gate in front of `land.passes`. | Mark the narrow gate with a token land does not refuse (for example `scope=documents`) and have the trial reuse in `crew_io.run_merge_gate` and `gate.last_seconds` skip it. Or get a ruling to change `land.green_before`, which is outside the Outputs. Either way add a test that a PASS after a documents gate is counted by `land.passes` and not reused by the trial. |
| F2 | advisory | `kgme/crew_io.py:842`, `kgme/crew_io.py:731` | A stop at width 2 or more ends each loop in its own thread. A killed Claude builder closes its loop as `ended`, class blocking, and a Codex task as `halted`, class blocking. The serial path records the same stop as transient "ended by the stop of crew run". Only stand-in builders test this path, as the report says. | Have a stopped loop close as transient, or state in the report what a resume reads after such a stop, and test it with one real `run_loop`. |
| F3 | advisory | `kgme/gate_run.py:159` | Workers start in their own sessions, so a SIGKILL to the gate's group (the kill after `kill_recorded_group`'s 10 s grace, or a `make` killed on timeout) no longer reaches them. Up to six pytest processes can outlive the gate, bounded only by the 1,500 s batch timeout. SIGTERM and SIGINT are handled. | Record the worker groups where quarantine can kill them, or name the limit in the report. |
| F4 | advisory | `kgme/gate.py:225`, `kgme/review_io.py:184` | `last_seconds` takes any gate note without `check=`, red ones included. A gate that dies in ruff after 3 s is recorded as a full gate of 3 s, which pollutes the measurement of item 5 and opens the width limit of item 6. | Count only notes with ` gate green `, or mark a gate that never reached the tests. |
| F5 | advisory | `kgme/crew.py:361`, `kgme/crew_io.py:793` | With `max_gate_seconds` set, one long gate refuses every start, the first task on an idle machine included. The window is 60 minutes and the wait is 30, so the crew always stops, and no new gate can run to replace the measurement. | Let the first task start when nothing of the crew is building, or make the wait default no shorter than the window. |
| F6 | advisory | `kgme/crew_io.py:1020` | The stop after the room wait is written as `transient`. ADR-016 reclassifies a transient whose bound is exhausted as `blocking: exhausted`. | Write the exhausted wait in that class, or record why it stays transient. |
| F7 | advisory | `tests/test_gate_run.py:131` | The hung-test case gives collection and the rerun worker 5 s each. This file is on the slow list and runs beside five other workers at loads of 12 to 21, where a pytest start can exceed 5 s and turn the test red for the wrong reason. | Raise the timeout to about 20 s. The sleep of 600 s still proves the hang. |
| F8 | advisory | `kgme/gate_run.py:37`, `kgme/gate_run.py:314`, `kgme/crew_io.py:1298` | `gate_run.py` holds two concepts, the pytest plugin and the runner, shares a module-level mutable `RECORD` (ADR-015: no global mutable state) and is 314 lines. `crew_io.py` grows by about 140 lines to 1,298. The report names the size gap. | Move the plugin half to its own module in a follow-up that names the file, and list the sizes in `docs/DEBT.md`. |
| F9 | cosmetic | `kgme/gate_run.py:131`, `kgme/crew_io.py:842`, `kgme/crew_io.py:793`, `kgme/gate_run.py:40-93` | Effects without the ADR-015 prefixes: `kill_worker` and `stop_builds` signal processes and write the ledger, and `read_admitted` prints and sleeps up to 30 minutes. The pytest hooks and `supervise` have untyped parameters. | Rename to `run_*` and add the hints. |
| F10 | cosmetic | `docs/audit/2026-12-25-a-shorter-gate.md:44` | "The gain of three to four times seen here" is wider than the table: 1,057/442 is 2.4, 1,315/442 is 3.0, 1,057/334 is 3.2 and 1,315/334 is 3.9. The low end puts the quiet estimate at 4.0 minutes, on the target. | Write "2.4 to 3.9 times" and give the estimate as 2.4 to 4.0 minutes. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `kgme/gate.py:221`, `kgme/review_io.py:181` | A documents-only review writes its gate note with `check=documents`, and `kgme review` always asks for the diff scope with no way to ask for a full gate. `land.green_before` (`kgme/land.py:169-183`, not in this diff) discounts any PASS whose gate note carries `check=`, with "no green gate before it". So once the check line is in the `Makefile`, a documents-only PASS cannot be landed by `kgme land`. Dormant until then; read from the code, not run. No test puts a documents gate in front of `land.passes`. | Mark the narrow gate with a token land does not refuse (for example `scope=documents`) and have the trial reuse in `crew_io.run_merge_gate` and `gate.last_seconds` skip it. Or get a ruling to change `land.green_before`, which is outside the Outputs. Either way add a test that a PASS after a documents gate is counted by `land.passes` and not reused by the trial. |
| F2 | advisory | `kgme/crew_io.py:842`, `kgme/crew_io.py:731` | A stop at width 2 or more ends each loop in its own thread. A killed Claude builder closes its loop as `ended`, class blocking, and a Codex task as `halted`, class blocking. The serial path records the same stop as transient "ended by the stop of crew run". Only stand-in builders test this path, as the report says. | Have a stopped loop close as transient, or state in the report what a resume reads after such a stop, and test it with one real `run_loop`. |
| F3 | advisory | `kgme/gate_run.py:159` | Workers start in their own sessions, so a SIGKILL to the gate's group (the kill after `kill_recorded_group`'s 10 s grace, or a `make` killed on timeout) no longer reaches them. Up to six pytest processes can outlive the gate, bounded only by the 1,500 s batch timeout. SIGTERM and SIGINT are handled. | Record the worker groups where quarantine can kill them, or name the limit in the report. |
| F4 | advisory | `kgme/gate.py:225`, `kgme/review_io.py:184` | `last_seconds` takes any gate note without `check=`, red ones included. A gate that dies in ruff after 3 s is recorded as a full gate of 3 s, which pollutes the measurement of item 5 and opens the width limit of item 6. | Count only notes with ` gate green `, or mark a gate that never reached the tests. |
| F5 | advisory | `kgme/crew.py:361`, `kgme/crew_io.py:793` | With `max_gate_seconds` set, one long gate refuses every start, the first task on an idle machine included. The window is 60 minutes and the wait is 30, so the crew always stops, and no new gate can run to replace the measurement. | Let the first task start when nothing of the crew is building, or make the wait default no shorter than the window. |
| F6 | advisory | `kgme/crew_io.py:1020` | The stop after the room wait is written as `transient`. ADR-016 reclassifies a transient whose bound is exhausted as `blocking: exhausted`. | Write the exhausted wait in that class, or record why it stays transient. |
| F7 | advisory | `tests/test_gate_run.py:131` | The hung-test case gives collection and the rerun worker 5 s each. This file is on the slow list and runs beside five other workers at loads of 12 to 21, where a pytest start can exceed 5 s and turn the test red for the wrong reason. | Raise the timeout to about 20 s. The sleep of 600 s still proves the hang. |
| F8 | advisory | `kgme/gate_run.py:37`, `kgme/gate_run.py:314`, `kgme/crew_io.py:1298` | `gate_run.py` holds two concepts, the pytest plugin and the runner, shares a module-level mutable `RECORD` (ADR-015: no global mutable state) and is 314 lines. `crew_io.py` grows by about 140 lines to 1,298. The report names the size gap. | Move the plugin half to its own module in a follow-up that names the file, and list the sizes in `docs/DEBT.md`. |
| F9 | cosmetic | `kgme/gate_run.py:131`, `kgme/crew_io.py:842`, `kgme/crew_io.py:793`, `kgme/gate_run.py:40-93` | Effects without the ADR-015 prefixes: `kill_worker` and `stop_builds` signal processes and write the ledger, and `read_admitted` prints and sleeps up to 30 minutes. The pytest hooks and `supervise` have untyped parameters. | Rename to `run_*` and add the hints. |
| F10 | cosmetic | `docs/audit/2026-12-25-a-shorter-gate.md:44` | "The gain of three to four times seen here" is wider than the table: 1,057/442 is 2.4, 1,315/442 is 3.0, 1,057/334 is 3.2 and 1,315/334 is 3.9. The low end puts the quiet estimate at 4.0 minutes, on the target. | Write "2.4 to 3.9 times" and give the estimate as 2.4 to 4.0 minutes. |

## Verdict
BLOCK, 1 blocking finding open (F1).

## Notes
- **Reviewed:** sha256 prefix `c8d96874ff3e543e`, matching the `.sha` file. Nothing was run: the sandbox is read-only, so the acceptance check `uv run --frozen pytest -q tests/test_gate_run.py tests/test_width.py` is unverified by me. Both test files are new, so red before holds by construction.
- **Docstrings:** I raised no finding. ADR-034 (accepted) amends ADR-015 and bans comments and docstrings, and the diff adds none beyond bare `# fmt: skip`.
- **ADR-015 otherwise:** no `shell=True`, every subprocess takes an argument list, no TODO, and no new dependency. `kgme/gate.py` is pure and imports only the standard library. The pure room rules sit in `kgme/crew.py` and their effects in `kgme/crew_io.py`.
- **F1 in context:** the diff is safe as staged, because the `Makefile` is untouched and `GATE_SCOPE` is ignored. The defect appears when the conductor puts in the check line. The report says "a gate note with `check=documents` is never reused as a full gate", which is true for the trial, but it does not say `kgme land` refuses the PASS behind it.
- **Checked and found sound:**
  - The trial and `kgme land` both drop `GATE_SCOPE`, so they run the full suite.
  - A worker that dies, hangs, or never reports a test turns the run red, and the retry terminates.
  - The ledger append uses `flock` on its own descriptor per call, so it holds across the build threads.
  - Nothing under `loop.py` installs a signal handler or changes the process environment, so `run_loop` can run off the main thread.
  - The report's table sums and the 165 s figure reconcile.
- **Not fully verified:** whether `DEFAULT_DOCUMENT_TESTS` is complete. A grep of the tests that read the real `docs/` and `memory/` trees found none outside the list, but a test that reaches them through a `kgme` function could be missed. The full check at landing is the backstop.
- **Pending by the conductor's ruling, not findings:** item 1, the quiet-machine timings, and the one to four gates side by side. Item 3 is unbuilt because its trigger is unmeasured. The 128 sandbox failures have not been seen green side by side, which the report states.
