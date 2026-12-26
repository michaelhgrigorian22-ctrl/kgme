---
id: AUDIT-0447
type: report
status: final
handoff: HANDOFF-0162
author: claude-code
source: inferred
sources: ["HANDOFF-0162", "HANDOFF-0155", "ADR-016", "ADR-034", "tests/test_commands.py", "tests/test_intake_command.py", "tests/test_status.py"]
tier: 2
created: 2026-12-25T19:34:29-08:00
period: 2026-12-25
---

# HANDOFF-0162: the help test does not depend on where a line wraps

`read_help` in `tests/test_commands.py` now reads help that is not wrapped, so a new command's help line can no longer split a name the tests look for. Only that file changed, and no assertion was loosened. Landing HANDOFF-0155 is the conductor's check and has not been done here.

## What changed
- **The helper** sets `COLUMNS` to 100000 for the `--help` call only, in a `MonkeyPatch.context()` that restores it afterwards.
- **One new test** puts a help line of each length from 1 to 78 characters before `kgme zz-quiet` and expects the name whole every time. It sets the terminal to 80 columns first, so the result does not depend on where it runs, and checks that the width is still 80 at the end.

## Red, then green

| Case | Old helper | New helper |
|---|---|---|
| The new test | fails, first at length 38: `zz- quiet` | passes |
| HANDOFF-0155's line, `kgme review trial --reviewer ID --cases FILE (HANDOFF-0155)` | fails: the help ends `check; kgme zz- quiet` | passes |

The second case was a temporary test. It put that exact line, which matches the one on HANDOFF-0155's branch, in the same place in the help and made the assertion that failed on the merged tree. It is not kept, because the new test covers every position.

## The same flaw elsewhere
There is none. Two other tests in `tests/` read wrapped help, and neither looks for a hyphenated word:

- `tests/test_intake_command.py:474` looks for the intake command's `EPILOG`, which has no hyphen today. It would gain the flaw if a hyphen were added to that line.
- `tests/test_status.py:370` looks for `kgme status` and `kgme commit`.

Tests that read `argparse` error messages are not affected, because those lines are not wrapped.

## How to check it
`uv run --frozen pytest -q tests/test_commands.py`
