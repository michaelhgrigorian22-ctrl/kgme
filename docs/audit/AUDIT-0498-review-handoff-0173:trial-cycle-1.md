---
id: AUDIT-0498
type: report
status: final
handoff: HANDOFF-0173:trial
author: codex
source: inferred
sources: ["HANDOFF-0173:trial", "staged diff sha256 bd7ee5bdd2ce6c9cd1dee53dd94622c48e3a826174857074a8b8d402084e3599"]
tier: 2
created: 2026-12-30T19:34:39-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0173:trial, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `bd7ee5bdd2ce6c9cd1dee53dd94622c48e3a826174857074a8b8d402084e3599`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_trial.py:68 | `path.is_symlink()` tests only the last component of the path. A prompt that sits under a linked folder passes, and the file can be swapped for a link between the check and `read_text` at line 75. The handoff's words ("a regular file and not a link") are met for the file itself, and the test covers that case. | Either compare `path.resolve()` with the absolute path, or open with `os.O_NOFOLLOW` and `fstat` the descriptor, if the link refusal is meant as a guard. |
| F2 | advisory | kgme/review_trial.py:88 | The named prompt may be any readable file, and its text becomes part of what is sent on both routes. `check_text` looks for the names of kept files in the text, not for where the rules came from. So a file under `memory/` or outside the repository would be sent if it held the two placeholders. This needs a deliberate cases file, and the handoff allows any relative or absolute path, so it is no fault against the task. | Decide at the weekly review whether the trial should refuse a prompt under `memory/`, a kept `logs/` path or a Tier 1 prefix, as it does for patches. |
| F3 | advisory | tests/test_review_trial.py:315 | The test file grows from 183 to 315 lines, past ADR-015's "about 300". | Move the prompt tests to their own file when the file is next touched. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_trial.py:68 | `path.is_symlink()` tests only the last component of the path. A prompt that sits under a linked folder passes, and the file can be swapped for a link between the check and `read_text` at line 75. The handoff's words ("a regular file and not a link") are met for the file itself, and the test covers that case. | Either compare `path.resolve()` with the absolute path, or open with `os.O_NOFOLLOW` and `fstat` the descriptor, if the link refusal is meant as a guard. |
| F2 | advisory | kgme/review_trial.py:88 | The named prompt may be any readable file, and its text becomes part of what is sent on both routes. `check_text` looks for the names of kept files in the text, not for where the rules came from. So a file under `memory/` or outside the repository would be sent if it held the two placeholders. This needs a deliberate cases file, and the handoff allows any relative or absolute path, so it is no fault against the task. | Decide at the weekly review whether the trial should refuse a prompt under `memory/`, a kept `logs/` path or a Tier 1 prefix, as it does for patches. |
| F3 | advisory | tests/test_review_trial.py:315 | The test file grows from 183 to 315 lines, past ADR-015's "about 300". | Move the prompt tests to their own file when the file is next touched. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `bd7ee5bdd2ce6c9c`, which matches the `.sha` file. I ran nothing: the sandbox is read-only, so the red-then-green claim rests on the report (32 failed before, 52 pass now). The count agrees with the file: 22 old tests and 30 new ones, plus the two duplicate cases the report says it removed.
- **What items 1 and 2:** `parse_top` refuses an unknown top-level key and a `prompt` that is not non-empty text. `read_named_prompt` refuses a missing file, a link, a non-regular file, non-UTF-8, an empty file and a missing placeholder. All of this runs before `read_cases`, so before any send. `test_a_bad_prompt_is_refused_before_any_send` covers eleven faults on both routes, with exit 2, nothing sent and empty stdout.
- **Placeholder check:** it uses `string.Template.get_identifiers`, the same grammar `render_prompt` substitutes with. `${PRIOR_FINDINGS}` counts, and `$$PRIOR_FINDINGS` and `$PRIOR_FINDINGS_OLD` do not.
- **What item 3:** the prompt line is the first line printed and is repeated after the totals, for the live prompt too. The hash is of the text read once; every case is rendered from a temporary copy of that text, so the printed hash is the hash of the text used. The test that rewrites the prompt between two sends would fail without the copy.
- **Byte for byte:** with no `prompt` key the live prompt is read with the same `review_io.read_text`, written to the copy and read back. I traced this as the identity, since replaced characters and line ends are already settled by the first read. The test compares against text built by `nous_review` directly, on both routes.
- **What item 4:** the three counts are printed after the cost line. A reply is recorded before it is parsed, so an unreadable reply still adds its characters, and that is tested. "Called blocking" counts every row of class blocking, including one marked resolved; a first-cycle trial should not produce those.
- **What item 5:** `kgme review` and `kgme.toml` are untouched.
- **ADR-015:** `kgme/review_trial.py` is 247 lines. The new effects are named `read_*` and `run_*`, and the new pure functions are `parse_top`, `prompt_line` and `raised_line`. There is no new comment, docstring, TODO, `shell=True` or dependency (`string` is the standard library).
- **Report:** `AUDIT-0491` is unique under `docs/audit/`, and the report's claims match the code. It says no trial was run against a real model, so there is no live evidence, and the task asks for none.
- **Outside this diff:** the handoff's `created:` carries `-08:00` while the ledger and the report use `-07:00`, which makes the report look 31 minutes older than its handoff.
