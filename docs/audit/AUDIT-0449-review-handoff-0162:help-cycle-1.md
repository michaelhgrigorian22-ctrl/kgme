---
id: AUDIT-0449
type: report
status: final
handoff: HANDOFF-0162:help
author: codex
source: inferred
sources: ["HANDOFF-0162:help", "staged diff sha256 4f6d6e26b2c2e42cd0093966e80d02a2db9eedef9b118433bef9b9801c404a94"]
tier: 2
created: 2026-12-25T19:46:16-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0162:help, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `4f6d6e26b2c2e42cd0093966e80d02a2db9eedef9b118433bef9b9801c404a94`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-help-test-and-wrapping.md:43 | "Tests that read `argparse` error messages are not affected, because those lines are not wrapped" is imprecise. An `argparse` error prints the usage block first, and that block is wrapped at the terminal width; only the final `error:` line is not. The conclusion still holds: the one test that reads that output (`tests/test_commands.py:199`) looks for `usage: kgme `, which has no hyphen and opens the first line. | Reword to say the usage block is wrapped but no test looks for a hyphenated word in it. |
| F2 | advisory | tests/test_intake_command.py:472, tests/test_status.py:367 | Both tests still read wrapped help through their own inline copy of the old helper. Neither looks for a hyphenated word today (I checked `kgme/commands/intake.py:8` and the two literals at `test_status.py:370`), so What item 3 is met by the report's "there is none". The latent flaw the report names for the intake `EPILOG` remains. | For the weekly review: have both tests use one shared wide-terminal helper, in a handoff whose Outputs name those files. |
| F3 | advisory | docs/audit/2026-12-25-help-test-and-wrapping.md:16 | The report's `created:` (19:34:29-08:00) is 91 seconds earlier than the adopted handoff's `created:` (19:36:00-08:00). It is consistent with the work having been done against the proposal, but a cold reader sees a report that predates its handoff. | None needed for this task; the closing step sets `completed:` from the PASS audit. |
| F4 | advisory | tests/test_commands.py:1 | The file has no opening docstring and `read_help` has none (ADR-015). Both gaps predate this diff, which adds no new undocumented function. The file is 238 lines, under the limit. | Leave for a later tidy; not this task's to widen. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-help-test-and-wrapping.md:43 | "Tests that read `argparse` error messages are not affected, because those lines are not wrapped" is imprecise. An `argparse` error prints the usage block first, and that block is wrapped at the terminal width; only the final `error:` line is not. The conclusion still holds: the one test that reads that output (`tests/test_commands.py:199`) looks for `usage: kgme `, which has no hyphen and opens the first line. | Reword to say the usage block is wrapped but no test looks for a hyphenated word in it. |
| F2 | advisory | tests/test_intake_command.py:472, tests/test_status.py:367 | Both tests still read wrapped help through their own inline copy of the old helper. Neither looks for a hyphenated word today (I checked `kgme/commands/intake.py:8` and the two literals at `test_status.py:370`), so What item 3 is met by the report's "there is none". The latent flaw the report names for the intake `EPILOG` remains. | For the weekly review: have both tests use one shared wide-terminal helper, in a handoff whose Outputs name those files. |
| F3 | advisory | docs/audit/2026-12-25-help-test-and-wrapping.md:16 | The report's `created:` (19:34:29-08:00) is 91 seconds earlier than the adopted handoff's `created:` (19:36:00-08:00). It is consistent with the work having been done against the proposal, but a cold reader sees a report that predates its handoff. | None needed for this task; the closing step sets `completed:` from the PASS audit. |
| F4 | advisory | tests/test_commands.py:1 | The file has no opening docstring and `read_help` has none (ADR-015). Both gaps predate this diff, which adds no new undocumented function. The file is 238 lines, under the limit. | Leave for a later tidy; not this task's to widen. |

## Verdict

PASS

## Notes

- I reviewed the patch with sha256 prefix `4f6d6e26b2c2e42c`, which matches the `.sha` file beside it.
- I did not run pytest (read-only sandbox). The red-then-green claims below rest on reading the code and on the report's table, which is the builder's stated live evidence.
- **What item 1 (unwrapped help for that call only):** met. `argparse` takes its width from `shutil.get_terminal_size()`, which reads `COLUMNS` first. `read_help` sets it to 100000 inside `MonkeyPatch.context()`, which restores the previous value on exit, including through the caught `SystemExit`.
- **What item 2 (a test that is red on the old helper):** met.
  - The test pins `COLUMNS=80` (width 78) and puts a single unbreakable word of each length 1 to 78 before `kgme zz-quiet`.
  - With the old helper, the break lands between `zz-` and `quiet` for at least one length, whatever precedes it in the epilog. If the x-word starts a line, lengths 64 to 68 fail; if it follows `p` characters on the same line, lengths 63−p to 67−p fail.
  - The report says the first failure is at length 38, which I could not reproduce without running it.
  - The patch of `EPILOG` reaches the parser because `read_module` returns the cached module that `read_commands` then reads.
  - The closing `os.environ["COLUMNS"] == "80"` assertion proves the helper restores the width.
- **What item 3 (same flaw elsewhere):** met by the report's statement; see F2. A grep of `tests/` for `--help`, `-h`, `format_help`, `print_help` and `usage` found no other reader of wrapped help.
- **No assertion loosened, nothing outside `tests/`:** confirmed. The diff touches only `tests/test_commands.py` and the report, and the existing assertions are byte-identical.
- **ADR-015 and ADR-016:** no `TODO`, no `shell=True`, no new subprocess, no new dependency. The new test carries `@pytest.mark.blocking`. `AUDIT-0447` appears nowhere else under `docs/`.
- **Acceptance items outside this task:** `make check` (item 2) and landing HANDOFF-0155 (item 3) belong to the integration review and the conductor. The report says the landing has not been done and does not report a `make check` result.
