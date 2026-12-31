---
id: AUDIT-0499
type: report
status: final
handoff: HANDOFF-0173:trial
author: codex
source: inferred
sources: ["HANDOFF-0173:trial", "staged diff sha256 bd7ee5bdd2ce6c9cd1dee53dd94622c48e3a826174857074a8b8d402084e3599"]
tier: 2
created: 2026-12-30T19:51:28-07:00
period: 2026-12-30
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0173:trial, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `bd7ee5bdd2ce6c9cd1dee53dd94622c48e3a826174857074a8b8d402084e3599`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_trial.py:68 | `path.is_symlink()` tests only the last part of the path, so a prompt under a linked folder passes. The file can also be swapped for a link between this check and `read_text` at line 75. The handoff's "a regular file and not a link" is met for the file itself, and a test covers that case. | If the refusal is meant as a guard, compare `path.resolve()` with the absolute path, or open with `os.O_NOFOLLOW` and `fstat` the descriptor. |
| F2 | advisory | kgme/review_trial.py:88 | The named prompt may be any readable file that holds the two placeholders, and its text is sent on both routes. `check_text` looks for kept file names in the text, not at where the prompt came from, so such a file under `memory/` or outside the repository would be sent. That takes a deliberate cases file, and the handoff allows any relative or absolute path. | Decide at the weekly review whether the trial should refuse a prompt under `memory/`, a kept `logs/` path or a Tier 1 prefix. |
| F3 | advisory | tests/test_review_trial.py:315 | The test file grows from 183 lines to about 315, past ADR-015's "about 300". | Move the prompt tests to their own file when this one is next touched. |

## Verdict

PASS

## Reviewer text

I've read the handoff, the patch and the code it touches, and found no blocking fault; I'm writing the review now.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/review_trial.py:68 | `path.is_symlink()` tests only the last part of the path, so a prompt under a linked folder passes. The file can also be swapped for a link between this check and `read_text` at line 75. The handoff's "a regular file and not a link" is met for the file itself, and a test covers that case. | If the refusal is meant as a guard, compare `path.resolve()` with the absolute path, or open with `os.O_NOFOLLOW` and `fstat` the descriptor. |
| F2 | advisory | kgme/review_trial.py:88 | The named prompt may be any readable file that holds the two placeholders, and its text is sent on both routes. `check_text` looks for kept file names in the text, not at where the prompt came from, so such a file under `memory/` or outside the repository would be sent. That takes a deliberate cases file, and the handoff allows any relative or absolute path. | Decide at the weekly review whether the trial should refuse a prompt under `memory/`, a kept `logs/` path or a Tier 1 prefix. |
| F3 | advisory | tests/test_review_trial.py:315 | The test file grows from 183 lines to about 315, past ADR-015's "about 300". | Move the prompt tests to their own file when this one is next touched. |

## Verdict
PASS

## Notes
- **Reviewed patch:** sha256 prefix `bd7ee5bdd2ce6c9c`, which matches the `.sha` file beside it. I did not recompute the hash from the patch.
- **Not run:** I ran neither pytest nor `make check`. The red-first and green figures rest on the report's statement. Its total of 52 tests matches what I count in the file (22 existing, 30 new).
- **Handoff items:** each has code and a test.
  - A named prompt is what gets sent, on the Claude and Nous routes, by relative or absolute path.
  - Without the key, the text sent equals what `nous_review` builds directly, on both routes.
  - Every listed refusal exits 2 before any send.
  - The printed hash is checked against the text used, including when the file changes mid-trial.
  - The three new totals are asserted.
  - `kgme review` gains no switch and no config key is added.
- **Placeholder check:** `get_identifiers` and the renderer's `safe_substitute` both use `string.Template`. A prompt that passes the check therefore has both fields filled, including the `${NAME}` form.
- **Temporary copy:** the prompt is copied to a folder outside any repository and `places.prompt_path` is pointed at it. In the code I read, that path is only used to read the template.
- **Earlier findings:** F1 to F3 stand unchanged, all advisory. No dispositions were given for them.
