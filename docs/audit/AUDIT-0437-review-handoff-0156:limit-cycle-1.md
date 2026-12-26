---
id: AUDIT-0437
type: report
status: final
handoff: HANDOFF-0156:limit
author: codex
source: inferred
sources: ["HANDOFF-0156:limit", "staged diff sha256 4d8c6b9b3509bd5afb5b7f09247d8a4b99c2d2b472f6bcbcb60b84254708b200"]
tier: 2
created: 2026-12-25T17:40:37-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0156:limit, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `4d8c6b9b3509bd5afb5b7f09247d8a4b99c2d2b472f6bcbcb60b84254708b200`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/alert.py:88 | With the count gone, nothing in the command bounds retries of a problem whose sends keep failing. Each retry is one Keychain read, one SMTP attempt and one Telegram attempt. The handoff asks for this ("more than three times in a day") and the report states it, but ADR-015 wants every retry bounded, and that bound now rests wholly on the calling agent. | For the weekly review: decide whether the caller's role or skill should carry a retry bound, or whether the ledger trail is enough. No change in this diff. |
| F2 | advisory | tests/test_alert.py:175 | The rupee and rial cases assert only that the text is refused, not that the reason is the currency sign. The same holds for every `REFUSED` row, so a later rule that refuses them for another reason would keep the test green if the currency check regressed. | For the weekly review: map each `REFUSED` row to its expected reason and assert it in `test_refused_text_is_never_sent_or_repeated`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/alert.py:88 | With the count gone, nothing in the command bounds retries of a problem whose sends keep failing. Each retry is one Keychain read, one SMTP attempt and one Telegram attempt. The handoff asks for this ("more than three times in a day") and the report states it, but ADR-015 wants every retry bounded, and that bound now rests wholly on the calling agent. | For the weekly review: decide whether the caller's role or skill should carry a retry bound, or whether the ledger trail is enough. No change in this diff. |
| F2 | advisory | tests/test_alert.py:175 | The rupee and rial cases assert only that the text is refused, not that the reason is the currency sign. The same holds for every `REFUSED` row, so a later rule that refuses them for another reason would keep the test green if the currency check regressed. | For the weekly review: map each `REFUSED` row to its expected reason and assert it in `test_refused_text_is_never_sent_or_repeated`. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `4d8c6b9b3509bd5a`, matching the `.sha` file. The four files in the diff are the four named Outputs.
- **Not run:** pytest and `make check` were not run, because the sandbox is read-only. "Green after" is the builder's claim; I traced the tests against the code by reading and found none that should fail.
- **Red before:** the report's count of 7 red tests is consistent with the old code.
  - Rupee and rial, in two places each, make four.
  - The ten-problem test, the five-failure retry test and the output test make three more.
  - The same-day refusal and the dry-run test would have passed before, as expected.
- **Test count:** the file's parametrised total is 90, as the report says.
- **What item 1:** the constant, the count, its refusal, `pacific_day`, `PACIFIC`, the `Limits` class and all "left today" strings are gone from the send output, the failure output and the dry run. No reference to any of them remains in `kgme/`, `tests/`, `roles/`, `skills/`, `control/`, `jobs/` or `docs/readers/`, and `kgme/commands/alert.py` names no limit.
- **What item 2:** the recipient, the email-then-Telegram route and the other text rules are untouched. The delivered-problem and no-recorded-result refusals keep their logic and wording, and the read, the refusal and the intent line still run under the one lock.
- **Clock:** `write_intent` now reads the clock after the ledger read instead of before, still under the lock, and the dry run no longer reads the clock at all. Neither changes behaviour.
- **What item 3:** `has_category(raw + text, "Sc")` checks both forms, which closes AUDIT-0428 F1. F2 and F3 of that audit are left alone, as the handoff directs.
- **Handoff tests:** each of the six has a test.

  | Handoff test | Test in `tests/test_alert.py` |
  |---|---|
  | Ten problems, ten sends | `test_ten_different_problems_in_one_day_are_ten_sends` |
  | Delivered problem refused the same day and a month later | `test_a_delivered_slug_is_refused_the_same_day_and_a_month_later` |
  | Failed problem retried more than three times | `test_a_failed_slug_may_be_tried_again_until_it_is_delivered` (five failures, then delivered, then refused) |
  | Two processes, one send | `test_two_processes_with_one_slug_send_once`, unchanged |
  | U+20A8 or U+FDFC refused | two new `REFUSED` rows, each run in both fields and in the dry run |
  | No daily count in the output or the dry run | `test_the_output_names_no_daily_count`, plus the CLI dry-run test with its count assertions removed |

- **ADR-015:**
  - `kgme/alert.py` is 98 lines and `kgme/alert_io.py` is 236.
  - `tests/test_alert.py` is 484 lines, which is AUDIT-0428 F3 and already deferred.
  - The logic module still imports nothing from the effects layer, and the renamed effect `read_refusal` keeps the convention.
  - The diff adds no TODO, no shell string and no dependency.
  - It adds no docstrings and I raise no finding, since AUDIT-0428 records that ADR-034 struck that clause.
- **Report:** AUDIT-0432's frontmatter matches the shape of AUDIT-0424. The id skips 0431, which is not in this worktree; I assume it is taken elsewhere.
- **For the integration review:** `make check` (acceptance 1) and the conductor's dry run on `main` (acceptance 2) are pending, as the report says. ADR-044 is still `proposed` and the landing accepts it.
