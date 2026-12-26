---
id: AUDIT-0446
type: report
status: final
handoff: HANDOFF-0155:route
author: codex
source: inferred
sources: ["HANDOFF-0155:route", "staged diff sha256 6f55606b616720b03711edb9c39c7cdad51c2f2a5e0bb7d11b6d629b07b3d04d"]
tier: 2
created: 2026-12-25T19:20:01-08:00
period: 2026-12-25
review_cycle: 3
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0155:route, cycle 3

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `6f55606b616720b03711edb9c39c7cdad51c2f2a5e0bb7d11b6d629b07b3d04d`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_review.py:96 | The kept-file check no longer guesses where a name ends. `read_kept_name` tests every prefix after each `memory/` or `logs/` match on disk, `read_gone` compares each match with git history, and a git failure refuses the send. The punctuation, spaced-name, renamed and deleted cases have tests in `tests/test_nous_route.py`. | None. |
| F2 | advisory, resolved | kgme/review.py:172 | `recorded_whole` requires the ledger to read the reviewer back exactly, both in the command and in `run_cycle`, before anything is sent. | None. |
| F3 | advisory | kgme/nous_review.py:122 | The handoff refuses a patch that "names `memory/` or `logs/`". The diff refuses changed files there and text naming a kept file, while folders, patterns and made-up paths are sent. The report states this, but it is narrower than the handoff's words. | The conductor confirms the reading at integration, or a successor handoff states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is still produced by replacing `TREE_RUN` in rendered text, so a wording change in `audit_text` would make a Nous audit claim `codex exec`. The same audit's frontmatter also says `author: codex` (`kgme/review_text.py:62`). | A later handoff gives `audit_text` parameters for the route sentence and the author. |
| F5 | advisory | tests/test_nous_route.py:1 | The new file is 531 lines against ADR-015's limit of about 300, and `kgme/review_run.py` and `kgme/review.py` grow further past it. | Split by subject when next touched. |
| F6 | cosmetic, resolved | kgme/commands/review.py:58 | `places` in `read_nous_refusal` is now annotated. | None. |
| F7 | cosmetic | kgme/nous_review.py:132 | `check_text` and `check_model` read config, the registry, the disk or git, but ADR-015 names effects `read_*`, `write_*` or `run_*`. | Rename to `read_checked_text` and `read_model_class`, with the caller in `kgme/review_trial.py`. |
| F8 | advisory | kgme/review.py:160 | A listed Nous PASS alone lands ordinary code, whatever built it. ADR-039 §5 gives a PASS only to a model at least as capable as the builder, and ADR-036 §4 ranks these models `standard`. Nothing here checks capability, so the list is the only control. It is absent by default, and the handoff says listed models count. | State in the report that listing a model is the capability judgement until the model registry enforces it. |
| F9 | advisory | kgme/commands/review.py:73 | On the first review of a `HANDOFF-NNNN:integration` unit, `land.builders` has no entry because the unit has no review events yet and no workspace record. The builder's own model would then be sent the patch and refused only at `kgme land`. The PASS still lands nothing. | Include the unit being reviewed when collecting builders, and add a first-integration test. |
| F10 | advisory | kgme/review_trial.py:103 | The report says the empty folder keeps a tree reviewer away from the recorded audit. As I understand `codex exec -s read-only`, it limits writes and not reads, so an absolute path would still be readable. I did not verify this. The prompt sends no such path, so the risk to a score is small. | Word the report as "not placed in the tree" rather than "cannot read it", or probe the sandbox once. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_review.py:96 | The kept-file check no longer guesses where a name ends. `read_kept_name` tests every prefix after each `memory/` or `logs/` match on disk, `read_gone` compares each match with git history, and a git failure refuses the send. The punctuation, spaced-name, renamed and deleted cases have tests in `tests/test_nous_route.py`. | None. |
| F2 | advisory, resolved | kgme/review.py:172 | `recorded_whole` requires the ledger to read the reviewer back exactly, both in the command and in `run_cycle`, before anything is sent. | None. |
| F3 | advisory | kgme/nous_review.py:122 | The handoff refuses a patch that "names `memory/` or `logs/`". The diff refuses changed files there and text naming a kept file, while folders, patterns and made-up paths are sent. The report states this, but it is narrower than the handoff's words. | The conductor confirms the reading at integration, or a successor handoff states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is still produced by replacing `TREE_RUN` in rendered text, so a wording change in `audit_text` would make a Nous audit claim `codex exec`. The same audit's frontmatter also says `author: codex` (`kgme/review_text.py:62`). | A later handoff gives `audit_text` parameters for the route sentence and the author. |
| F5 | advisory | tests/test_nous_route.py:1 | The new file is 531 lines against ADR-015's limit of about 300, and `kgme/review_run.py` and `kgme/review.py` grow further past it. | Split by subject when next touched. |
| F6 | cosmetic, resolved | kgme/commands/review.py:58 | `places` in `read_nous_refusal` is now annotated. | None. |
| F7 | cosmetic | kgme/nous_review.py:132 | `check_text` and `check_model` read config, the registry, the disk or git, but ADR-015 names effects `read_*`, `write_*` or `run_*`. | Rename to `read_checked_text` and `read_model_class`, with the caller in `kgme/review_trial.py`. |
| F8 | advisory | kgme/review.py:160 | A listed Nous PASS alone lands ordinary code, whatever built it. ADR-039 §5 gives a PASS only to a model at least as capable as the builder, and ADR-036 §4 ranks these models `standard`. Nothing here checks capability, so the list is the only control. It is absent by default, and the handoff says listed models count. | State in the report that listing a model is the capability judgement until the model registry enforces it. |
| F9 | advisory | kgme/commands/review.py:73 | On the first review of a `HANDOFF-NNNN:integration` unit, `land.builders` has no entry because the unit has no review events yet and no workspace record. The builder's own model would then be sent the patch and refused only at `kgme land`. The PASS still lands nothing. | Include the unit being reviewed when collecting builders, and add a first-integration test. |
| F10 | advisory | kgme/review_trial.py:103 | The report says the empty folder keeps a tree reviewer away from the recorded audit. As I understand `codex exec -s read-only`, it limits writes and not reads, so an absolute path would still be readable. I did not verify this. The prompt sends no such path, so the risk to a score is small. | Word the report as "not placed in the tree" rather than "cannot read it", or probe the sandbox once. |

## Verdict
PASS

## Notes
- **Patch reviewed:** `logs/scratch/review-handoff-0155-route.patch`, stated sha256 prefix `6f55606b616720b0`. I had no shell, so I did not recompute it.
- **Not run:** I ran no tests, so "red before, green after" and `make check` are unverified here.
- **Coverage:** each of the six items under "Tests, red first" has a test in the diff. Acceptance steps 2 and 3 (the trial on five diffs and one live review) are stated as pending for the conductor, and no real Nous model has answered yet.
- **Before the live review:** `kgme.toml` has `nous = "none"`, so nothing can be sent until that class changes or the model is on the Tier 2 list.
- **Docstrings:** their absence is not a finding, since ADR-034 removes that clause of ADR-015. `control/review/prompt.md` still asks reviewers for them.
- **Protected list:** I agree with the report's recommendation to add `kgme/review_run.py`, `kgme/nous_review.py` and `kgme/nous_send.py` to `kgme/land.py`. All three now help decide what counts as a PASS, so today one PASS would be enough to change them.
