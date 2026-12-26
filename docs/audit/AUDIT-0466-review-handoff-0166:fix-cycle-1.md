---
id: AUDIT-0466
type: report
status: final
handoff: HANDOFF-0166:fix
author: codex
source: inferred
sources: ["HANDOFF-0166:fix", "staged diff sha256 3a38714579e26482b7cc6a0d7393e6effb4f0fd9b39dca53b9337121c086b4e6"]
tier: 2
created: 2026-12-25T22:34:53-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0166:fix, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `3a38714579e26482b7cc6a0d7393e6effb4f0fd9b39dca53b9337121c086b4e6`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | What item 1 ends "Then the check leaves `ADVISORY`", and the handoff's first red-first test is "A diff that adds a new comment: refused". `comments.CHECK` is still in `ADVISORY`, so `check_changes` routes every no-comment finding to warnings and the reviewer still starts. `tests/test_checks_moved.py` proves only that the finding's `cls` is `blocking`, and the untouched `# why` case in `tests/test_checks_wired.py` still asserts the opposite end to end. The report says so itself (AUDIT-0463, "the comment check still warns"). The stated cause holds: `tests/fixtures/loop/builder_stub.py:120,130,133,143` and `tests/fixtures/loop/fake_codex.py:40,46` plant the seed as `# SEED`, and both are outside the Outputs. | Michou or the conductor adds the two fixture files to the Outputs (addendum or superseding handoff). Then apply the report's three steps in one change: seed written as code, `comments.CHECK` out of `ADVISORY`, the `# why` case moved to the refusing test. No route inside the present Outputs is sound: an `ALLOWED` entry for the toy path would open a hole on a production-shaped path. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:53 | Acceptance item 2 is answered with a would-refuse count (1 merge, 1 finding, `95e77b4`), because the check does not refuse. The count is stated live evidence from scratch files that were not committed, so it cannot be reproduced from the diff. | After F1, the conductor judges item 2 on the refusing check. Consider keeping the thirty-merge count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | What item 3 says any other test with the same pattern gets the same fix. The report names this one (last `session` note of the shared ledger) and leaves it, because it is outside the Outputs. | Carry it in the same addendum as F1, or record it in `docs/DEBT.md`. |
| F4 | advisory | kgme/checks/comments.py:53 | `mark_moved` nets `gone` by (kind, words). An untouched string whose kind changes because a line above it was deleted (loose string becomes docstring) leaves +1 on the old kind, so one new comment with those words elsewhere would pass as moved. Narrow, and it only warns today. | When F1 lands, add a case for it, or net untouched spots by words alone. |
| F5 | advisory | kgme/crew_io.py:284 | `crew_io.py` is about 1,290 lines against ADR-015's ~300 and grows by about 10 here. The `# fmt: skip` on the `run_cycle` call exists only to hold the line count. Pre-existing debt, not this diff's. | Weekly review: split along the plan loop, builds and integration seams. `write_checks_gate` is a natural first resident of a smaller module. |
| F6 | cosmetic | docs/audit/2026-12-25-checks-follow-up.md:70 | "How to check it" omits `tests/test_checks.py`, which the task's acceptance check names. | Use the task's acceptance command. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/checks/before_review.py:16 | What item 1 ends "Then the check leaves `ADVISORY`", and the handoff's first red-first test is "A diff that adds a new comment: refused". `comments.CHECK` is still in `ADVISORY`, so `check_changes` routes every no-comment finding to warnings and the reviewer still starts. `tests/test_checks_moved.py` proves only that the finding's `cls` is `blocking`, and the untouched `# why` case in `tests/test_checks_wired.py` still asserts the opposite end to end. The report says so itself (AUDIT-0463, "the comment check still warns"). The stated cause holds: `tests/fixtures/loop/builder_stub.py:120,130,133,143` and `tests/fixtures/loop/fake_codex.py:40,46` plant the seed as `# SEED`, and both are outside the Outputs. | Michou or the conductor adds the two fixture files to the Outputs (addendum or superseding handoff). Then apply the report's three steps in one change: seed written as code, `comments.CHECK` out of `ADVISORY`, the `# why` case moved to the refusing test. No route inside the present Outputs is sound: an `ALLOWED` entry for the toy path would open a hole on a production-shaped path. |
| F2 | advisory | docs/audit/2026-12-25-checks-follow-up.md:53 | Acceptance item 2 is answered with a would-refuse count (1 merge, 1 finding, `95e77b4`), because the check does not refuse. The count is stated live evidence from scratch files that were not committed, so it cannot be reproduced from the diff. | After F1, the conductor judges item 2 on the refusing check. Consider keeping the thirty-merge count as a test or a `kgme` command. |
| F3 | advisory | tests/policy/test_agents_sessions.py:239 | What item 3 says any other test with the same pattern gets the same fix. The report names this one (last `session` note of the shared ledger) and leaves it, because it is outside the Outputs. | Carry it in the same addendum as F1, or record it in `docs/DEBT.md`. |
| F4 | advisory | kgme/checks/comments.py:53 | `mark_moved` nets `gone` by (kind, words). An untouched string whose kind changes because a line above it was deleted (loose string becomes docstring) leaves +1 on the old kind, so one new comment with those words elsewhere would pass as moved. Narrow, and it only warns today. | When F1 lands, add a case for it, or net untouched spots by words alone. |
| F5 | advisory | kgme/crew_io.py:284 | `crew_io.py` is about 1,290 lines against ADR-015's ~300 and grows by about 10 here. The `# fmt: skip` on the `run_cycle` call exists only to hold the line count. Pre-existing debt, not this diff's. | Weekly review: split along the plan loop, builds and integration seams. `write_checks_gate` is a natural first resident of a smaller module. |
| F6 | cosmetic | docs/audit/2026-12-25-checks-follow-up.md:70 | "How to check it" omits `tests/test_checks.py`, which the task's acceptance check names. | Use the task's acceptance command. |

## Verdict

BLOCK: 1 open.

## Notes

Reviewed sha256 prefix `3a38714579e26482`, which matches the `.sha` file. Nothing was run; the sandbox is read-only, so every judgement below is from reading.

F1 is a boundary matter, not a quality one. The builder stopped correctly at the Outputs and reported the exact remaining change. An arbiter could reasonably rule it a follow-up handoff and let this diff land as it stands, since nothing here regresses. I block because the handoff's headline deliverable is "the comment check refuses", and a PASS would let it close with the check still warning.

What I checked and found sound:

- **Moved-line rule (`comments.py`):** `gone` is built over the whole diff before any finding is marked, so file order does not matter. A removal in `docs/`, `memory/` or `vendor` pays for nothing because `judged` filters first. Whitespace is normalised and kind is part of the key, so a docstring cannot pay for a comment. A second copy is new because each match decrements the counter. An old text that does not parse yields no credit.
- **Plan is not a patch:** `is_plan` is a keyword that only `run_plan_loop` sets. `kgme review` never sets it, so a real diff under a `:plan` unit is still checked. The `planned` fixture now fails unless the plan loop passes the flag.
- **Integration note:** a refusal writes one red `gate:` note with `scope=checks` through the same `write_checks_gate` a task uses. No green gate is written, no reviewer starts, and the crew ends "integration not green". `read_checked(patch, main)` is correct because `patch_io` reads blobs by id from the object store, not from the working tree.
- **Interrupt:** `run_builds` treats a `RuntimeError` as an interrupt only when it or its `__context__` is a `KeyboardInterrupt`. Any other `RuntimeError` re-raises, and build errors are raised outside the `try`, so they cannot be conflated. `run_builds_stop` already skips threads with no `ident`. The old test is unchanged; nothing was skipped, loosened or retried.
- **Approval test:** it now appends a foreign approval after its own and asserts its key appears exactly once.
- **ADR-015 and ADR-034:** no new comment or docstring (only `# fmt: skip` tool lines), no TODO, no `shell=True` outside a test's fixture string, subprocesses as argument lists, no new dependency. `test_checks_moved.py` carries its class mark.
