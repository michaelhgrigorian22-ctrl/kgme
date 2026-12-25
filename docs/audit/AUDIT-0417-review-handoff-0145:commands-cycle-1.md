---
id: AUDIT-0417
type: report
status: final
handoff: HANDOFF-0145:commands
author: codex
source: inferred
sources: ["HANDOFF-0145:commands", "staged diff sha256 89d10332613a1aece09f3dba89457dda182de80353925d9b81af59fe1153ecb0"]
tier: 2
created: 2026-12-25T14:48:03-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0145:commands, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `89d10332613a1aece09f3dba89457dda182de80353925d9b81af59fe1153ecb0`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `tests/test_atlas_slice.py:73` | The diff changes a file outside the task's Outputs. `crew.merge_gate` (`kgme/crew.py:385-387`) refuses any changed path outside them with "is outside the task's Outputs", and a mechanical refusal quarantines the task. The edit itself is correct and needed: the `session` import left `kgme/cli.py`, and `kgme/roles_run.py:38` does import `kgme.session`, so without it `make check` goes red. | The conductor adds `tests/test_atlas_slice.py` to this task's Outputs, or rules the one-line edit into the integration task. The builder cannot widen its own Outputs. |
| F2 | advisory | `kgme/commands/__init__.py:1`, all 27 `kgme/commands/*.py:1`, `tests/test_commands.py:1`, `kgme/cli.py:60,64`, `kgme/cli_parser.py:46` | None of the 29 new files opens with the docstring ADR-015 asks for, and no function in `commands/__init__.py`, nor `read_runner` or either module `__getattr__`, has one. The naming rule (`_` for `-`, `__` for a space), the two module kinds and `ORDER` are stated only in the audit report. Earlier reviews class this advisory (AUDIT-0377, AUDIT-0394). | Add a module docstring to `commands/__init__.py` that carries the "How to add a command" rules, one line to each command module, and one to the test file. |
| F3 | advisory | `kgme/cli.py:64-68`, `kgme/cli_parser.py:16-20,46-50` | Two module-level `__getattr__` shims keep `cli.run_<command>`, `add_agent`, `build_land_parser` and `build_handoff_parser` alive for existing tests. ADR-015 says no metaprogramming; unlike the folder lookup, the handoff does not ask for these. They exist only because those tests are outside the Outputs. | A follow-up points `tests/test_land.py`, `test_handoff_open.py`, `test_roles_agent.py`, `test_land_after.py`, `test_model_classes.py` and `test_picker.py` at `kgme.commands.*`, then deletes `MOVED` and both shims. |
| F4 | advisory | `kgme/commands/__init__.py:22`, `kgme/commands/review.py:54`, `kgme/commands/loop.py:30` | `find_command` lists the folder on disk under a logic name, where ADR-015 wants `read_*`. `review.py` and `loop.py` import `kgme.cli` back for four helpers, so the dependency runs both ways. | Rename to `read_command`. Move the four `read_*` helpers out of `cli.py` when the tests that patch them there can change. |
| F5 | advisory | `tests/test_commands.py:9-12,43-44` | The test's `git` helper runs `init`, `commit`, `checkout` and `merge` with the inherited environment. It does not drop the hook variables that `kgme/merge_rules.py:53-56` lists, nor shut out the global config as `tests/test_caps.py:116-131` does. With `GIT_DIR` exported, these commands would act on the committing repository, not the temporary one. `tests/test_audit_ids.py:65` has the same pattern. | Pass an `env` without `HOOK_GIT_VARIABLES` and with `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`. |
| F6 | advisory | `docs/audit/2026-12-25-one-file-per-command.md:47` | "No change in behaviour" rests on a scratch comparison against `ca2c42b` that is not committed. The committed tests pin the order of the 18 subcommands, the order of the epilog entries and the nine direct commands, but not option-by-option equality or the epilog's exact text. This counts as stated live evidence, so it is not blocking. | Commit one assertion of the full epilog string. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `tests/test_atlas_slice.py:73` | The diff changes a file outside the task's Outputs. `crew.merge_gate` (`kgme/crew.py:385-387`) refuses any changed path outside them with "is outside the task's Outputs", and a mechanical refusal quarantines the task. The edit itself is correct and needed: the `session` import left `kgme/cli.py`, and `kgme/roles_run.py:38` does import `kgme.session`, so without it `make check` goes red. | The conductor adds `tests/test_atlas_slice.py` to this task's Outputs, or rules the one-line edit into the integration task. The builder cannot widen its own Outputs. |
| F2 | advisory | `kgme/commands/__init__.py:1`, all 27 `kgme/commands/*.py:1`, `tests/test_commands.py:1`, `kgme/cli.py:60,64`, `kgme/cli_parser.py:46` | None of the 29 new files opens with the docstring ADR-015 asks for, and no function in `commands/__init__.py`, nor `read_runner` or either module `__getattr__`, has one. The naming rule (`_` for `-`, `__` for a space), the two module kinds and `ORDER` are stated only in the audit report. Earlier reviews class this advisory (AUDIT-0377, AUDIT-0394). | Add a module docstring to `commands/__init__.py` that carries the "How to add a command" rules, one line to each command module, and one to the test file. |
| F3 | advisory | `kgme/cli.py:64-68`, `kgme/cli_parser.py:16-20,46-50` | Two module-level `__getattr__` shims keep `cli.run_<command>`, `add_agent`, `build_land_parser` and `build_handoff_parser` alive for existing tests. ADR-015 says no metaprogramming; unlike the folder lookup, the handoff does not ask for these. They exist only because those tests are outside the Outputs. | A follow-up points `tests/test_land.py`, `test_handoff_open.py`, `test_roles_agent.py`, `test_land_after.py`, `test_model_classes.py` and `test_picker.py` at `kgme.commands.*`, then deletes `MOVED` and both shims. |
| F4 | advisory | `kgme/commands/__init__.py:22`, `kgme/commands/review.py:54`, `kgme/commands/loop.py:30` | `find_command` lists the folder on disk under a logic name, where ADR-015 wants `read_*`. `review.py` and `loop.py` import `kgme.cli` back for four helpers, so the dependency runs both ways. | Rename to `read_command`. Move the four `read_*` helpers out of `cli.py` when the tests that patch them there can change. |
| F5 | advisory | `tests/test_commands.py:9-12,43-44` | The test's `git` helper runs `init`, `commit`, `checkout` and `merge` with the inherited environment. It does not drop the hook variables that `kgme/merge_rules.py:53-56` lists, nor shut out the global config as `tests/test_caps.py:116-131` does. With `GIT_DIR` exported, these commands would act on the committing repository, not the temporary one. `tests/test_audit_ids.py:65` has the same pattern. | Pass an `env` without `HOOK_GIT_VARIABLES` and with `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`. |
| F6 | advisory | `docs/audit/2026-12-25-one-file-per-command.md:47` | "No change in behaviour" rests on a scratch comparison against `ca2c42b` that is not committed. The committed tests pin the order of the 18 subcommands, the order of the epilog entries and the nine direct commands, but not option-by-option equality or the epilog's exact text. This counts as stated live evidence, so it is not blocking. | Commit one assertion of the full epilog string. |

## Verdict
BLOCK with 1 blocking finding (F1).

## Notes
- **Reviewed:** sha256 prefix `89d10332613a1aec`, which matches `logs/scratch/review-handoff-0145-commands.sha`. Nothing was run; the sandbox is read-only, so "red before, green after" is unverified here.
- **F1 rests on the Outputs in the review brief.** I could not read the workspace's recorded contract. If the plan already lists `tests/test_atlas_slice.py`, F1 falls and the verdict is PASS.
- **The move is faithful by reading.**
  - Each `run` body and parser matches the removed code line for line. `run_track` splits cleanly into `merge.py` and `approve.py`.
  - The `ORDER` values reproduce the old subcommand order and the old epilog string exactly; `land`, `picker` and `handoff` stay out of the help through an empty `EPILOG`.
  - `land undo` is still tried before `land`.
- **Existing tests that reach into `cli` still resolve.** `monkeypatch.setattr(cli, "run_picker", …)` is honoured because `read_runner` looks the name up on the module. The patches of `cli.read_review_workspace` and `cli.read_reviewer_refusal` hold because `commands/review.py` calls them through `cli`.
- **Removed names have no users left.** `run_track`, `run_land_undo`, `run_oversight`, `read_landing` on `cli`, the six `build_*_parser` functions and the `*_EPILOG` constants appear only in old audits and `docs/readers/commit.md:55`. That reader's "How to remove it" now names code that has moved; it is outside this task's Outputs.
- **ADR-015 otherwise holds.** Every file is under 300 lines (`review.py` is the longest at 138, `cli.py` drops to about 136). There is no `TODO`, no `shell=True`, and no new dependency; subprocesses take argument lists. Every test carries `@pytest.mark.blocking`.
- **Acceptance coverage.** The merge test covers handoff Acceptance 3 in both orders, and the temporary-package tests cover the first red-first item. Items 2 to 6 are absent by the conductor's ruling and were not judged.
- **Broken modules.** `main` and `read_commands` catch `Exception` and `SystemExit` from a command module, print one stderr line, and let other commands run. This is deliberate, tested for eight faults, and not silent; a broken module in the repository would also fail `test_smoke` or the kind test.
