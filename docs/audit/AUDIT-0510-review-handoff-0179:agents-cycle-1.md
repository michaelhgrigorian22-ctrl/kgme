---
id: AUDIT-0510
type: report
status: final
handoff: HANDOFF-0179:agents
author: codex
source: inferred
sources: ["HANDOFF-0179:agents", "staged diff sha256 236881dd87a0d6ad27c37f22e699d2b872ee93773382ce68ecd2f51387c31832"]
tier: 2
created: 2026-12-30T21:50:40-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0179:agents, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `236881dd87a0d6ad27c37f22e699d2b872ee93773382ce68ecd2f51387c31832`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F5 | advisory | kgme/commands/lint.py:66 | The handoff's item 4 allows `CLAUDE.md` to be absent after the swap. In that layout `kgme lint` skips `check_tree` entirely, because line 66 still gates on `(base / "CLAUDE.md").is_file()`. The new `check_constitution` and its `human_paths` rule then never run, so the report's "it cannot be forgotten" holds only while the link exists. The "absent" test row passes because it calls `check_tree` directly. `lint.py` is outside this task's Outputs and the report names the line. | Have the swap handoff change the gate to ask `kgme.constitution` (either name regular), or require the swap to keep the link. |
| F6 | advisory | kgme/coherence.py:31 | `coherence.py` declares "Side effects: none" but now imports `kgme.constitution`, which imports `subprocess` and holds the git effects. It uses only the three name constants. ADR-015 says logic modules import nothing from the effects layer's dependencies. `constitution.py` also holds the pure `pick` beside `run_git` and `read_*`. | At the weekly review, move `FILE`, `LINK`, `NAMES` and `pick` to a pure home, or pass the names in from `vault`. |
| F7 | advisory | kgme/coherence.py:1 | The file is 358 lines after this diff (332 before), against ADR-015's limit of about 300. It was already over; the diff adds 26. | Split a check family out (handoffs and completed, or map and constitution) in a follow-up. |
| F8 | advisory | docs/audit/2026-12-30-agents-md-is-the-file.md:51 | The acceptance item 2 list gives one line per toy tree, not each assertion of the old name. Unlisted: `tests/test_cheap.py:149`, `tests/test_session.py:69`, `:340`, `:356`, `tests/test_rules.py:337`, the scratch-copy name at `tests/policy/test_agents_sessions.py:158` and `tests/test_loose_route.py:241`, and the import at `kgme/session.py:74`. All keep passing after the swap because their trees stay in today's layout. I found no unlisted place that breaks. | Add the lines to the report's "goes stale, still works" list, or state the one-line-per-tree rule there. |
| F9 | advisory | kgme/commands/lint.py:72 | Two regular files that differ make `read_coherence_inputs` raise `ValueError` outside lint's `try`, so `kgme lint` ends in a traceback, not a finding line or the exit 2 it gives other read errors. The report states this limit, and `lint.py` is outside Outputs. | Catch it with the other read errors when `lint.py:66` is changed (F1). |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/commands/lint.py:66 | The handoff's item 4 allows `CLAUDE.md` to be absent after the swap. In that layout `kgme lint` skips `check_tree` entirely, because line 66 still gates on `(base / "CLAUDE.md").is_file()`. The new `check_constitution` and its `human_paths` rule then never run, so the report's "it cannot be forgotten" holds only while the link exists. The "absent" test row passes because it calls `check_tree` directly. `lint.py` is outside this task's Outputs and the report names the line. | Have the swap handoff change the gate to ask `kgme.constitution` (either name regular), or require the swap to keep the link. |
| F2 | advisory | kgme/coherence.py:31 | `coherence.py` declares "Side effects: none" but now imports `kgme.constitution`, which imports `subprocess` and holds the git effects. It uses only the three name constants. ADR-015 says logic modules import nothing from the effects layer's dependencies. `constitution.py` also holds the pure `pick` beside `run_git` and `read_*`. | At the weekly review, move `FILE`, `LINK`, `NAMES` and `pick` to a pure home, or pass the names in from `vault`. |
| F3 | advisory | kgme/coherence.py:1 | The file is 358 lines after this diff (332 before), against ADR-015's limit of about 300. It was already over; the diff adds 26. | Split a check family out (handoffs and completed, or map and constitution) in a follow-up. |
| F4 | advisory | docs/audit/2026-12-30-agents-md-is-the-file.md:51 | The acceptance item 2 list gives one line per toy tree, not each assertion of the old name. Unlisted: `tests/test_cheap.py:149`, `tests/test_session.py:69`, `:340`, `:356`, `tests/test_rules.py:337`, the scratch-copy name at `tests/policy/test_agents_sessions.py:158` and `tests/test_loose_route.py:241`, and the import at `kgme/session.py:74`. All keep passing after the swap because their trees stay in today's layout. I found no unlisted place that breaks. | Add the lines to the report's "goes stale, still works" list, or state the one-line-per-tree rule there. |
| F5 | advisory | kgme/commands/lint.py:72 | Two regular files that differ make `read_coherence_inputs` raise `ValueError` outside lint's `try`, so `kgme lint` ends in a traceback, not a finding line or the exit 2 it gives other read errors. The report states this limit, and `lint.py` is outside Outputs. | Catch it with the other read errors when `lint.py:66` is changed (F1). |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `236881dd87a0d6ad`, matching the `.sha` file. Nothing was run: the sandbox is read-only, so the red-before and green-after of `tests/test_constitution.py` rests on the report's account and my reading of the code.
- **Item 3 disposition holds.** The live `kgme.toml:79` has no `AGENTS.md`. `tests/test_live_config.py:148` demands an `Edit(...)` deny for every live human path, `.claude/settings.json:53` holds only `Edit(/CLAUDE.md)`, and the handoff puts that file outside this build. So item 3 of What and acceptance item 1 cannot both hold here, and the handoff contradicts itself on this point.
- **The guard claim holds.** `guard.resolve_all` (`kgme/hooks/guard.py:89`) follows links before `is_human_path`, so today an edit naming `AGENTS.md` is judged as `CLAUDE.md`, which is listed. After the swap both names resolve to `AGENTS.md`, which the live list does not protect until the line lands. That is what the extra `human_paths` rule in `check_constitution` catches, subject to F1.
- **The swap must carry the `kgme.toml` line.** Item 3 of What remains unmet in the live file. The integration review and the swap step should treat it as owed.
- **Docstring disposition holds.** The three removed docstrings were false after the change, and the stale ones the report lists match the post-diff line numbers I checked in `coherence.py`, `loop.py`, `session_read.py` and `adapters/claude.py`.
- **Code read against item 1 of What.** The commit read uses `ls-tree` modes and `cat-file blob`, so a link's target is never returned as text. The disk read uses `lstat`. Neither file, or two that differ, raises a `ValueError` naming both.
- **Callers are intact.** `check_tree`'s new parameters sit before `cls`, and every existing caller passes `cls` by keyword. `check_map` defaults to the old name. The 10-tuple from `read_coherence_inputs` matches `check_tree`'s positional order. The constitution is added to `documents` once, first, as before.
- **Acceptance coverage.** Item 1 is the full check of the review, which this sandbox could not run. Item 2 is the report (F4). Item 3 is the conductor's, after the swap. Each bullet of "Tests, red first" has a test in `tests/test_constitution.py`; the report says the loop-mode edit refusal was green before and after, since the Outputs fence already held it.
- **ADR-015 otherwise.** `constitution.py` is 70 lines and the test file 228. Subprocess calls are argument lists with a timeout, and there is no `shell=True`, no TODO, no new dependency, and no comment or docstring in new code.


## Ids given by code

F1 is F5
F2 is F6
F3 is F7
F4 is F8
F5 is F9
