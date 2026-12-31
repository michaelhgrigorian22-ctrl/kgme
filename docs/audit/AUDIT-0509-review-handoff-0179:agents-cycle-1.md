---
id: AUDIT-0509
type: report
status: final
handoff: HANDOFF-0179:agents
author: codex
source: inferred
sources: ["HANDOFF-0179:agents", "staged diff sha256 236881dd87a0d6ad27c37f22e699d2b872ee93773382ce68ecd2f51387c31832"]
tier: 2
created: 2026-12-30T21:49:11-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0179:agents, cycle 1

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `236881dd87a0d6ad27c37f22e699d2b872ee93773382ce68ecd2f51387c31832`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/commands/lint.py:66 | `check_tree` runs only when `CLAUDE.md` is a file. Item 4 of What allows `CLAUDE.md` to be absent after the swap. In that state `kgme lint` silently skips every coherence check, including `check_constitution`, so a regular `docs/CLAUDE.md` passes. The "absent" and "regular below" tests call `check_tree` directly and never exercise this gate. The planned swap keeps the link, the file is outside this task's Outputs, and the report names the line. | In a follow-up, or before anyone removes the link, run the gate when either name exists, and add a `kgme lint` test with `CLAUDE.md` absent. |
| F2 | advisory | kgme.toml:79 | Item 3 of What is not in the live config. The builder's reason holds: `tests/test_live_config.py:148` requires an `Edit(...)` deny in `.claude/settings.json` for every live human path, and that file is outside Outputs. Today the guard covers the link through `CLAUDE.md`, and `check_constitution` blocks a swap that lacks the line. The handoff describes the swap as "one line", but the report shows it takes four edits in one commit. | Carry the four edits from the report into the swap line Michou runs, and record item 3 of What as open until then. |
| F3 | advisory | kgme/coherence.py:312 | The file is now about 358 lines, against ADR-015's "under ~300". It was already over before this diff, and `check_constitution` adds to it. | Split the file along its seams in a later change, for example by moving the path checks into their own module. |
| F4 | advisory | tests/test_coherence.py:241 | `write_staged_into` stages only `--diff-filter=ACM`. The swap is a type change (`T`) for both files, so during the swap commit the fresh-clone test checks the old layout, not what the commit will hold. The report's after-swap list leaves this out. | When the swap is prepared, add `T` to the filter and have the helper recreate symlinks from the index mode instead of writing the target text as bytes. Adding `T` alone would write a regular file. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/commands/lint.py:66 | `check_tree` runs only when `CLAUDE.md` is a file. Item 4 of What allows `CLAUDE.md` to be absent after the swap. In that state `kgme lint` silently skips every coherence check, including `check_constitution`, so a regular `docs/CLAUDE.md` passes. The "absent" and "regular below" tests call `check_tree` directly and never exercise this gate. The planned swap keeps the link, the file is outside this task's Outputs, and the report names the line. | In a follow-up, or before anyone removes the link, run the gate when either name exists, and add a `kgme lint` test with `CLAUDE.md` absent. |
| F2 | advisory | kgme.toml:79 | Item 3 of What is not in the live config. The builder's reason holds: `tests/test_live_config.py:148` requires an `Edit(...)` deny in `.claude/settings.json` for every live human path, and that file is outside Outputs. Today the guard covers the link through `CLAUDE.md`, and `check_constitution` blocks a swap that lacks the line. The handoff describes the swap as "one line", but the report shows it takes four edits in one commit. | Carry the four edits from the report into the swap line Michou runs, and record item 3 of What as open until then. |
| F3 | advisory | kgme/coherence.py:312 | The file is now about 358 lines, against ADR-015's "under ~300". It was already over before this diff, and `check_constitution` adds to it. | Split the file along its seams in a later change, for example by moving the path checks into their own module. |
| F4 | advisory | tests/test_coherence.py:241 | `write_staged_into` stages only `--diff-filter=ACM`. The swap is a type change (`T`) for both files, so during the swap commit the fresh-clone test checks the old layout, not what the commit will hold. The report's after-swap list leaves this out. | When the swap is prepared, add `T` to the filter and have the helper recreate symlinks from the index mode instead of writing the target text as bytes. Adding `T` alone would write a regular file. |

## Verdict
PASS

## Notes
- **Reviewed patch:** sha256 prefix `236881dd87a0d6ad`, matching the `.sha` file beside it. I did not recompute the hash, and I ran no tests or other commands.
- **Acceptance coverage:** each bullet under "Tests, red first" has a case in `tests/test_constitution.py`.
  - The builder-edit refusal was green before the change, as the report says.
  - Acceptance item 1 (`make check`) is left to the full check. The report says several tests could not run in the builder's sandbox.
  - Item 2 is the report's after-swap list. F4 is one omission from it.
  - Item 3 belongs to the conductor, after the swap.
- **Readers of the text:** I searched the Python code for `CLAUDE.md` and found no other reader that would take the link's target as the constitution.
- **Two differing regular files:** `kgme lint` ends in an uncaught `ValueError` instead of printing a finding line. It still fails and gives the reason, and the report lists this as a known limit.
- **Stale docstring:** the module docstring of `kgme/coherence.py` still says "four checks", and there are now five.
