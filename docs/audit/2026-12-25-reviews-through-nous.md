---
id: AUDIT-0413
type: report
status: final
handoff: HANDOFF-0150
author: claude-code
source: inferred
sources: ["HANDOFF-0150", "ADR-031", "ADR-034", "ADR-036", "ADR-016", "kgme/nous_send.py", "kgme/nous_review.py", "kgme/diff_lane.py", "kgme/review_parse.py", "control/review/prompt.md"]
tier: 2
created: 2026-12-25T14:13:21-08:00
period: 2026-12-25
---

# HANDOFF-0150 Part A: a review sent through Nous

Built on `crew/HANDOFF-0150/send`, new files only. Nothing calls the new code yet: `kgme review` gets the route in Part B, after HANDOFF-0145. No reply from a real Nous model has been through this code.

## What was built
1. **`send(model, text)`** in `kgme/nous_send.py` writes the text to a file in a new temporary folder, runs the one `hermes` command there, and removes the folder. The empty toolset and safe mode are fixed in the code. It stops after 600 seconds and kills the child processes in Hermes's process group. It refuses to run if the temporary folder is inside a git repository.
2. **The stream check** refuses the reply unless the stream is one `system` line naming the model asked for, then text, then one `result` line with exit code 0. The two session lines and blank lines may stand between them. Any other line refuses the whole reply.
3. **`review(model, handoff, patch, places)`** in `kgme/nous_review.py` sends through `run_diff` and returns the parsed findings and the reply text. `places` is the review loop's own record of its folders. A reply that is not a readable review raises `UnreadableReply`, and the ledger records a failed attempt.

## Choices to know about
- **The review rules travel between the handoff and the patch.** They are `control/review/prompt.md`, filled in by the loop's own function. `run_diff` has a fixed opening that asks for another answer form, and Part A may not edit it, so the rules say that they replace it. The hash on the ledger covers everything that was sent.
- **Every review is sent as a first cycle.** Earlier findings and the builder's answers are not sent, because the input holds the patch and the handoff only. Part B has to decide how a second cycle works.
- **Two checks are stricter than the loop's parser.** A finding without a class, or a table row that is not a numbered finding, makes the reply a failed attempt. Otherwise a blocking row numbered `1` instead of `F1` would be skipped and the PASS above it would count.
- **The result line must hold the same words as the text lines,** spacing aside. If Hermes puts only the last part of a long reply in the result line, long reviews will be refused, not misread.
- **The Hermes profile** is `[providers] nous_profile` in `kgme.toml`, or `kgme-conductor` when the key is absent. The key is not in `kgme.toml` now.
- **Errors never quote the reply or the text sent.** They name the line number, the exit code or a word such as `429`.

## Tests
`tests/test_nous_send.py` and `tests/test_nous_review.py` were red before the modules existed and pass now. They use a small script in place of `hermes`, so they prove the handling of the stream as the conductor described it, not Hermes itself.

## Pending
- **The conductor's:** one live review of a landed diff, with the model, the class and the answer on the ledger (acceptance step 2).
- **The conductor's:** five past diffs with known blocking findings to each candidate model, and how many each one caught (acceptance step 3).
- **Part B:** items 4 to 6 and `tests/test_nous_route.py`, after HANDOFF-0145.
- **The class.** In this branch's `kgme.toml`, `nous` is still `none`, so `run_diff` refuses to send from this tree. The handoff says it is now `code`.

## How to check it
`uv run pytest -q tests/test_nous_send.py tests/test_nous_review.py`

## How to remove it
Delete the two modules and their two test files. Nothing imports them.
