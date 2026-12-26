---
id: AUDIT-0420
type: report
status: final
handoff: HANDOFF-0147:checks
author: codex
source: inferred
sources: ["HANDOFF-0147:checks", "staged diff sha256 fce00832e59146999613e572a8d66f08feaf9c3a3a0cb1c6da411754f2d5e0bb"]
tier: 2
created: 2026-12-25T15:20:54-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0147:checks, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `fce00832e59146999613e572a8d66f08feaf9c3a3a0cb1c6da411754f2d5e0bb`. Verdict **BLOCK**: blocking 1, transient 1, cosmetic 2, advisory 7 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | tests/test_accept.py:1 | The diff adds a 114-line file outside the task's stated Outputs (`kgme/checks/`, `tests/test_checks.py`, the report). `crew.merge_gate` (kgme/crew.py:385-387) refuses any changed path outside them, so the branch cannot merge. The task's acceptance command also never runs these 24 tests, so item 1 has no evidence inside this task's measure. | Either the conductor adds `tests/test_accept.py` to the task's Outputs and acceptance command (recommended, since the handoff names the file), or the builder moves the item 1 cases into `tests/test_checks.py`. |
| F2 | advisory | kgme/checks/acceptance.py:133 | A line marked `(judge: <name>)` closes with no result on record; `tests/test_accept.py:44-46` asserts this for line 3. The handoff's "no result" clause can be read as covering command lines only, so this is not held as wrong output. But `JUDGED_FAILED` already assumes judges record verdicts, which makes an absent verdict indistinguishable from a pass. | Part two's runner decides whether a judged line needs a recorded pass, and the choice goes in the report. |
| F3 | advisory | tests/test_checks.py:1 | The file is 412 lines against ADR-015's roughly 300. Every module under `kgme/checks/` is within it (largest 183). | Split along the check seams in part two, once the task's Outputs allow more than one test file. |
| F4 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:136 | The diff's own parsers (`parse_acceptance`, `parse_line`, `syntax.parse` calling `ast.parse`) trip item 8 with no marked test. The report lists this but neither fixes it nor excepts it by name, which the handoff asks for. No `--strict-markers` is configured, so an unregistered marker would only warn. | Add `@pytest.mark.situation("malformed-input")` to the existing bad-input tests now, or add a named exception; register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:146 | Red-first held for items 4, 5 and 8 only; items 2, 3, 6 and 7 were written before their tests, as the report says. The task's "red before" is met only trivially, because the package is absent on the base commit. | None possible after the fact; the integration review should weigh those four on their planted cases. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:148 | `make check` (acceptance item 1) is not shown green: the builder's sandbox failed on server tests that need a network. I could not run it either, since this sandbox is read-only. | Run `make check` outside the sandbox before the merge. |
| F7 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:36 | The replay table for acceptance step 2 is present and says which checks fired, but the script that produced it is not in the diff. The counts (17, 3, 1, 19, 3) cannot be regenerated, against ADR-041 §2. | Keep the replay as a command in part two, or name the scratch path and its sha in the report. |
| F8 | advisory | kgme/checks/plan.py:10 | `plan.py` imports `Task` from `kgme.crew` at module top, and part two wires the plan check into `kgme/crew.py`. A top-level import there would be circular. | In part two, import lazily in `crew.py` or pass tasks structurally. |
| F9 | cosmetic | kgme/checks/comments.py:53 | Comment findings always carry `where="<module>"`, even inside a function. The report (line 19) says every finding names the function, and a named exception cannot target one function's comment. | Resolve the enclosing function from the line, or correct the report's sentence. |
| F10 | cosmetic | kgme/checks/places.py:105 | `Places.named(self, node, read)` leaves `read` unannotated, and `change.spot` types `node` as `object` while reading `.lineno`. ADR-015 asks for type hints on public functions. | Annotate `read` as `Callable[[ast.AST], set[str]]` and `node` as `ast.AST`. |
| F11 | advisory | kgme/checks/situations.py:102 | Several-steps detection misses `open(..., "w")`, `.write(` and `Path.mkdir`, and the report's Gaps section does not list this. Check 2 likewise misses `asyncio.create_subprocess_exec` and `Path.walk`. | Add these to the Gaps section, or to the lists in part two. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | tests/test_accept.py:1 | The diff adds a 114-line file outside the task's stated Outputs (`kgme/checks/`, `tests/test_checks.py`, the report). `crew.merge_gate` (kgme/crew.py:385-387) refuses any changed path outside them, so the branch cannot merge. The task's acceptance command also never runs these 24 tests, so item 1 has no evidence inside this task's measure. | Either the conductor adds `tests/test_accept.py` to the task's Outputs and acceptance command (recommended, since the handoff names the file), or the builder moves the item 1 cases into `tests/test_checks.py`. |
| F2 | advisory | kgme/checks/acceptance.py:133 | A line marked `(judge: <name>)` closes with no result on record; `tests/test_accept.py:44-46` asserts this for line 3. The handoff's "no result" clause can be read as covering command lines only, so this is not held as wrong output. But `JUDGED_FAILED` already assumes judges record verdicts, which makes an absent verdict indistinguishable from a pass. | Part two's runner decides whether a judged line needs a recorded pass, and the choice goes in the report. |
| F3 | advisory | tests/test_checks.py:1 | The file is 412 lines against ADR-015's roughly 300. Every module under `kgme/checks/` is within it (largest 183). | Split along the check seams in part two, once the task's Outputs allow more than one test file. |
| F4 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:136 | The diff's own parsers (`parse_acceptance`, `parse_line`, `syntax.parse` calling `ast.parse`) trip item 8 with no marked test. The report lists this but neither fixes it nor excepts it by name, which the handoff asks for. No `--strict-markers` is configured, so an unregistered marker would only warn. | Add `@pytest.mark.situation("malformed-input")` to the existing bad-input tests now, or add a named exception; register the marker in part two. |
| F5 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:146 | Red-first held for items 4, 5 and 8 only; items 2, 3, 6 and 7 were written before their tests, as the report says. The task's "red before" is met only trivially, because the package is absent on the base commit. | None possible after the fact; the integration review should weigh those four on their planted cases. |
| F6 | transient | docs/audit/2026-12-25-checks-before-reviewers.md:148 | `make check` (acceptance item 1) is not shown green: the builder's sandbox failed on server tests that need a network. I could not run it either, since this sandbox is read-only. | Run `make check` outside the sandbox before the merge. |
| F7 | advisory | docs/audit/2026-12-25-checks-before-reviewers.md:36 | The replay table for acceptance step 2 is present and says which checks fired, but the script that produced it is not in the diff. The counts (17, 3, 1, 19, 3) cannot be regenerated, against ADR-041 §2. | Keep the replay as a command in part two, or name the scratch path and its sha in the report. |
| F8 | advisory | kgme/checks/plan.py:10 | `plan.py` imports `Task` from `kgme.crew` at module top, and part two wires the plan check into `kgme/crew.py`. A top-level import there would be circular. | In part two, import lazily in `crew.py` or pass tasks structurally. |
| F9 | cosmetic | kgme/checks/comments.py:53 | Comment findings always carry `where="<module>"`, even inside a function. The report (line 19) says every finding names the function, and a named exception cannot target one function's comment. | Resolve the enclosing function from the line, or correct the report's sentence. |
| F10 | cosmetic | kgme/checks/places.py:105 | `Places.named(self, node, read)` leaves `read` unannotated, and `change.spot` types `node` as `object` while reading `.lineno`. ADR-015 asks for type hints on public functions. | Annotate `read` as `Callable[[ast.AST], set[str]]` and `node` as `ast.AST`. |
| F11 | advisory | kgme/checks/situations.py:102 | Several-steps detection misses `open(..., "w")`, `.write(` and `Path.mkdir`, and the report's Gaps section does not list this. Check 2 likewise misses `asyncio.create_subprocess_exec` and `Path.walk`. | Add these to the Gaps section, or to the lists in part two. |

## Verdict

BLOCK, 1 blocking finding open (F1).

## Notes

- **Reviewed patch:** sha256 prefix `fce00832e5914699`, matching the `.sha` file. Nothing was run; every finding is from reading.
- **Scope disposition verified:** items 9 and 10 and all wiring are absent, no existing module is edited, and nothing imports `kgme/checks/`. I raised nothing against their absence.
- **Docstrings:** the review prompt still asks for them, but ADR-034 (accepted) forbids them and tells reviewers not to ask. The diff has none and no comments beyond one bare `# fmt: skip`; I raised nothing.
- **ADR-015 otherwise holds:** no `TODO`, no `shell=True` outside planted test strings, no subprocess, no new dependency, and no disk, network or process effect in `kgme/checks/`.
- **ADR-016:** every test carries `@pytest.mark.blocking`, and `Finding.cls` defaults to `blocking`.
- **Test count:** the report's 135 matches my count from the patch, 111 in `tests/test_checks.py` and 24 in `tests/test_accept.py`.
- **Coverage of items 1 to 8:** each has at least one planted case refused and one clean case passed. Item 1's cases sit only in the file F1 is about.
- **Check 4 clean case that looks wrong but is not:** `config.config_path().read_text()` passes because `tests/conftest.py:22` points `config_path` at the fixture. `tests/test_config_scan.py` already scans for the same rule, so part two will have two scanners to reconcile.
- **Part two dependency the report flags:** seven engine call sites and 10 of December's 9,193 ledger lines write an outcome with no intent. These must be settled before the event validator refuses them, or a workspace quarantine would fail to record itself.
