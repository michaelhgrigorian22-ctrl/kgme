---
id: AUDIT-0448
type: report
status: final
handoff: HANDOFF-0160:launcher
author: codex
source: inferred
sources: ["HANDOFF-0160:launcher", "staged diff sha256 d21b669b3b9c815f624aaaa86722bb2a291a5a99923528e6ffb0988a02c8241c"]
tier: 2
created: 2026-12-25T19:35:47-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0160:launcher, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `d21b669b3b9c815f624aaaa86722bb2a291a5a99923528e6ffb0988a02c8241c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:182 | `opened_lines` counts covering lines only in the main checkout's deny list and only in the plain form `Edit(/folder/...)`. A covering line of another form (`Edit(**/*.md)`), or one in the level template's own deny list, still denies the path, yet the start note records `opened`. The path stays closed, so this is safe, but the record misstates it. Neither exists today: `loose.json` has no deny list and `.claude/settings.json` holds only plain `Edit(/...)` lines. | Count covering lines over the merged list, and record `opening_error` when a line of another form could cover the path. |
| F2 | advisory | kgme/session.py:163 | The launcher calls `pre_tool_guard._read_path_problem` and `_read_handoff_problem`, private names of the live guard. A rename there raises `AttributeError`, which neither `read_opening` nor `run_session` catches, so the launch dies with a traceback. It fails closed. The report discloses this; the fix needs `kgme/hooks/pre_tool_guard.py`, which is outside the Outputs. | In a later handoff, give the two functions public names, or add `AttributeError` to the doubt list so the launch keeps the full deny list. |
| F3 | advisory | kgme/session.py:1 | The file grows from about 364 to 416 lines against ADR-015's limit of about 300. The report discloses it; a new module needs its own Output. | Add a line to `docs/DEBT.md` through a later handoff; move `read_covered`, `read_opening_problem` and `read_opening` to a module of their own. |
| F4 | advisory | kgme/session.py:142 | While a path is open, a page created after launch under the freed line (`docs/new.md`) has no deny line. The guard refuses it to the file tools, and a test shows that. A program started from Bash is held only by the sandbox, whose working-directory residual of 2026-10-21 is on record, and by the merge gate. The handoff's item 1 asks for exactly this design, and the report states the gap first. | Measure in a live cell whether the sandbox stops a Bash-created `docs/*.md` in a workspace, and record the result in `docs/DEBT.md`. |
| F5 | advisory | kgme/rules_io.py:261 | A role that names topics now starts without rules on a broken page, where it used to be refused. This follows item 4 ("as for a missing page") and the report discloses it, but it is a move from fail-closed to fail-open for such roles. | None in this diff. For the weekly review: decide whether a role that names topics should refuse when `rules_error` is set. |
| F6 | cosmetic | kgme/checks/stale_rule.py:48 | `pattern_problem` calls `space_problem(pattern)` twice. | Bind the result once. |
| F7 | cosmetic | docs/audit/2026-12-25-rules-page-in-place.md:61 | "How to check it" gives `pytest -q tests -k "..."`, not the task's acceptance command. | Use `uv run --frozen pytest -q tests/test_rules_in_place.py tests/test_rules.py tests/test_stale_rule.py`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/session_logic.py:182 | `opened_lines` counts covering lines only in the main checkout's deny list and only in the plain form `Edit(/folder/...)`. A covering line of another form (`Edit(**/*.md)`), or one in the level template's own deny list, still denies the path, yet the start note records `opened`. The path stays closed, so this is safe, but the record misstates it. Neither exists today: `loose.json` has no deny list and `.claude/settings.json` holds only plain `Edit(/...)` lines. | Count covering lines over the merged list, and record `opening_error` when a line of another form could cover the path. |
| F2 | advisory | kgme/session.py:163 | The launcher calls `pre_tool_guard._read_path_problem` and `_read_handoff_problem`, private names of the live guard. A rename there raises `AttributeError`, which neither `read_opening` nor `run_session` catches, so the launch dies with a traceback. It fails closed. The report discloses this; the fix needs `kgme/hooks/pre_tool_guard.py`, which is outside the Outputs. | In a later handoff, give the two functions public names, or add `AttributeError` to the doubt list so the launch keeps the full deny list. |
| F3 | advisory | kgme/session.py:1 | The file grows from about 364 to 416 lines against ADR-015's limit of about 300. The report discloses it; a new module needs its own Output. | Add a line to `docs/DEBT.md` through a later handoff; move `read_covered`, `read_opening_problem` and `read_opening` to a module of their own. |
| F4 | advisory | kgme/session.py:142 | While a path is open, a page created after launch under the freed line (`docs/new.md`) has no deny line. The guard refuses it to the file tools, and a test shows that. A program started from Bash is held only by the sandbox, whose working-directory residual of 2026-10-21 is on record, and by the merge gate. The handoff's item 1 asks for exactly this design, and the report states the gap first. | Measure in a live cell whether the sandbox stops a Bash-created `docs/*.md` in a workspace, and record the result in `docs/DEBT.md`. |
| F5 | advisory | kgme/rules_io.py:261 | A role that names topics now starts without rules on a broken page, where it used to be refused. This follows item 4 ("as for a missing page") and the report discloses it, but it is a move from fail-closed to fail-open for such roles. | None in this diff. For the weekly review: decide whether a role that names topics should refuse when `rules_error` is set. |
| F6 | cosmetic | kgme/checks/stale_rule.py:48 | `pattern_problem` calls `space_problem(pattern)` twice. | Bind the result once. |
| F7 | cosmetic | docs/audit/2026-12-25-rules-page-in-place.md:61 | "How to check it" gives `pytest -q tests -k "..."`, not the task's acceptance command. | Use `uv run --frozen pytest -q tests/test_rules_in_place.py tests/test_rules.py tests/test_stale_rule.py`. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `d21b669b3b9c815f`, matching the `.sha` file. I ran nothing; the sandbox is read-only, so the red-before and green-after claim rests on the report (51 new cases red first, 12 byte-for-byte cases green on both sides by design).
- **Item 1, launcher:** with no swaps, `carry_policy` builds the same list and the same digest as the old expression.
  - A git failure cannot silently open a folder: `run_git` defaults to `check=True` and raises `CalledProcessError`, which `read_opening` catches and turns into the full deny list.
  - `covers` folds case and checks parents, so it covers at least what a gitignore-style match of the same line covers. Lines with `?`, `[` or a leading `*` are never swapped.
  - The listing includes untracked and ignored files, from both the main checkout and the workspace.
  - `memory/` is excluded before any other check. The report's eight replacement lines match the `docs/*.md` files on disk.
- **Items 2 to 5:**
  - **Held rules:** `is_held` is called only by `write_rule`, never by `parse`, so the wider held list cannot stop the existing page from parsing.
  - **Stale patterns:** both "Replaced wording" patterns in `docs/audit/2026-12-25-current-rules.md` pass the new space check by my reading, and a test holds the same two strings.
  - **Broken page:** `session_read.read_rules` already catches `ValueError`, so it reaches `rules_error` with no change outside the Outputs.
  - **Role field:** `rules` joins `OPTIONAL`; `roles_run.read_topics` already checks its type.
- **Disposition verified:** `docs/rules.md` is not in the diff, and the report says so first. Acceptance lines 2 and 3 of the handoff are therefore unmet here and belong to HANDOFF-0161 and the integration review.
- **Docstrings:** the brief asks me to judge docstrings, but ADR-034 (accepted) says a reviewer no longer asks for them. I raised no finding on the new functions having none.
- **Scope of the opening:** it is generic. Any human path outside `memory/` that both the task and the open handoff name exactly is opened, including `CLAUDE.md`, `kgme.toml` and files under `control/` or `.claude/`. That matches the guard's rule from HANDOFF-0148; a handoff's Outputs are now the only fence for those files in a loose run.
- **Effects and dependencies:** no `shell=True`, no TODO, no new dependency. The one subprocess goes through `run_git` as an argument list. The new effects are named `read_*` in `session.py`, and the new logic in `session_logic.py` imports only the guard's pure half.
