---
id: AUDIT-0427
type: report
status: final
handoff: HANDOFF-0155
author: claude-code
source: inferred
sources: ["HANDOFF-0155", "AUDIT-0415", "ADR-015", "ADR-016", "ADR-031", "ADR-034", "ADR-036", "ADR-040", "kgme/review.py", "kgme/land.py", "kgme/review_run.py", "kgme/nous_review.py", "kgme/review_trial.py"]
tier: 2
created: 2026-12-25T16:50:00-08:00
period: 2026-12-25
---

# HANDOFF-0155: Nous reviewers in the review loop, and a trial that measures them

`kgme review --reviewer nous:<model>` now works, and `kgme review trial` measures a reviewer. With today's `kgme.toml` nothing can be sent and no Nous PASS counts: the class is `none` and the list is absent. All tests use a small script in place of `hermes`; no real Nous model has answered yet.

## What was built
1. **The route.** Name, class, handoff and patch are checked before the gate runs. Then the gate, the three attempts, the audit and the ledger lines are those of any reviewer. The audit says that the reviewer saw the patch and the handoff, not the tree.
2. **Later cycles** carry the earlier findings and the dispositions.
3. **Whose PASS counts.** Only that of a model written exactly in `[models] nous_reviewers`. Any other Nous PASS becomes an `uncounted:` note and a `refused` outcome that closes the intent. Its audit says `verdict: UNCOUNTED`, and the command prints `NOT COUNTED` and exits 1. `tests/test_nous_route.py` runs the real landing rules on that real ledger line.
4. **Safety code** still needs two different models, neither the builder, and now one of them must have seen the tree. The landing sheet names the one that did not.
5. **The trial.** `kgme review trial`, also reachable as `kgme review-trial`, the name its file gives it.
6. **The three faults of AUDIT-0415.** A finding row without a leading pipe is counted. The timeout test finds the grandchild gone, and fails if only the direct child is killed. The profile and the time limit come from `kgme.toml`.

## The rules chosen
- **The route is a word in the ledger.** Each review intent now says `route=claude`, `route=codex` or `route=nous`. A line without the word is from before today and counts as it did: its reviewer saw the tree. A word the code does not know makes the PASS worthless.
- **One model, any spelling.** Vendor, route and tag are dropped; words compare in any order and version numbers in theirs. So `nous:anthropic/claude-5.5-opus` is `claude-opus-5-5`. None of the reviewer and builder names now in the ledger become the same model by this.
- **What "names memory/ or logs/ content" means.** Refused: a patch that changes a file there, and any text sent that names a file kept there, on disk now or in git history. Sent: a folder, a pattern, or a made-up path such as a test uses. A file name can hold Michou's words, so the name alone is enough to refuse, whatever stands after it. If git cannot answer, it is refused.
- **What that rule cannot see:** words copied from a note without its path.
- **A doubtful reply is a failed attempt.** That covers two verdict words, two sections of one name, a blocking row outside the findings, or a finding that is not a table row.
- **A BLOCK by an unlisted model** stays on that exact diff, because its later PASS counts for nothing. Changing the diff clears it.
- **The crew's task contract is not sent,** since only the patch and the handoff may go. The reviewer is told which task the patch is.

## Lines for `kgme.toml`
Each is optional; the value shown is what the code does without it.

```toml
[models]
nous_reviewers = []

[providers]
nous_profile = "kgme-conductor"
nous_timeout_seconds = 600
```

A listed model is written without `nous:`, for example `nous_reviewers = ["z-ai/glm-9"]`. Sending also needs `nous = "code"`, or the model on the Tier 2 list. Keys under `[providers]` wait for Michou's yes at landing.

## Pending, the conductor's
**Acceptance step 3, one live review,** from the main checkout, with a listed or unlisted model:

`uv run --frozen kgme review --handoff HANDOFF-NNNN:task --reviewer nous:<model> --patch <file> --dispositions <file>`

Add `--second` when the diff already has a PASS.

**Acceptance step 2, the trial,** once for each reviewer:

`uv run --frozen kgme review trial --reviewer nous:<model> --cases <file>`

`uv run --frozen kgme review trial --reviewer claude-fable-5-2 --cases <file>`

The cases file is TOML, one table for each case, with these three keys and no other:

```toml
[[case]]
handoff = "HANDOFF-0150:send"
patch = "logs/scratch/evidence/HANDOFF-0150:send/<intent id>/review.patch"
audit = "AUDIT-0415"
```

- `patch` is a file inside the main checkout. `review.patch` in a review's evidence folder is the one that review read.
- `audit` is the review audit of that same patch; the hash is compared. Its open blocking findings are the recorded ones, so choose audits whose verdict is BLOCK.
- Every case is checked before the first send, and one refused case stops the trial. The cap of 30 calls is for each run of the command, not for all reviewers together.
- **Every reviewer gets the same text,** the present one included. It runs in an empty folder, because in the tree it could read the recorded audit. Its score is therefore for the patch alone. Its tokens are not reported.
- **Whether a raised finding matches a recorded one is the conductor's judgement.** The command prints both lists and decides nothing.
- A trial through Nous leaves `diff-lane` lines in the ledger, which record what was sent. It leaves no verdict, cycle or audit.

## For a later handoff
`kgme/review_run.py`, `kgme/nous_review.py` and `kgme/nous_send.py` now help decide what counts as a PASS, and they are not on the protected list in `kgme/land.py`. I left the list alone because the handoff does not name it. I recommend adding them.

## How to check it
`uv run --frozen pytest -q tests/test_nous_route.py tests/test_review_trial.py tests/test_nous_send.py tests/test_nous_review.py tests/test_land_two.py`

`tests/test_land.py` and `tests/test_land_two.py` pass unchanged.

## How to remove it
Leave `nous_reviewers` out and no Nous PASS counts; set `nous = "none"` and nothing is sent. To take the trial out, delete `kgme/review_trial.py`, `kgme/commands/review_trial.py`, its test, and the `trial` lines in `kgme/commands/review.py`.
