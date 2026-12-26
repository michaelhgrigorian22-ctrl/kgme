---
id: AUDIT-0411
type: report
status: final
handoff: HANDOFF-0147
author: claude-code
source: inferred
sources: ["HANDOFF-0147", "ADR-041", "ADR-034", "ADR-019", "ADR-016", "ADR-015", "kgme/checks/", "tests/test_checks.py", "AUDIT-0420"]
tier: 2
created: 2026-12-25T14:40:00-08:00
period: 2026-12-25
---

# HANDOFF-0147, part one: the checks as pure functions

Built on `crew/HANDOFF-0147/checks`. **Nothing calls these checks yet.** By the conductor's ruling, items 9 and 10 and all wiring (gate, review, crew, events, commands, the reviewer's prompt) are a second part, after HANDOFF-0145 lands. No existing module was edited.

## What each check does
Each lives in its own module under `kgme/checks/` and returns findings that name a file, a line, the function and the reason. A diff is a list of files with their text before and after.

| item | module | refuses |
|---|---|---|
| 1 | `acceptance.py` | a close where an acceptance line has no result, a failed one, or neither a command nor a named judge |
| 2 | `unsafe_calls.py` | `shell=True` and other shell calls, a subprocess call with no timeout, an exit code nobody reads, `os.walk` with no `onerror` |
| 3 | `outputs.py` | an Output that is missing or empty, and an Outputs folder the diff put nothing in |
| 4 | `live_state.py` | a test that opens the real `kgme.toml`, ledger or a reader page |
| 5 | `plan.py` | a task whose acceptance command its level refuses or needs a shell, or that names a file neither existing nor in Outputs |
| 6 | `intents.py` | an outcome event with no `ref`, or whose `ref` is not an intent; also code that builds one |
| 7 | `comments.py` | an added comment, docstring or loose string, except lines a tool reads |
| 8 | `situations.py` | one of the five situations with no added test marked for it |

`change.py`, `syntax.py`, `places.py` and `command.py` are shared helpers. Exceptions are the named entries of `ALLOWED` in `exceptions.py`. There is one today: `tests/test_live_config.py` may read the live config.

Old code is not judged. A finding counts when the diff touches its lines, or when the diff causes it, such as deleting the line that read an exit code. Python that does not parse is refused by the checks that read it.

## The replay (acceptance step 2)
The ten most recent landed code diffs, plus four older ones chosen because they are large or touch the ledger and config. Each was read from git as merge base to branch head, the two commits named in the table. The script is scratch and not in this diff; the commits are enough to run the checks on the same diffs again.

| handoff | diff | 2 unsafe | 3 outputs | 4 live | 5 plan | 6 intent |
|---|---|---|---|---|---|---|
| 0144 | `cf38bf9..c1d71b4` | 0 | 0 | 0 | 0 | 0 |
| 0142 | `d440d83..52c61fb` | 0 | 0 | 0 | 0 | 1 |
| 0126 | `04f40dd..b666ec4` | 2 | 0 | 0 | 0 | 0 |
| 0133 | `5fc4297..d60f85c` | 0 | 0 | 0 | 0 | 0 |
| 0141 | `9f0648a..07652aa` | 0 | 0 | 0 | 0 | 0 |
| 0128 | `5fc4297..c35d60c` | 1 | 0 | 0 | 1 | 0 |
| 0134 | `b97ad58..ff2a882` | 1 | 0 | 0 | 0 | 0 |
| 0129 | `c8a58e4..6f3a70e` | 0 | 2 | 0 | 0 | 0 |
| 0137 | `d4820c0..b1ee198` | 0 | 0 | 0 | 0 | 0 |
| 0119 | `1a11673..2359527` | 0 | 0 | 0 | 2 | 0 |
| older: 0107 | `863c0b6..0e9c8d8` | 0 | 0 | 1 | 0 | 2 |
| older: 0079 | `0b0f2ad..5cfc5eb` | 2 | 0 | 0 | 13 | 0 |
| older: 0103 | `cace528..50786e4` | 7 | 0 | 0 | 0 | 0 |
| older: 0073 | `7dc16fc..2a090b8` | 4 | 1 | 0 | 3 | 0 |

- **Check 2: 17 hits, no false alarm by the rule.** 16 are in tests. The one in the engine is `make check` run with no timeout (`kgme/review_io.py`).
- **Check 3: 3 hits.** 0129 promised eval fixtures and landed none. It also landed with no report, which came the next day by design, so a close before that would have been refused. 0073 landed an empty `lessons.md`: right by the rule, harmless in fact.
- **Check 4: 1 hit, right.** A test in 0107 read the live `kgme.toml`.
- **Check 5: 19 hits, all false alarms, and they say little about real plans.** Plans are not in git, so each acceptance command in the handoff stood in for a task, with the handoff's What as its description. 7 hits are commands the conductor runs, not a builder. 12 are six files of the Hermes repository named in 0079's text, counted once per command. A real plan that names another repository's files would be refused the same way.
- **Check 6: 3 hits, right.** The ledger lines these diffs added were also checked: none broke the rule.

The first replay also showed five kinds of false alarm that are now fixed, each held by a test: a dotted name read as a file, a renamed function bringing old findings back, a wrapper that passes its caller's arguments on, one function's variable read as another's, and `logs/scratch/` as an Output.

These diffs had already passed review, so the replay shows false alarms well. It does not show how many past blocking findings the checks would have caught.

## Existing code that breaks a rule
Listed, not fixed. None of it is refused until a diff touches it.

**Unsafe calls: 238 in 64 files.** In the engine, by line. T is no timeout, E an unread exit code, W `os.walk` with no `onerror`.

| file | lines |
|---|---|
| `kgme/agent_score_io.py` | T 187 |
| `kgme/atlas_read.py` | T 37, 185; W 107, 157 |
| `kgme/cheap.py` | T 113, 130, 140, 141, 142, 144, 145, 198, 199 |
| `kgme/crew_io.py` | T 338 |
| `kgme/crew_resume_io.py` | T 224 |
| `kgme/ledger.py` | T 57 |
| `kgme/loop.py` | T 351, 456, 470; E 351, 439, 456, 470 |
| `kgme/mods.py` | E 113 |
| `kgme/review_io.py` | T 139, 180 |
| `kgme/roles_io.py` | T 38, 59 |
| `kgme/roles_run.py` | T 225 (the agent run itself) |
| `kgme/session_read.py` | T 121, 155; E 39 |
| `kgme/sync_git.py` | T 61 (after the process was killed) |
| `kgme/vault.py` | T 86, 125, 130, 158, 172 |
| `kgme/workspace.py` | T 157; W 211, 226 |

In the tests, by line:

| file | lines |
|---|---|
| `tests/cheaptools.py`, `committools.py`, `fencetools.py` | T 85; T 26; T 134 |
| `tests/roletools.py`, `sessiontools.py`, `synctools.py` | T 31; T 33; T 39 |
| `tests/fixtures/loop/builder_stub.py` | T 77, 90, 91, 103, 171 |
| `tests/footer_check.py` | E 135 |
| `tests/station_equivalence.py` | T 58, 66, 110, 134 |
| `tests/policy/test_agents_adapters.py` | T and E 55, 62, 73, 74, 76, 124, 165 |
| `tests/policy/test_agents_cheap.py` | T 55, 74, 87, 105, 185 to 189, 198 |
| `tests/policy/test_agents_codex_builder.py` | T 105 |
| `tests/policy/test_agents_guard.py` | T 45 |
| `tests/policy/test_agents_sessions.py` | T 113, 114, 121; E 121 |
| `tests/test_approve.py`, `test_atlas.py`, `test_audit_ids.py` | T 23; T 172; T 63 |
| `tests/test_atlas_slice.py`, `test_caps.py`, `test_capture_replace.py` | T 29, 40; T 131; T 241 |
| `tests/test_cheap.py`, `test_coherence.py`, `test_daily.py` | T 121, 122; T 225, 235; T 240 |
| `tests/test_crew_integration_diff.py` | T 52, 53, 71, 83, 97; E 83, 97 |
| `tests/test_crew_resume.py` | T 61, 63, 211, 229, 459 |
| `tests/test_crew_run.py` | T 131, 132, 133, 170, 171, 244, 253, 266, 275, 278, 316, 462; E 244, 253, 266, 275, 278 |
| `tests/test_crew_trial_tree.py`, `test_crew_vendor.py` | T 18; T 29, 31, 33, 34, 36, 42 |
| `tests/test_guard_fallback.py`, `test_handoff_open.py`, `test_ledger.py` | T 75; T 41; T 255 |
| `tests/test_hermes_fence.py`, `test_hermes_fence_install.py`, `test_hermes_fence_pinned.py` | T 212, 241, 244; T 141; T 179 |
| `tests/test_land.py` | T 46, 145, 321, 469, 541, 656; E 469 |
| `tests/test_lint_scope.py` | T 34, 35, 65, 66 |
| `tests/test_loop.py` | T 65, 66, 67, 70, 71, 191, 247, 742, 748, 757; E 191, 247, 757 |
| `tests/test_loop_codex.py` | T 61, 62, 63, 133; E 133 |
| `tests/test_loose_route.py` | T 155, 277, 280, 289, 292, 320, 328, 331, 355, 362; E 277, 280, 289, 292, 320, 328, 331, 355, 362, 369 |
| `tests/test_merge.py`, `test_move_home.py` | T 45, 254, 498, 910; T 41 |
| `tests/test_merge_vendor.py` | T 31, 38, 62, 73, 80, 148, 151, 157, 170, 220 |
| `tests/test_paths_worktree.py` | T 31, 55, 90, 102, 223 |
| `tests/test_session.py`, `test_status.py` | T 279, 280, 318, 319; T 212 |
| `tests/test_sync.py`, `test_sync_guards.py` | T 211, 246, 247, 264, 277; T 80 |
| `tests/test_workspace.py` | T 43, 44, 45, 62, 65, 67, 103; E 62, 65, 67, 103 |
| `tests/test_workspace_vendor.py` | T 32, 72, 73 |

**Outcomes that name no intent: 7 places.** `kgme/diff_lane.py` 172 and 183, `kgme/hooks/pre_tool_guard.py` 242, `kgme/picker_io.py` 80, `kgme/streams.py` 104 and 199, `kgme/workspace.py` 283. Of December's 9,193 ledger lines, 10 break the rule: 7 from workspace quarantines, 3 from the picker. **Part two must settle these before the event validator refuses them,** or a quarantine would fail to record itself.

**Comments and docstrings: 2,191 in 214 files** (`kgme` 1,275, `tests` 828, `control` 34, `cockpit` 29, `skills` 17, `jobs` 4, `mods` 4). ADR-034 decision 7 leaves these to a script. Vendored code is skipped.

**Tests tied to live state: none** beyond the one listed exception.

## Choices to know about
- **An acceptance line needs a stated result.** Code accepts `passes`, `is green`, `succeeds`, `exits N`, and `` prints `X` ``. Anything else needs `(judge: <name>)` at the end of the line. Most past handoffs have a second line that would need that mark, including step 2 of this one.
- **A plan may name a file that an earlier task delivers,** when it is `after` that task.
- **The level is checked for Claude tasks only.** A Codex builder has no such command list.
- **The marker for item 8 is `@pytest.mark.situation("<name>")`,** with `several-steps`, `malformed-input`, `input-path`, `current-folder` or `longest-names`. Part two must register it in `pyproject.toml`.
  Until then pytest prints three "unknown mark" warnings for the marked tests of this diff.
- **A judged line closes with no verdict on record.** The mark says who judges it, which is what the handoff asks. A recorded failure is refused. Whether a missing verdict should also stop the close is for part two.

## Gaps
- **Check 2** does not follow a process kept on an object, or a helper such as `run_git` whose caller drops the result. `asyncio` subprocesses and `Path.walk` are not judged.
- **Check 8** does not count `mkdir`, or `.write(` on a file already open, as a write.
- **Check 4** follows paths inside one file. An imported root is known only when it is named `ROOT` or `REPO`. A command line that reads a live file is not seen.
- **Check 7** reads Python fully. In shell, JavaScript, TypeScript and CSS it sees only lines that start with a comment mark, and it reads no other language.
- **Check 3** calls an Output missing when the handoff names it in order to delete it. That needs a named exception.
- **Check 1** judges the results it is given. Tying a result to the exact tree it ran on belongs to the runner, in part two.

## How it was tested
138 tests, 24 for item 1 in `tests/test_accept.py` and 114 for items 2 to 8 in `tests/test_checks.py`, each check with planted cases refused and clean ones passed. Only items 4, 5 and 8 ran red with their modules absent. The first run of item 1 was red on a parser bug, then green. Items 2, 3, 6 and 7 were written before their tests, so for those the planted cases are the only proof.

The first review cycle (AUDIT-0420) blocked on one point: the tests of item 1 sat in `tests/test_accept.py`, which was not in this task's Outputs. The conductor ruled that advisory on 2026-12-25, because HANDOFF-0147 names the file, so the tests of item 1 are there and only there. `tests/test_checks.py` is 436 lines, still over ADR-015's 300.

`make check` in this sandbox passed lint and formatting, then failed on tests across the suite. The failures I saw were in the server tests, which need a network the sandbox denies. The review runs the same gate outside it.

## How to check it
`uv run --frozen pytest -q tests/test_checks.py tests/test_accept.py`

## How to remove it
Delete `kgme/checks/`, `tests/test_checks.py` and `tests/test_accept.py`. Nothing else imports them.
