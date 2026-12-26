---
id: AUDIT-0444
type: report
status: final
handoff: HANDOFF-0157:line
author: codex
source: inferred
sources: ["HANDOFF-0157:line", "staged diff sha256 b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065"]
tier: 2
created: 2026-12-25T18:59:09-08:00
period: 2026-12-25
review_cycle: 4
reviewer: claude-opus-5-5
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0157:line, cycle 4

Reviewer `claude-opus-5-5` via `codex exec --json -s read-only`, diff sha256 `b33f841068247c5b8816ee610293e36b8d439f7479cb133bd80ed0a65df6b065`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | Only the test line changed. The new line matches `CHECK_LINE` in `tests/test_smoke.py` character for character, and it matches the report's quote. The old line is kept in the report, so going back is one edit, as What 1 requires. | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | Run 1 has its seconds (534) and its load (about 6 to 9), with the source named. Runs 2 and 3 are marked as the conductor's and still pending. | None in this diff. Acceptance item 2 is the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322 | The expected tallies come from the last line of a serial pytest run on the same fixture. The deselected `agents` test is checked on its own (`said["deselected"] == 1`). The collected count is checked against the runner's header (`; N tests, `). | None. |
| F4 | advisory | tests/test_gate_run.py:1 | At about 438 lines the file is still over ADR-015's guide of roughly 300, and this diff adds about 50 more. The conductor's ruling left this open. | At the weekly review, move the check-line and gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper that spawns `make -n check` is named `run_check_line`, which follows the effects naming rule. Its subprocess takes an argument list and does not use `shell=True`. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | The report still says that a test, a helper name and the report itself changed after run 1. So run 1 was not on the final tree, as acceptance item 1 requires ("on the same tree"). Run 1's tally line is also not quoted, so "the same number of tests each time" has no run 1 figure to compare. | The conductor either counts the gate on the final tree as the first of the three runs or records why run 1 still counts. In both cases, quote each run's tally line in the gate notes. |
| F7 | cosmetic | docs/audit/2026-12-25-check-line-switch.md:8 | The report body names AUDIT-0435 as the source of run 1 and of the later edits, but the `sources:` list still does not include it. | Add `"AUDIT-0435"` to `sources:`. |
| F8 | advisory | tests/test_gate_run.py:142 | In the fixture test, the `asked=diff` case runs in an un-versioned `tmp_path`. There `read_changed` returns `[]` and `choose_scope` falls back to FULL. So that case proves the `--scope diff` arguments reach the runner and the run gives the right result. It does not test the diff branch itself. What 2 only asks that `main` be driven with and without `--scope`, so What 2 is met. | Optionally, a later test could cover diff selection in a fixture git repository. No change is needed for this task. |

## Verdict

PASS

## Reviewer text

## Findings
| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | Makefile:11 | Only the test line changed. The new line matches `CHECK_LINE` in `tests/test_smoke.py` character for character, and it matches the report's quote. The old line is kept in the report, so going back is one edit, as What 1 requires. | None. |
| F2 | advisory, resolved | docs/audit/2026-12-25-check-line-switch.md:16 | Run 1 has its seconds (534) and its load (about 6 to 9), with the source named. Runs 2 and 3 are marked as the conductor's and still pending. | None in this diff. Acceptance item 2 is the conductor's to judge. |
| F3 | advisory, resolved | tests/test_gate_run.py:322 | The expected tallies come from the last line of a serial pytest run on the same fixture. The deselected `agents` test is checked on its own (`said["deselected"] == 1`). The collected count is checked against the runner's header (`; N tests, `). | None. |
| F4 | advisory | tests/test_gate_run.py:1 | At about 438 lines the file is still over ADR-015's guide of roughly 300, and this diff adds about 50 more. The conductor's ruling left this open. | At the weekly review, move the check-line and gate-note tests into their own file. |
| F5 | cosmetic, resolved | tests/test_gate_run.py:283 | The helper that spawns `make -n check` is named `run_check_line`, which follows the effects naming rule. Its subprocess takes an argument list and does not use `shell=True`. | None. |
| F6 | advisory | docs/audit/2026-12-25-check-line-switch.md:66 | The report still says that a test, a helper name and the report itself changed after run 1. So run 1 was not on the final tree, as acceptance item 1 requires ("on the same tree"). Run 1's tally line is also not quoted, so "the same number of tests each time" has no run 1 figure to compare. | The conductor either counts the gate on the final tree as the first of the three runs or records why run 1 still counts. In both cases, quote each run's tally line in the gate notes. |
| F7 | cosmetic | docs/audit/2026-12-25-check-line-switch.md:8 | The report body names AUDIT-0435 as the source of run 1 and of the later edits, but the `sources:` list still does not include it. | Add `"AUDIT-0435"` to `sources:`. |
| F8 | advisory | tests/test_gate_run.py:142 | In the fixture test, the `asked=diff` case runs in an un-versioned `tmp_path`. There `read_changed` returns `[]` and `choose_scope` falls back to FULL. So that case proves the `--scope diff` arguments reach the runner and the run gives the right result. It does not test the diff branch itself. What 2 only asks that `main` be driven with and without `--scope`, so What 2 is met. | Optionally, a later test could cover diff selection in a fixture git repository. No change is needed for this task. |

## Verdict
PASS

## Notes
- **What I reviewed:** the patch at `logs/scratch/review-handoff-0157-line.patch`, which the brief gives the sha256 prefix `b33f841068247c5b`. I could not find the `.sha` file beside the patch (the glob `review-handoff-0157-line.patch*` matched only the patch), and hashing would need a command. So the prefix is the one the brief gave, not one I checked myself.
- **What 1 (the line):** `shlex.split` of the line `make -n check` prints gives `--ignore-glob=tests/test_design_*.py` without the quotes, which matches `SERIAL_ARGS`. `gate.pytest_args` strips the leading `--` and `pytest`, so pytest gets the arguments exactly as the old line gave them. With no `--scope`, `main` defaults to `gate.FULL`, which is what the parametrized test expects.
- **Handoff tests, red first:**
  - "Arguments parse and reach pytest as given" is covered by `test_the_check_line_reaches_the_runner_as_it_was_given`, with and without a scope.
  - "A failure makes the line exit non-zero" is covered by the `red` cases of the fixture test, which expect an exit code of 1 that matches serial pytest.
  - "Same collected count" is covered on the fixture by the tally and header asserts. On the real tree, the report gives 2,371 for both lines.
  - The report says all 7 new tests were red on the old line first. Seven is the right count: 1 smoke test, 2 parametrized cases and 4 fixture cases.
- **Acceptance for this task:** the pytest command `uv run --frozen pytest -q tests/test_gate_run.py tests/test_smoke.py` is a check this review cannot run, because the sandbox is read-only. That is a tooling limit, not a finding. The handoff's acceptance items 1 and 2 (three live `make check` runs, with each run's load quoted) are for the integration review and the conductor. F6 is the one thing they should settle.
- **ADR-015:** I found no `TODO`, no `shell=True`, no new dependency, and no change to `kgme/gate.py` or `kgme/gate_run.py`. `tests/test_gate_run.py` has no opening docstring. That gap was already there before this diff, so I have not raised it as a finding.
