---
id: AUDIT-0409
type: report
status: final
handoff: HANDOFF-0145
author: claude-code
source: inferred
sources: ["HANDOFF-0145", "ADR-015", "ADR-016", "ADR-034", "kgme/cli.py", "kgme/cli_parser.py", "kgme/commands/__init__.py", "tests/test_commands.py"]
tier: 2
created: 2026-12-25T14:30:00-08:00
period: 2026-12-25
---

# HANDOFF-0145, item 1: one file per command

This covers What item 1 only. Items 2 to 6 (the gate, the reviews, the crew's width) are another builder's, by the conductor's ruling, and have their own report.

## What works now
- **A command is one file in `kgme/commands/`.** Adding one edits no other file, so two handoffs that each add a command no longer wait for each other.
- **The 27 existing commands moved there.** Names, help, exit codes and output are the same.
- **A file that does not load breaks only its own command.** That command says why and exits 2. The others run, and those that go through the shared parser, `kgme --help` included, print one line on stderr naming the broken file.

## How to add a command
The file's name is the command's name: `_` stands for `-`, and `__` for a space. `hook_errors.py` is `kgme hook-errors`; `land__undo.py` is `kgme land undo`. The file holds one of two pairs:

| The file defines | What happens | Used by |
|---|---|---|
| `add_parser(subcommands)` and `run(args)` | listed among the subcommands in `kgme --help` | `lint`, `review`, `crew` and 15 more |
| `build_parser()` and `run(argv)` | runs without loading any other command; its `EPILOG` line goes under the help, or its name if it has none | `fence`, `yes`, `land undo`, `commit`, `status`, `land`, `picker`, `hook-errors`, `handoff` |

`ORDER` is optional and sets the place in the help. Without it a command goes last, by name, so two new ones never need to agree on a number. A file whose name starts with `_` is not a command. Imports of other `kgme` modules belong inside the functions, which keeps the hooks' commands light.

## Choices to know about
- **Precedence is kept.** A two-word name is tried before a one-word name, so `land undo` still goes before `land`. The nine direct commands are still found before the main parser is built.
- **Four helpers stay in `kgme/cli.py`:** `read_arbiters`, `read_review_workspace`, `read_reviewer_refusal` and `read_task_contract`. `kgme/crew_io.py` imports the first, and existing tests replace two of them there.
- **Old names still resolve.** `cli.run_<command>` finds the command's `run`, and `cli_parser` still gives `add_agent`, `build_land_parser` and `build_handoff_parser`.
- **`land`, `picker` and `handoff` are still missing from `kgme --help`,** as before. Each has an empty `EPILOG`; filling it in is one line.
- **One existing test changed in one line.** `tests/test_atlas_slice.py` clones the last commit and expected `kgme/cli.py` among the importers of `kgme/session.py`. That import moved, so it now expects `kgme/roles_run.py`, which imports it before and after.

## What was checked
- **Against the old code:** a scratch test, not committed, loaded `kgme/cli.py` and `kgme/cli_parser.py` from `ca2c42b`. It compared every parser and subparser, option by option with its help text, except `picker`'s, which did not move. It also compared exit code, stdout and stderr for 26 command lines, mostly refusals and help.
- **Acceptance step 3:** `tests/test_commands.py` makes a git repository with two branches that each add a command, merges them in both orders, then runs both commands and finds both in the help.
- **Not run by hand:** commands that write or start a session, such as `kgme crew` and `kgme sync`. The existing tests cover them.

## How to check it
`uv run --frozen pytest -q tests/test_commands.py`
