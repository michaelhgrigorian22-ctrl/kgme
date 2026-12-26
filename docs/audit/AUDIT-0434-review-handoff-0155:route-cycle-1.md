---
id: AUDIT-0434
type: report
status: final
handoff: HANDOFF-0155:route
author: codex
source: inferred
sources: ["HANDOFF-0155:route", "staged diff sha256 480425adda2c2bbd09f856646eecf9426d23e40268739343603f6508919edc65"]
tier: 2
created: 2026-12-25T17:14:56-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0155:route, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `480425adda2c2bbd09f856646eecf9426d23e40268739343603f6508919edc65`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_review.py:27 | The kept-file name check fails open on common punctuation. `NAME_ENDS` lists where a name may end, and `?`, `!`, `=`, `_`, `&`, `@`, `+`, `~`, `%` and `…` are not in it. For `is it memory/notes/kept.md?` the only candidate is `memory/notes/kept.md?`, which is no file and is not in git history, so `read_kept_name` returns nothing and the text is sent. The same holds for `_memory/notes/kept.md_`. This breaks the handoff's test line (a patch that names `memory/` or `logs/` is refused before anything is sent) and the report's own rule ("the name alone is enough to refuse"). `WAYS` in `tests/test_nous_route.py:405` has no such case. `read_gone` has the same root cause: it checks only the first candidate, so a deleted file with a space in its name passes too. | Stop guessing where a name ends. For each `memory/` or `logs/` match, test every prefix of the next 400 characters against the disk, and test the deleted names from one `git log --all --diff-filter=D --name-only -- memory logs` listing with `startswith`. Add `?`, `!`, `_` and `=` cases to `WAYS`, and a deleted name with a space. |
| F2 | advisory | kgme/review.py:142 | `route_for` strips the text before the colon, so `--reviewer "nous :z-ai/glm-9"` takes the Nous route. The intent line then reads `reviewer=nous :z-ai/glm-9`, and `REVIEWER_TOKEN` reads back `nous`. `recorded_whole` checks only redaction and length, so it passes. `kgme land` then compares the builder with `nous`, not with the model. The command's own builder check still catches the builder today, because it compares the raw string. | Drop the `.strip()`, or have `recorded_whole` require that `REVIEWER_TOKEN` reads the reviewer back whole. Add `"nous :x"` to the no-model test. |
| F3 | advisory | kgme/nous_review.py:118 | The handoff says a patch that "names `memory/` or `logs/`" is refused. The diff refuses only a patch that changes a file there or text that names a kept file; folders, patterns and made-up paths are sent (`MENTIONS`, `tests/test_nous_route.py:438`). The report states this choice. It is a narrower reading than the handoff's words. | The conductor confirms the reading at integration, or the handoff's successor states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is made by `audit_body.replace(TREE_RUN, PATCH_RUN, 1)` on rendered text. If `review_text.audit_text` changes its wording, the replace does nothing and a Nous audit says the reviewer ran `codex exec` in the tree. Only the test at `tests/test_nous_route.py:355` guards it. `kgme/review_text.py` is not in the task's Outputs, so the builder could not change it. | A later handoff gives `audit_text` a parameter for the route sentence. |
| F5 | advisory | tests/test_nous_route.py:1 | ADR-015 asks for files under about 300 lines. `tests/test_nous_route.py` is new at 507. `kgme/review_run.py` grows to 668 and `kgme/review.py` to 400; `kgme/land.py` is 539. Other test files are already over (`tests/test_land.py` is 677). | Split the route tests by subject (whose PASS counts, spellings, kept names) when next touched. |
| F6 | cosmetic | kgme/commands/review.py:54 | `read_nous_refusal` takes `places` with no type hint; ADR-015 asks for hints on every public function. | Annotate it as `Places`. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_review.py:27 | The kept-file name check fails open on common punctuation. `NAME_ENDS` lists where a name may end, and `?`, `!`, `=`, `_`, `&`, `@`, `+`, `~`, `%` and `…` are not in it. For `is it memory/notes/kept.md?` the only candidate is `memory/notes/kept.md?`, which is no file and is not in git history, so `read_kept_name` returns nothing and the text is sent. The same holds for `_memory/notes/kept.md_`. This breaks the handoff's test line (a patch that names `memory/` or `logs/` is refused before anything is sent) and the report's own rule ("the name alone is enough to refuse"). `WAYS` in `tests/test_nous_route.py:405` has no such case. `read_gone` has the same root cause: it checks only the first candidate, so a deleted file with a space in its name passes too. | Stop guessing where a name ends. For each `memory/` or `logs/` match, test every prefix of the next 400 characters against the disk, and test the deleted names from one `git log --all --diff-filter=D --name-only -- memory logs` listing with `startswith`. Add `?`, `!`, `_` and `=` cases to `WAYS`, and a deleted name with a space. |
| F2 | advisory | kgme/review.py:142 | `route_for` strips the text before the colon, so `--reviewer "nous :z-ai/glm-9"` takes the Nous route. The intent line then reads `reviewer=nous :z-ai/glm-9`, and `REVIEWER_TOKEN` reads back `nous`. `recorded_whole` checks only redaction and length, so it passes. `kgme land` then compares the builder with `nous`, not with the model. The command's own builder check still catches the builder today, because it compares the raw string. | Drop the `.strip()`, or have `recorded_whole` require that `REVIEWER_TOKEN` reads the reviewer back whole. Add `"nous :x"` to the no-model test. |
| F3 | advisory | kgme/nous_review.py:118 | The handoff says a patch that "names `memory/` or `logs/`" is refused. The diff refuses only a patch that changes a file there or text that names a kept file; folders, patterns and made-up paths are sent (`MENTIONS`, `tests/test_nous_route.py:438`). The report states this choice. It is a narrower reading than the handoff's words. | The conductor confirms the reading at integration, or the handoff's successor states it. |
| F4 | advisory | kgme/review_run.py:313 | The audit's route sentence is made by `audit_body.replace(TREE_RUN, PATCH_RUN, 1)` on rendered text. If `review_text.audit_text` changes its wording, the replace does nothing and a Nous audit says the reviewer ran `codex exec` in the tree. Only the test at `tests/test_nous_route.py:355` guards it. `kgme/review_text.py` is not in the task's Outputs, so the builder could not change it. | A later handoff gives `audit_text` a parameter for the route sentence. |
| F5 | advisory | tests/test_nous_route.py:1 | ADR-015 asks for files under about 300 lines. `tests/test_nous_route.py` is new at 507. `kgme/review_run.py` grows to 668 and `kgme/review.py` to 400; `kgme/land.py` is 539. Other test files are already over (`tests/test_land.py` is 677). | Split the route tests by subject (whose PASS counts, spellings, kept names) when next touched. |
| F6 | cosmetic | kgme/commands/review.py:54 | `read_nous_refusal` takes `places` with no type hint; ADR-015 asks for hints on every public function. | Annotate it as `Places`. |

## Verdict

BLOCK 1

## Notes

- **Reviewed:** `logs/scratch/review-handoff-0155-route.patch`, sha256 prefix `480425adda2c2bbd`, as the `.sha` file beside it says. I could not recompute the hash.
- **Not run:** no tests, since the sandbox is read-only. "Red before, green after" and "`tests/test_land.py` and `tests/test_land_two.py` pass unchanged" are the builder's statements.
- **Docstrings:** the prompt still asks for them, but ADR-034 (accepted) bans comments and docstrings. The new code has none beyond bare `# fmt: skip`, so I raised no finding.
- **F1, traced by reading:** for the line `+is it memory/notes/kept.md?`, `named_paths` yields one candidate, the whole `memory/notes/kept.md?`. `os.path.isfile` is false, `git log -- "memory/notes/kept.md?"` prints nothing, and `check_text` returns the text. The five tested ways end the name with a quote, a full stop, a colon, a line end or a backslash.
- **Handoff items 1 to 6:** each is built and has a test, apart from F1's gap in the name check.
  - Each line of "Tests, red first" has a test.
  - The three AUDIT-0415 faults are covered: the row without a leading pipe, the grandchild's pid, and the time limit read from `kgme.toml`.
- **Acceptance steps 2 and 3** (the trial on five diffs, one live review) are pending by the conductor's ruling and not judged. Every test uses a stub for `hermes`.
- **Outputs not touched:** `kgme/review_io.py` and `tests/test_land_two.py` are in the task's Outputs and the diff does not change them. `kgme.toml` is not changed either; the report gives its lines.
- **Safety code:** `kgme/review.py` and `kgme/land.py` are on the protected list, so this diff needs two PASSes to land. The report recommends adding `kgme/review_run.py`, `kgme/nous_review.py` and `kgme/nous_send.py` to that list; I agree.
- **`same_model`:** the new comparison only ever makes more names equal, which is the safe direction. I checked the tested pairs by hand and found no pair of reviewer and builder names in `kgme.toml` that it joins.
- **Things a cold reader should know, none a finding:**
  - A BLOCK by an unlisted Nous model can be cleared only by changing the diff; a ruling does not lift it. The report says so.
  - A prior finding or a handoff that names a kept file refuses the Nous route for every later cycle of that handoff.
  - A refusal that will never change, such as class `none`, is still tried three times with backoff inside a cycle.
  - `run_attempt` writes the reply, which is markdown, into the `-out.jsonl` file that becomes the `stream.jsonl` payload.
  - A PASS is judged against `nous_reviewers` when it is reviewed, not when it lands. Removing a model from the list later does not withdraw its earlier PASS.
- **Other checks:** no new dependency, no `shell=True`, no TODO; the two new subprocess calls are argument lists.
