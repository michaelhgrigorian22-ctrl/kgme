---
id: AUDIT-0506
type: report
status: final
handoff: HANDOFF-0179
author: claude-code
source: inferred
sources: ["HANDOFF-0179", "kgme/constitution.py", "kgme/session_read.py", "kgme/vault.py", "kgme/coherence.py", "tests/test_constitution.py"]
tier: 2
created: 2026-12-30T21:36:00-07:00
period: 2026-12-30
---

# HANDOFF-0179: the code is right whichever of the two is the file

Every reader of the constitution now finds the regular file itself, so the swap no longer empties a `loose` run. **One line of item 3 is not in this build:** `AGENTS.md` in the live `human_paths` has to land with the swap (below). Acceptance item 3 is pending with the conductor, after the swap.

## What changed
- **`kgme/constitution.py`** picks the regular file of the two, in a commit by its mode in `git ls-tree`, on disk by `lstat`. Neither, or two that differ, is a `ValueError` naming both. Two with one text count as `AGENTS.md`. The committed text is read as bytes, so line endings survive.
- **Readers:** `read_committed_claude_md` and `read_carried_prompt`, and `read_coherence_inputs`. `carried` and the map and path findings name the regular file. `LIVE_SINGLE` no longer lists the constitution; it is added once, under its real name.
- **`check_constitution`** in `kgme/coherence.py`, called from `check_tree`, always `blocking`. It judges the index: once `AGENTS.md` is regular there, a root `CLAUDE.md` that is not a link to it, or a regular one in any folder, is a finding.
- **Prompts** in `kgme/loop.py` and `kgme/adapters/claude.py`, and the refusal in `read_handoff`, say `AGENTS.md`. No existing test asserted the old text.
- **Docstrings.** The `no-comment` check refuses a reworded docstring, so none is corrected. The three this change makes false are gone: `read_committed_claude_md`, `read_coherence_inputs`, `check_tree`. Those that only go stale at the swap are untouched and listed below.

## The line that waits for the swap
`test_every_live_human_path_has_its_edit_deny` (`tests/test_live_config.py:148`) wants an `Edit(...)` deny in `.claude/settings.json` for each live human path. With `AGENTS.md` added to `kgme.toml` it fails: `['Edit(/AGENTS.md)']` is missing. The handoff leaves that settings file out, so its item 3 and a passing `make check` cannot both hold in this build. I tried the line, saw the red, and took it out.
- **Nothing is open until then.** `AGENTS.md` is a link today, and the guard resolves it to `CLAUDE.md`, which is listed.
- **`tests/fixtures/config.toml` has the line,** so the guard is tested with it under both layouts.
- **It cannot be forgotten.** `check_constitution` has one rule the handoff does not ask for: once `AGENTS.md` is regular, a `human_paths` without it is `blocking`. The test above goes red if that line lands without the deny.

So the swap is four edits in one commit: the two files; `"AGENTS.md"` in `human_paths`; `"Edit(/AGENTS.md)"` beside `.claude/settings.json:53`; the regenerated `tests/policy/settings_fingerprints.json`.

## Tests, seen red first
With `kgme/constitution.py` written but used by nothing, 15 of 30 failed. The `loose` run under the new layout carried `AGENTS.md`, nine characters, where the text should be. Also red: CRLF lost under today's layout, the refusals, the guard with no handoff after the swap, the new check, the name in the findings, the prompts. The first reds of `carried` were the test's own missing settings; with that fixed and the old name put back for one run, it is red under the new layout only. The `human_paths` rule came later and was seen red with its condition off. The refusal of an edit in loop mode was green before and after: the Outputs fence already held it.

## After the swap (acceptance item 2)
Breaks, or stops protecting:
- `.claude/settings.json:53`: `Edit(/CLAUDE.md)` no longer covers the text. Keep it and add the other; `tests/policy/test_guard.py:30` asserts it.
- `tests/policy/settings_fingerprints.json:42`: the baseline needs the new line.
- `kgme/commands/lint.py:66`: the coherence, toolbox and skill checks run only if `CLAUDE.md` exists. With the link they run; if it is ever removed they are skipped in silence.
- `control/review/codex-builder-prompt.md:20`: `git show main:CLAUDE.md` will print `AGENTS.md`, the bug of this handoff in a prompt.

Goes stale, still works:
- `control/review/codex-builder-prompt.md:6`, `:13`, `:16` (it calls `AGENTS.md` the link); `control/hermes/kgme-conductor/SOUL.md:3`.
- `kgme/session.py:18`, `:95`, `:269` and `kgme/cheap.py:436`: comments, and the scratch copy of the carried prompt is still called `CLAUDE.md`. Docstrings: `kgme/session_logic.py:135`, `kgme/roles_run.py:5`, `kgme/coherence.py:11`, `:15`, `:21`, `:171`, `:222`, `:299`, `kgme/loop.py:295`, `:472`, `kgme/adapters/claude.py:6`, `kgme/session_read.py:6`, `:95`.
- The name `read_committed_claude_md`, used at `tests/policy/test_agents_sessions.py:159` and `tests/test_loose_route.py:242`.
- `tests/policy/test_agents_sessions.py:157`, `tests/policy/test_manifest.py:220`, `:241`, `tests/policy/test_loop_profile.py:28`: they name `CLAUDE.md` as the protected file.
- `tests/sessiontools.py:47`, `tests/test_conductor.py:46`, `:65`, `tests/test_roles_run.py:27`, `tests/test_rules.py:332`, `:348`, `tests/test_session.py:278`, `tests/test_guard_outputs.py:27`, `tests/test_rules_in_place.py:20`, `:26`: toy trees in today's layout, which stays supported.

Already names both: `kgme/land.py:20`, `kgme/checks/stale_rule.py:10`, `kgme/coherence.py` (`ROOT_FILES`), `tests/test_guard_decisions.py:229`.

Outside those folders, the constitution's own text calls `AGENTS.md` the link, and `skills/kgme-builder`, `skills/kgme-planner` and `skills/kgme-conductor` name `CLAUDE.md`.

## Known limits
- Two regular files that differ stop `kgme lint` with the `ValueError`, not with a finding line. It still fails and gives the reason.
- The check looks for the exact name `CLAUDE.md` in the index. An untracked one is not found.
- The builder's sandbox refuses `ruff`, `kgme lint`, `ps`, `git worktree add` and writes to the main checkout's test ledger, and the guard refuses a test file that names an env file. 14 tests of `tests/test_loop.py`, one each of `tests/test_adapters.py` and `tests/test_worker_lane.py`, and the five live cells of `tests/test_loose_route.py` failed here for that reason alone. The full check of the review runs them.
