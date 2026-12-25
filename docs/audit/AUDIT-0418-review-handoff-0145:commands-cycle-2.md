---
id: AUDIT-0418
type: report
status: final
handoff: HANDOFF-0145:commands
author: codex
source: inferred
sources: ["HANDOFF-0145:commands", "staged diff sha256 74a43b1b5f5220a16ac7500374e0bb3ee40a307a7989837be91f9b4db99dd6ab"]
tier: 2
created: 2026-12-25T15:14:55-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0145:commands, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `74a43b1b5f5220a16ac7500374e0bb3ee40a307a7989837be91f9b4db99dd6ab`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `tests/test_atlas_slice.py:73` | Downgraded from blocking. The edit is still outside the task's Outputs, and `crew.merge_gate` (`kgme/crew.py:385-387`, called with `task.outputs` alone at `kgme/crew_io.py:537`) would refuse it if this branch merged through `kgme crew`. It meets none of ADR-016's blocking criteria. The output is right: `kgme/roles_run.py:38` imports `kgme.session` and `kgme/cli.py` no longer does. `tests/` is inside the builder's write scope (`kgme/loop_outputs.py:32`, `skills/kgme-builder/SKILL.md:12`). The report states the edit at line 44. I could not verify from the tree that the conductor merges this task by hand. | The conductor adds `tests/test_atlas_slice.py` to the task's Outputs before any merge through `kgme crew`, or merges by hand as the builder states. No change to the diff. |
| F2 | advisory, resolved | `kgme/commands/__init__.py:1`, the 27 `kgme/commands/*.py:1`, `tests/test_commands.py:1` | Withdrawn. ADR-034 (accepted) decision 2 makes a docstring a comment, and decision 6 says a reviewer no longer asks for either. The rules for adding a command are in the report, lines 29 to 37. | None. |
| F3 | advisory | `kgme/cli.py:59-67`, `kgme/cli_parser.py:16-20,46-50` | Open, as the builder states. The two module `__getattr__` shims and `MOVED` remain, and `read_runner` looks the run up on the `cli` module so that `tests/test_picker.py:378` can still replace `cli.run_picker`. `NOT_BUILT` is now read only by `tests/test_smoke.py:104`. The six test files that need these are outside the task. | A follow-up points those tests at `kgme.commands.*`, then deletes `MOVED`, both shims, `read_runner`'s indirection and `NOT_BUILT`. |
| F4 | advisory | `kgme/commands/review.py:54`, `kgme/commands/loop.py:30` | The rename is done: `read_command` at `kgme/commands/__init__.py:22`. The two-way import remains, because `review.py` and `loop.py` import `kgme.cli` for four `read_*` helpers. `tests/test_land_two.py:357` and `tests/test_model_classes.py:373` replace two of them on `kgme.cli`, so moving them here would break those tests. | Move the four helpers in the same follow-up as F3. |
| F5 | advisory, resolved | `tests/test_commands.py:44-47` | The helper now drops every `GIT_*` variable and sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. | None. |
| F6 | advisory, resolved | `tests/test_commands.py:193-199` | The test asserts today's whole epilog with `startswith`. I rebuilt the string from the nine `ORDER` and `EPILOG` values, and it equals the old `FENCE_EPILOG; COMMIT_EPILOG; STATUS_EPILOG; HOOK_ERRORS_EPILOG`. Option-by-option equality still rests on the uncommitted scratch comparison (report line 47), which counts as stated live evidence. | None. |
| F7 | advisory | `kgme/commands/__init__.py:59-66`, `kgme/cli_parser.py:35-36` | New. A command file that does not load costs one stderr line and no exit code for every other command, so `kgme lint`, and with it `make check`, stays green with a broken file in the folder. The handoff does not ask for this tolerance. The committed test loads the 27 existing commands by name, so a broken 28th is caught only by its own handoff's tests. | Add `assert commands.read_commands()[1] == []` to `test_every_command_kept_its_place_and_its_kind`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `tests/test_atlas_slice.py:73` | Downgraded from blocking. The edit is still outside the task's Outputs, and `crew.merge_gate` (`kgme/crew.py:385-387`, called with `task.outputs` alone at `kgme/crew_io.py:537`) would refuse it if this branch merged through `kgme crew`. It meets none of ADR-016's blocking criteria. The output is right: `kgme/roles_run.py:38` imports `kgme.session` and `kgme/cli.py` no longer does. `tests/` is inside the builder's write scope (`kgme/loop_outputs.py:32`, `skills/kgme-builder/SKILL.md:12`). The report states the edit at line 44. I could not verify from the tree that the conductor merges this task by hand. | The conductor adds `tests/test_atlas_slice.py` to the task's Outputs before any merge through `kgme crew`, or merges by hand as the builder states. No change to the diff. |
| F2 | advisory, resolved | `kgme/commands/__init__.py:1`, the 27 `kgme/commands/*.py:1`, `tests/test_commands.py:1` | Withdrawn. ADR-034 (accepted) decision 2 makes a docstring a comment, and decision 6 says a reviewer no longer asks for either. The rules for adding a command are in the report, lines 29 to 37. | None. |
| F3 | advisory | `kgme/cli.py:59-67`, `kgme/cli_parser.py:16-20,46-50` | Open, as the builder states. The two module `__getattr__` shims and `MOVED` remain, and `read_runner` looks the run up on the `cli` module so that `tests/test_picker.py:378` can still replace `cli.run_picker`. `NOT_BUILT` is now read only by `tests/test_smoke.py:104`. The six test files that need these are outside the task. | A follow-up points those tests at `kgme.commands.*`, then deletes `MOVED`, both shims, `read_runner`'s indirection and `NOT_BUILT`. |
| F4 | advisory | `kgme/commands/review.py:54`, `kgme/commands/loop.py:30` | The rename is done: `read_command` at `kgme/commands/__init__.py:22`. The two-way import remains, because `review.py` and `loop.py` import `kgme.cli` for four `read_*` helpers. `tests/test_land_two.py:357` and `tests/test_model_classes.py:373` replace two of them on `kgme.cli`, so moving them here would break those tests. | Move the four helpers in the same follow-up as F3. |
| F5 | advisory, resolved | `tests/test_commands.py:44-47` | The helper now drops every `GIT_*` variable and sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. | None. |
| F6 | advisory, resolved | `tests/test_commands.py:193-199` | The test asserts today's whole epilog with `startswith`. I rebuilt the string from the nine `ORDER` and `EPILOG` values, and it equals the old `FENCE_EPILOG; COMMIT_EPILOG; STATUS_EPILOG; HOOK_ERRORS_EPILOG`. Option-by-option equality still rests on the uncommitted scratch comparison (report line 47), which counts as stated live evidence. | None. |
| F7 | advisory | `kgme/commands/__init__.py:59-66`, `kgme/cli_parser.py:35-36` | New. A command file that does not load costs one stderr line and no exit code for every other command, so `kgme lint`, and with it `make check`, stays green with a broken file in the folder. The handoff does not ask for this tolerance. The committed test loads the 27 existing commands by name, so a broken 28th is caught only by its own handoff's tests. | Add `assert commands.read_commands()[1] == []` to `test_every_command_kept_its_place_and_its_kind`. |

## Verdict

PASS: no blocking finding stands open.

## Notes

- **Reviewed:** sha256 prefix `74a43b1b5f5220a1`, which matches `logs/scratch/review-handoff-0145-commands.sha`. I ran no command and no test; everything below is from reading.
- **Scope:** this is What item 1 and Acceptance item 3 only. Items 2 to 6 are absent by the conductor's ruling and are not judged here.
- **The move checks out by reading.**
  - The 18 `ORDER` values reproduce the old subcommand order, and the nine direct commands keep their precedence, with `land undo` tried before `land`.
  - `merge` and `approve` split the old `run_track` without changing either branch.
  - No reference remains to the removed names (`run_track`, `run_land_undo`, `read_landing`, `build_*_parser` for fence, yes, undo, commit, status and hook-errors, the `*_EPILOG` constants, `cli_parser.CLASSES`).
- **Coverage:** the handoff's first red-first test (a command in a temporary package runs and appears in the help) and Acceptance item 3 (two branches merged in both orders) each have a committed test. The task's check is red before by construction, since `tests/test_commands.py` imports `kgme.commands`, which does not exist at `ca2c42b`.
- **ADR-015:** the largest new file is `tests/test_commands.py` at 221 lines. There is no `shell=True`, no `TODO` and no new dependency, and every subprocess takes an argument list.
- **Moved comments:** the docstrings and comments in the command files moved verbatim with their code; none is new. The comment at `kgme/commands/fence.py:4-5` still describes `cli.main` dispatching it first, which holds. ADR-034 decision 7 leaves their removal to a script.
- **Stale sentence:** the `kgme/cli.py` module docstring, line 4, still says an unbuilt subcommand "says so and exits 2". That branch is gone with this diff.
- **F1 for the conductor:** the handoff's own Outputs do not list `tests/test_atlas_slice.py` either, so the integration review will meet the same line.
