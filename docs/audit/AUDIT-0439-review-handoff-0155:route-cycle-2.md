---
id: AUDIT-0439
type: report
status: final
handoff: HANDOFF-0155:route
author: codex
source: inferred
sources: ["HANDOFF-0155:route", "staged diff sha256 6f55606b616720b03711edb9c39c7cdad51c2f2a5e0bb7d11b6d629b07b3d04d"]
tier: 2
created: 2026-12-25T18:01:21-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0155:route, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `6f55606b616720b03711edb9c39c7cdad51c2f2a5e0bb7d11b6d629b07b3d04d`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_review.py:96 | The kept-file name check failed open on punctuation after a name and on deleted names with a space. The check no longer guesses where a name ends: `read_kept_name` tests every prefix of the 400 characters after each `memory/` or `logs/` match on disk, and `read_gone` compares each match with every name in `git log --all --no-renames -- memory logs`. If git cannot answer, the text is refused. `WAYS` now has the `?`, `!`, `_`, `=`, `&`, `~`, ellipsis and more-letters cases, `HELD` has a name with a space, and the deleted and renamed names cover a space and an accent. | None. |
| F2 | advisory, resolved | kgme/review.py:172 | `nous :z-ai/glm-9` took the Nous route while the ledger read back `nous`. `recorded_whole` now requires `REVIEWER_TOKEN` to read the reviewer back exactly, in the command and in `run_cycle`, before the gate and before anything is sent. `nous :z-ai/glm-9` and ` nous:glm-9` are in the no-model test. | None. |
| F3 | advisory | kgme/nous_review.py:122 | The handoff says a patch that "names `memory/` or `logs/`" is refused. The diff refuses a patch that changes a file there, or text that names a kept file; folders, patterns and made-up paths are sent. The report states this rule and both sides are tested. It is still narrower than the handoff's words. | The conductor confirms the reading at integration, or the handoff's successor states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is still made by `audit_body.replace(TREE_RUN, PATCH_RUN, 1)` on rendered text. If `review_text.audit_text` changes its wording, a Nous audit says the reviewer ran `codex exec`. Only the test on the audit's sentence guards it, and `kgme/review_text.py` is outside the Outputs. | A later handoff gives `audit_text` a parameter for the route sentence. |
| F5 | advisory | tests/test_nous_route.py:1 | ADR-015 asks for files under about 300 lines. `tests/test_nous_route.py` is new at 531 lines, and `kgme/review_run.py` and `kgme/review.py` grow further past the limit. | Split the route tests by subject (whose PASS counts, spellings, kept names) when next touched. |
| F6 | cosmetic, resolved | kgme/commands/review.py:58 | `read_nous_refusal` had no type hint on `places`. It is now annotated `"Places"` under `TYPE_CHECKING`. | None. |
| F7 | cosmetic | kgme/nous_review.py:132 | `check_text` reads the config and the handoff file, tests names on disk and runs `git log`. `check_model` reads the config and the registry. ADR-015 names effects `read_*`, `write_*` or `run_*`; elsewhere in this code `check_*` is pure (`check_patch`, `check_name`, `check_seconds`). A grep for effects misses these two. | Rename them `read_checked_text` and `read_model_class`, or similar, with their callers in `kgme/review_trial.py`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_review.py:96 | The kept-file name check failed open on punctuation after a name and on deleted names with a space. The check no longer guesses where a name ends: `read_kept_name` tests every prefix of the 400 characters after each `memory/` or `logs/` match on disk, and `read_gone` compares each match with every name in `git log --all --no-renames -- memory logs`. If git cannot answer, the text is refused. `WAYS` now has the `?`, `!`, `_`, `=`, `&`, `~`, ellipsis and more-letters cases, `HELD` has a name with a space, and the deleted and renamed names cover a space and an accent. | None. |
| F2 | advisory, resolved | kgme/review.py:172 | `nous :z-ai/glm-9` took the Nous route while the ledger read back `nous`. `recorded_whole` now requires `REVIEWER_TOKEN` to read the reviewer back exactly, in the command and in `run_cycle`, before the gate and before anything is sent. `nous :z-ai/glm-9` and ` nous:glm-9` are in the no-model test. | None. |
| F3 | advisory | kgme/nous_review.py:122 | The handoff says a patch that "names `memory/` or `logs/`" is refused. The diff refuses a patch that changes a file there, or text that names a kept file; folders, patterns and made-up paths are sent. The report states this rule and both sides are tested. It is still narrower than the handoff's words. | The conductor confirms the reading at integration, or the handoff's successor states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is still made by `audit_body.replace(TREE_RUN, PATCH_RUN, 1)` on rendered text. If `review_text.audit_text` changes its wording, a Nous audit says the reviewer ran `codex exec`. Only the test on the audit's sentence guards it, and `kgme/review_text.py` is outside the Outputs. | A later handoff gives `audit_text` a parameter for the route sentence. |
| F5 | advisory | tests/test_nous_route.py:1 | ADR-015 asks for files under about 300 lines. `tests/test_nous_route.py` is new at 531 lines, and `kgme/review_run.py` and `kgme/review.py` grow further past the limit. | Split the route tests by subject (whose PASS counts, spellings, kept names) when next touched. |
| F6 | cosmetic, resolved | kgme/commands/review.py:58 | `read_nous_refusal` had no type hint on `places`. It is now annotated `"Places"` under `TYPE_CHECKING`. | None. |
| F7 | cosmetic | kgme/nous_review.py:132 | `check_text` reads the config and the handoff file, tests names on disk and runs `git log`. `check_model` reads the config and the registry. ADR-015 names effects `read_*`, `write_*` or `run_*`; elsewhere in this code `check_*` is pure (`check_patch`, `check_name`, `check_seconds`). A grep for effects misses these two. | Rename them `read_checked_text` and `read_model_class`, or similar, with their callers in `kgme/review_trial.py`. |

## Verdict

PASS

## Notes

- I reviewed the patch with sha256 prefix `6f55606b616720b0`, which matches the `.sha` file. I ran no tests, since the sandbox is read-only; the acceptance check's green state is the builder's statement.
- **Docstrings:** ADR-034 withdraws ADR-015's docstring clauses, so I raised no finding on the new files that have none.
- **Outputs not in the diff:** `kgme/review_io.py` and `tests/test_land_two.py` are named in the Outputs and unchanged. The safety-code tests the handoff asks for (listed Nous plus Claude lands, two Nous passes do not) are in `tests/test_nous_route.py`.
- **Acceptance steps 2 and 3** (the trial on five recorded diffs, one live review through Nous) have no evidence in this diff. They are pending by the conductor's ruling and are not findings here.
- **Failure text in the ledger:** on the Nous route, each failed attempt's outcome now carries the exception's message, where the diff lane wrote only its type. Every message in `nous_send.py` and `nous_review.py` is a fixed string, so no sent or received text reaches the ledger.
- **What the name check still cannot see**, beyond the report's "words copied from a note without its path":
  - a kept file named without its `memory/` or `logs/` root, such as `VAULT / "notes" / "x.md"`;
  - a name written with backslashes;
  - a name split across two lines;
  - a deleted accented name written in another Unicode form than git stored.
- **The name check also refuses more than before:** any text that starts with a kept or once-kept name is refused, so a file `logs/a` in history refuses every later `logs/a…` mention. That errs on the safe side, but real handoffs that name ledger files will be refused on this route.
- **Protected list:** the report recommends adding `kgme/review_run.py`, `kgme/nous_review.py` and `kgme/nous_send.py` to the protected list in `kgme/land.py`. They now help decide what counts as a PASS, so that is worth a follow-up handoff.
