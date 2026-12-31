---
id: AUDIT-0491
type: report
status: final
handoff: HANDOFF-0173
author: claude-code
source: inferred
sources: ["HANDOFF-0173", "kgme/review_trial.py", "kgme/commands/review_trial.py", "tests/test_review_trial.py"]
tier: 2
created: 2026-12-28T20:10:00-07:00
period: 2026-12-28
---

# HANDOFF-0173: the review trial takes a candidate prompt

A cases file may now name the prompt to test. Without that key, the live prompt is sent as before, byte for byte.

## Run a trial with a candidate prompt
1. Write the candidate to a text file. It must hold `$PRIOR_FINDINGS` and `$DISPOSITIONS`.
2. Name it in the cases file, above the first `[[case]]`. Below one, TOML reads the key as part of that case, and it is refused.

```toml
prompt = "short-prompt.md"

[[case]]
handoff = "HANDOFF-NNNN:task"
patch = "logs/scratch/evidence/HANDOFF-NNNN/1/review.patch"
audit = "AUDIT-NNNN"
```

3. Run it in the main checkout, once with the `prompt` line and once without, on the same cases:

```
uv run --frozen kgme review trial --reviewer claude-fable-5-2 --cases <the cases file>
```

`prompt` is relative to the cases file, or absolute. `patch` is relative to the repository, as before, and must be the diff that audit reviewed.

## What it prints
The first line, and again after the totals:

```
prompt: <path>, sha256 <first 16 characters>
```

Between the cost line and that repeat, for the whole trial:

```
4 findings raised, 1 called blocking, 5210 characters in the replies
```

A reply that cannot be read as a review adds its characters but no findings.

## What is refused, with exit 2 and nothing sent
- A prompt that is missing, a link, no regular file, not UTF-8, empty, or without one of the two placeholders. A longer name such as `$PRIOR_FINDINGS_OLD` does not count as the placeholder.
- A `prompt` that is not text, or is empty text.
- Any top-level key other than `case` and `prompt`.

The live prompt is not put through these checks: the handoff asks that nothing change without the key.

## Decisions
- **One reading per trial.** The prompt is read once and copied to a temporary folder, and every case is sent from that copy. Editing the file during a trial cannot make the printed hash wrong. The live prompt is copied too.
- **The hash is of the text as read.** For a file with Windows line ends it differs from `shasum`, because reading turns them into plain ones.

## Tests
Red first: 32 failed before the change. Now all 52 in the file pass. The first red run counted two extra cases, a reviewer listed twice, since removed. The byte-for-byte test compares with text built by `kgme/nous_review.py` directly; it was red only on the new first line.

No trial was run against a real model.

## How to check it
`uv run --frozen pytest -q tests/test_review_trial.py`
