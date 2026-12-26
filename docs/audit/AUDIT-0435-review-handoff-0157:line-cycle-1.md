---
id: AUDIT-0435
type: report
status: final
handoff: HANDOFF-0157:line
author: codex
source: inferred
sources: ["HANDOFF-0157:line", "staged diff sha256 d6264b4a59000a394f5bb71b2ecb2410f37dacd956dd92572bf255b6f3f694d4"]
tier: 2
created: 2026-12-25T17:24:41-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0157:line, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `d6264b4a59000a394f5bb71b2ecb2410f37dacd956dd92572bf255b6f3f694d4`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | Makefile:11 | The one production edit of this task is in the working tree and not in the staged patch. A gate run on the working tree is green, but a commit of the index alone would land `tests/test_smoke.py` and `tests/test_gate_run.py` without the line they pin, and 7 tests would be red on `main`. | Before the commit, whoever lands it stages `Makefile` and confirms it is in `git diff --cached --stat`. |
| F2 | advisory | docs/audit/2026-12-25-check-line-switch.md:10 | The report is `status: final` while its Gates table has two rows "pending" and run 1's load "not kept". Acceptance item 2 (each time quoted with its load) cannot be met by this text as it stands. | The conductor fills in runs 2 and 3 after running them, and takes run 1's seconds from the `gate:HANDOFF-0157:line:1` note. It either accepts run 1 without a load or reruns it where the `kgme gate: scope=` line is shown. |
| F3 | advisory | tests/test_gate_run.py:316-324 | The test named "runs what the serial line ran" compares only the serial run's exit code with the runner's. The counts are checked against a hardcoded `wanted`, never against `serial.stdout`, unlike `test_the_parallel_total_is_the_serial_total` at line 104. | Derive `wanted` from the last line of `serial.stdout`, as line 104 does. |
| F4 | advisory | tests/test_gate_run.py:1 | The file goes from 391 to 437 lines, further past ADR-015's guide of about 300. `kgme/gate_run.py` is untouched at 331 lines. | At the weekly review, move the check-line tests and the gate-note tests into their own file. |
| F5 | cosmetic | tests/test_gate_run.py:283 | `read_check_line` spawns `make -n check`, so by ADR-015's effect names it is a `run_*`. It has no docstring, which matches the rest of this test file. | Rename it `run_check_line`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | Makefile:11 | The one production edit of this task is in the working tree and not in the staged patch. A gate run on the working tree is green, but a commit of the index alone would land `tests/test_smoke.py` and `tests/test_gate_run.py` without the line they pin, and 7 tests would be red on `main`. | Before the commit, whoever lands it stages `Makefile` and confirms it is in `git diff --cached --stat`. |
| F2 | advisory | docs/audit/2026-12-25-check-line-switch.md:10 | The report is `status: final` while its Gates table has two rows "pending" and run 1's load "not kept". Acceptance item 2 (each time quoted with its load) cannot be met by this text as it stands. | The conductor fills in runs 2 and 3 after running them, and takes run 1's seconds from the `gate:HANDOFF-0157:line:1` note. It either accepts run 1 without a load or reruns it where the `kgme gate: scope=` line is shown. |
| F3 | advisory | tests/test_gate_run.py:316-324 | The test named "runs what the serial line ran" compares only the serial run's exit code with the runner's. The counts are checked against a hardcoded `wanted`, never against `serial.stdout`, unlike `test_the_parallel_total_is_the_serial_total` at line 104. | Derive `wanted` from the last line of `serial.stdout`, as line 104 does. |
| F4 | advisory | tests/test_gate_run.py:1 | The file goes from 391 to 437 lines, further past ADR-015's guide of about 300. `kgme/gate_run.py` is untouched at 331 lines. | At the weekly review, move the check-line tests and the gate-note tests into their own file. |
| F5 | cosmetic | tests/test_gate_run.py:283 | `read_check_line` spawns `make -n check`, so by ADR-015's effect names it is a `run_*`. It has no docstring, which matches the rest of this test file. | Rename it `run_check_line`. |

## Verdict

PASS

## Notes

- **What I reviewed.** The staged patch with sha256 prefix `d6264b4a59000a39`, which matches the `.sha` file beside it, plus the unstaged `Makefile` in the working tree as instructed. I ran nothing: every statement below is from reading, and the red-before, green-after claim is the builder's.
- **What 1 (the line).** `Makefile:11` is character for character the line at `docs/audit/2026-12-25-a-shorter-gate.md:60` (AUDIT-0410), and `CHECK_LINE` in `tests/test_smoke.py` equals it. I could not diff the `Makefile` against `HEAD`, so "nothing else changed" rests on the file reading as expected and on the report quoting the old line.
- **What 2 (the test of `main`).** The tests take the arguments from `make -n check`, with and without `GATE_SCOPE`, and pass them to `gate_run.main`.
  - `--scope` and the pytest arguments reach `run_gate` as given.
  - On a fixture suite the exit code is 0 when all pass and 1 when one fails.
  - An `agents` test and a `test_design_*` file are left out.
- **The `diff` rows of the fixture test** end up running the whole fixture suite, since the fixture root is not a repository and holds no document test. They prove the argument parses and the run completes, not that narrowing works; narrowing is covered by the existing tests at lines 189 to 210.
- **What 3 (the alone list).** It is unchanged, and the report says no test has been seen to fail only side by side.
- **Collected count.** The report's 2,371 for the old line, the new line and `GATE_SCOPE=diff` is stated evidence, not a test. The fixture test pins the count only on a toy suite.
- **Acceptance step 1.** Two of the three runs are pending by the conductor's ruling, so I did not raise them as a finding against this task.
- **ADR-015.** The diff has no `shell=True`, no TODO, no new dependency, and its subprocess calls are argument lists. `kgme/gate.py` and `kgme/gate_run.py` are named outputs and are unchanged, which is consistent with What 1.
