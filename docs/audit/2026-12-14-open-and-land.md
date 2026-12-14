---
id: AUDIT-0367
type: report
status: final
handoff: HANDOFF-0122
author: claude-code
source: inferred
sources: ["HANDOFF-0122", "ADR-016", "ADR-023", "ADR-034", "ADR-035", "AUDIT-0361", "AUDIT-0363", "AUDIT-0365", "kgme/land.py", "kgme/land_io.py", "kgme/handoff_open.py", "kgme/cli.py", "kgme/cli_parser.py", "kgme/loop.py", "kgme/approve.py", "tests/test_land.py", "tests/test_land_after.py", "tests/test_handoff_open.py", "tests/test_hermes_fence.py"]
tier: 2
created: 2026-12-14T05:16:00-08:00
period: 2026-12-14
---

# HANDOFF-0122: a handoff opens on his word and green work lands itself

Built on `crew/HANDOFF-0102/build`, on top of seven HANDOFF-0102 commits and ten HANDOFF-0121 commits, which are unchanged. The work came in four parts, as the conductor ruled: Part A `kgme land`, PASS AUDIT-0361; Part B `kgme handoff open` and the fence, PASS AUDIT-0363; Part C hardening, PASS AUDIT-0365; Part D, What 5, AUDIT-0361 F9 and this report. The review unit is `HANDOFF-0122:build`. The conductor named AUDIT-0366 for this report, but the allocator returned AUDIT-0367, so the report uses AUDIT-0367.

## What each item built, and where
1. **`kgme handoff open <id> --word "<his words>"`**, in `kgme/handoff_open.py`. The dispatch is in `kgme/cli.py` before the parser, and `build_handoff_parser` is in `kgme/cli_parser.py`.
   - It takes only a proposal under `docs/handoff/proposed/` whose status is `proposed` and whose content matches HEAD.
   - It sets `from: michou` and `status: open` and moves the file to the top of `docs/handoff/`. Then it runs `kgme lint --all` and commits by pathspec.
   - It writes one ledger outcome that holds his words verbatim. It refuses words that the cap, redaction or the conductor mark would change.
   - If lint is red, the commit fails or any exception is raised, the file goes back under `proposed/` with its old bytes. The next run restores a staged move left by a killed run. A move it did not write is refused and left alone.
2. **`kgme land --handoff <id> [--branch B]`**, in `kgme/land.py` (rules) and `kgme/land_io.py` (effects). It refuses unless all of these hold:
   - **PASS for the head.** The branch's first-parent commits from the fork divide into runs. For each run, the rebuilt `git diff --full-index` is hashed at every abbreviation length and with renames both found and not found, and that hash must be a PASS on record.
   - **Green gate.** Each of those PASS outcomes follows a green `gate:` note that carries `tree=` and no `check=`.
   - **Reviewer is not the builder.** The reviewer named in the PASS's intent is not the builder.
   - **Own PASS.** At least one PASS belongs to the handoff named.
   - **No protected path** in the diff.
   - **No clash.** No path is changed both locally and on the branch.
   - **No uncommitted work.** No worktree on the branch holds uncommitted tracked changes (cycle 7 F31). Such a workspace is also never removed.
   - **Quiet checkout.** The main checkout is quiet.

   The whole run holds the merge lock that `kgme merge` takes.
3. **The landing**, in `land_io.write_merge` and `write_close`. It runs `git merge --no-ff --no-commit`, then `make check`, then commits on green and aborts on red. Every git error during the merge is caught and the merge is aborted. Right after the merge commit it writes a `proven=<head12>` note, so a run killed after that point is finished by the next one.
   - **The close.** It stages the unit's review audits and sets the handoff `status: done`, with `completed:` from the report's `created:` and `report:` from the handoff's own PASS. It moves the handoff to `done/` and commits by pathspec, removes the workspaces and runs `kgme sync`.
   - **Repeat runs.** A second run on the same head says `already landed` and exits 0.
   - **No report on record.** When no PASS of the handoff names a report, the handoff stays open and the output says so.
4. **A protected diff** prints `kgme approve --what code --sha <head>` and exits 3. When the branch is not the crew integration branch, the message says so (see below).
5. **Crew and loop call land** (Part D):
   - **Crew.** `kgme/cli.py` `run_crew` calls `land_io.run_after(main, settings, handoff)` when `crew_io.run_crew_command` returns 0 for a crew run. `run_crew_command` returns 0 only on `awaiting approval`, after the integration gate and review. With no branch given, land takes `crew/<handoff>/integration`.
   - **Loop.** `kgme/loop.py` `run_loop` takes `land=`. After the closing screen, `run_landings` calls it once for each whole handoff (no `:task`) whose run is `closed` or `ready` with a commit, meaning it ended on a PASS after a green gate and committed. A `ready` run with nothing committed is not landed (cycle 7 F31). Crew tasks never land themselves.
   - **Loop branch.** `cli.read_landing` passes the loop workspace's branch, read when the loop starts. A workspace on no branch, or on `main`, has nothing to land, and the loop says so.
   - **No lock held.** Neither caller holds the merge lock when it calls land, and land takes it itself.
   - **Never fails a finished run.** `run_after` prints land's refusal, exit 3 or exception, and the caller returns its own code unchanged.
6. **The fence.** New tests at the end of `tests/test_hermes_fence.py` show that `kgme handoff open` and `kgme land` go to the brain's kgme, while `kgme approve` and `kgme merge` stay refused. `kgme/hermes_fence_policy.py` did not change, because none of those tests was red against it.

**AUDIT-0361 F9: the builder model comes from a record written when the builder started** (`land.started_models` and `land.builders`, read in `land_io.read_builders`).
- **The record.** It is the loop's own start intent: actor `kgme.loop`, key `loop:<unit>:<run>`, job `review:<unit>`, summary `loop <unit> level=loose model=<m> …`. The loop writes it for every crew task and for a whole-handoff loop. The workspace record, written once at create, is still a second source.
- **Unit with no task.** A loop handoff with no task reads its own start intent.
- **Integration unit.** It takes the union of the start records of every task unit of the handoff. The reviewer must differ from each of those builders.
- **Unknown.** A unit with no start record, or one recorded as `model=?`, is still a refusal.
- **Config is never read.** No part of `kgme.toml` is read for the builder at landing time.

## Tests, red then green
Every new test is marked `blocking` (ADR-016). Each one builds its own fixture repository with a bare upstream under `tmp_path`, with settings built in the test and never the real `kgme.toml`.

Parts A to C, in `tests/test_land.py` (30 tests) and `tests/test_handoff_open.py`, are each recorded red then green in the dispositions of cycles 1 to 6. Their audits are AUDIT-0361, AUDIT-0363 and AUDIT-0365.

Part D tests in `tests/test_land.py`:
- `test_an_integration_branch_lands_on_the_builders_recorded_at_start`. Two task branches are merged `--no-ff` onto `crew/<h>/integration`. The PASS is for `git diff --no-renames <merge-base> <head>`, the patch `kgme/crew_io.py` reviews. The test is parametrised over four `[models]` settings: none, the reviewer, the builder, and empty.
  - **Red:** `the builder model of HANDOFF-0900:integration is unknown`, exit 2.
  - **Green:** it lands, and the report is the integration audit.
- `test_an_integration_reviewed_by_one_of_its_builders_is_refused`, under the same four settings.
  - **Red:** the reason given was unknown builder.
  - **Green:** `the reviewer … is the builder …`, nothing merged.
- `test_a_loop_handoff_with_no_task_lands_on_its_recorded_builder`, under the same four settings.
  - **Red:** `the builder model of HANDOFF-0900 is unknown`.
  - **Green:** it lands and the handoff moves to `done/`.
- `test_a_builder_not_recorded_at_start_stays_unknown_whatever_the_config`, with no record or `model=?`, under the four settings. Green before and after: it guards the refusal.
- `test_an_integration_with_a_rename_lands`.
  - **Red:** `no PASS on record covers the diff`. Land hashed only the rename-detected diff, but the crew reviews `--no-renames`.
  - **Green:** both forms are hashed.

Part D tests in `tests/test_land_after.py` (new file):
- `test_a_crew_that_ends_on_pass_lands_its_integration`, through `cli.run_crew` with a real `make check`.
  - **Red:** the integration was not on `main`.
  - **Green:** it lands with no "waiting for the merge lock".
- `test_a_crew_whose_landing_is_refused_still_ends_ok`. Red, then green with exit 0 and the refusal printed.
- `test_a_crew_whose_diff_is_protected_prints_the_approve_line_and_ends_ok`, on `kgme.toml`. Red, then green: the approve line is printed, the code is 0 and `main` is unchanged.
- `test_a_finished_crew_calls_land_once_with_the_lock_free_and_keeps_its_code`, with land answering 0, 2, 3 or raising. Red (no call), then green.
- `test_a_crew_that_does_not_end_on_pass_lands_nothing`, for crew codes 1 and 2 and for `check-plan`. Green before and after: it guards the call.
- `test_a_loop_that_ends_on_pass_lands_its_branch`. This is the real `loop.run_loop` with a builder that exits at once and an `after_exit` that stages, reviews and commits. Its own start intent is the builder record.
  - **Red:** `land` was an unexpected keyword.
  - **Green:** it lands and the handoff moves to `done/`.
- `test_only_a_whole_handoff_that_ended_on_pass_with_a_commit_is_landed` covers `ready`, `closed`, `ready` with no commit, `ended`, `halted`, `stalled` and a task unit. Red (no `run_landings`, then the no-commit case red at cycle 7), then green.
- `test_a_workspace_holding_an_uncommitted_reviewed_diff_is_never_landed_or_removed` (cycle 7 F31).
  - **Red:** it merged the earlier PASS and removed the workspace.
  - **Green:** refused by name. Nothing merged, the handoff stays open, and the staged diff is kept.
- `test_kgme_loop_lands_on_its_workspace_branch`. Red on the loop branch, then green. On `main` nothing is called.

**Checks run here:**
- **Green:**
  - `tests/test_land.py`: 56 tests.
  - `tests/test_land_after.py`: 21 tests.
  - `tests/test_handoff_open.py`: 32 tests.
  - `tests/test_hermes_fence.py`: 35 tests.
  - `tests/test_crew_resume.py`: 17 tests.
- **Red only because of the sandbox:** `tests/test_loop.py` is red here because of the sandbox alone. `ps` is denied, and so are writes to the main checkout's `logs/ledger-test/`. It was not edited.
- **Left to the gate:** the remaining crew test files and `make check`, which the review runs outside the sandbox.

## The three decisions of the handoff table
| decision | stakes | edge | score | asked | as built |
|---|---|---|---|---|---|
| The conductor records his go; he no longer commits an adoption himself | 4 | 0.3 | 1.2 | no; listed | `kgme handoff open --word` commits the move. His words go into the ledger verbatim. |
| The protected list is ADR-035 §1's, not HANDOFF-0108's longer critical list | 4 | 0.3 | 1.2 | no; listed | The §1 list, plus the modules that enforce it (below). |
| Landing also removes the workspace | 2 | 0.3 | 0.6 | no; listed | `write_workspaces` removes the workspaces on the branch and those of the covered units. A failed removal is printed and does not undo the landing. |

None scores 1.5 or more, so none was asked; all three are listed here for the approval screen.

## The protected paths as built (`land.PROTECTED_FILES`, `land.PROTECTED_PREFIXES`)
Paths are matched case-insensitively.
- **Files:** `kgme.toml`, `CLAUDE.md`, `AGENTS.md`, `docs/charter.md`, `kgme/approve.py`, `kgme/land.py`, `kgme/land_io.py`, `kgme/policy.py`, `kgme/loop_outputs.py`, `kgme/session.py`, `kgme/session_logic.py`, `kgme/handoff_open.py`.
- **Prefixes:** `control/`, `docs/adr/`, `kgme/hooks/`, `kgme/hermes_fence` (the fence modules), `kgme/hermes_plugin/`, `.claude/`, `.codex/`.

## A protected loose branch waits for his merge line
- **Approve takes only integration heads.** `kgme approve --what code` accepts only the head of a `crew/<handoff>/integration` branch whose crew wrote `awaiting approval` (`kgme/approve.py`, "is not the head of a crew/<handoff>/integration branch").
- **Crew branch.** A protected crew integration stops at the approve line, and his `kgme approve` lands it.
- **Loose branch.** A protected loose branch, such as a loop's or this one, also prints the approve line and exits 3. Approve would refuse that head, and the exit-3 message says so. That branch waits for his merge line, his own `git merge`.
- **This handoff.** This handoff's own branch touches `kgme/land.py`, `kgme/land_io.py`, `kgme/handoff_open.py` and the fence tests, so it is protected and lands only by his merge.

## Findings left for a follow-up
The handoff's Outputs could not hold these, or they were ruled advisory. Each one fails closed: it can cause a refusal, never a wrong landing.
- **AUDIT-0365 F10, F18 and F30.** These were deferred as advisory and fail closed. This builder could not read AUDIT-0365, because it is outside the workspace. Their wording is in that audit.
- **AUDIT-0365 F19 and F26.** `kgme/land_io.py`, `kgme/handoff_open.py`, `tests/test_land.py` and `tests/test_handoff_open.py` are each over 300 lines and should be split. Splitting them needs new modules outside the Outputs. Part D adds `tests/test_land_after.py` rather than grow `tests/test_land.py` further.
- **AUDIT-0368 F32 to F36 (advisory).**
  - F32: a land intent is left without an outcome when `run_land` raises under `run_after`.
  - F33: the crew's screen still says `awaiting approval` after it lands itself, and its task workspaces stay.
  - F34: acceptance 2 and 3 have no live run yet.
  - F35: a `model=?` start record, or a mixed-vendor crew, is refused for good. The refusal does not say which record caused it.
  - F36: in a loop queue of several handoffs on one branch, only the first one closes.
- **AUDIT-0365 F28.** A finished landing retires its proof. There is no code change. `test_a_finished_landing_retires_its_proof` is coverage: the close is idempotent if a workspace removal failed.

## Acceptance
1. **`make check`:** the gate's result is recorded in this cycle's review audit.
2. **Pending on the landed code:** one real handoff with an unprotected diff going from his go to `done/` with no paste from him. This needs `kgme handoff open` and `kgme land` on `main`, and this branch is protected, so it lands by his merge first.
3. **Pending on the landed code:** one diff touching `kgme.toml` stopping at the approve line. Covered on fixtures by `test_a_diff_touching_kgme_toml_stops_at_the_approve_line` and `test_a_crew_whose_diff_is_protected_prints_the_approve_line_and_ends_ok`. The live run follows the landing.
