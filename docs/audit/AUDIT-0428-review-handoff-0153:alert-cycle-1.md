---
id: AUDIT-0428
type: report
status: final
handoff: HANDOFF-0153:alert
author: codex
source: inferred
sources: ["HANDOFF-0153:alert", "staged diff sha256 0b0f5d408becbe8d9f2a2e748fe3151f27d0f021798e99bbd4656031f358ac74"]
tier: 2
created: 2026-12-25T16:24:46-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0153:alert, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `0b0f5d408becbe8d9f2a2e748fe3151f27d0f021798e99bbd4656031f358ac74`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/alert.py:55 | The currency check runs only on the NFKC form. Two currency signs normalise to plain letters, U+20A8 (rupee, becomes "Rs") and U+FDFC (rial), so a text holding either passes item 5 and is sent as typed. The dollar, euro and full-width forms are caught and tested. | Test both forms, as line 51 already does for `redact`: `has_category(raw, "Sc") or has_category(text, "Sc")`. Add `"zebra costs \u20a85"` to `REFUSED` in tests/test_alert.py. |
| F2 | advisory | kgme/alert_io.py:88 | `open_smtp` opens a network connection but sits outside ADR-015's effect names (`read_*`, `write_*`, `fetch_*`, `run_*`), which ADR-034 §2 now makes the only carrier of side effects. A grep for the convention misses the one place this command reaches the network. `say_refused` and `say_failed` (lines 174, 179) print under the same gap. | Rename to a convention name such as `fetch_smtp`, with the `Routes` field and the two test monkeypatches; rename the two printers `write_*`. |
| F3 | advisory | tests/test_alert.py:1 | The file is 468 lines against ADR-015's "about 300". Precedent is looser for tests (tests/test_land.py is 677, tests/test_intake.py 423), so this is for the weekly review. | Split the Keychain, Hermes and SMTP reader tests (lines 384 to 427) into their own file if the cap is meant to hold for tests. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/alert.py:55 | The currency check runs only on the NFKC form. Two currency signs normalise to plain letters, U+20A8 (rupee, becomes "Rs") and U+FDFC (rial), so a text holding either passes item 5 and is sent as typed. The dollar, euro and full-width forms are caught and tested. | Test both forms, as line 51 already does for `redact`: `has_category(raw, "Sc") or has_category(text, "Sc")`. Add `"zebra costs \u20a85"` to `REFUSED` in tests/test_alert.py. |
| F2 | advisory | kgme/alert_io.py:88 | `open_smtp` opens a network connection but sits outside ADR-015's effect names (`read_*`, `write_*`, `fetch_*`, `run_*`), which ADR-034 §2 now makes the only carrier of side effects. A grep for the convention misses the one place this command reaches the network. `say_refused` and `say_failed` (lines 174, 179) print under the same gap. | Rename to a convention name such as `fetch_smtp`, with the `Routes` field and the two test monkeypatches; rename the two printers `write_*`. |
| F3 | advisory | tests/test_alert.py:1 | The file is 468 lines against ADR-015's "about 300". Precedent is looser for tests (tests/test_land.py is 677, tests/test_intake.py 423), so this is for the weekly review. | Split the Keychain, Hermes and SMTP reader tests (lines 384 to 427) into their own file if the cap is meant to hold for tests. |

## Verdict

PASS

## Notes

- **Reviewed patch:** sha256 prefix `0b0f5d408becbe8d`, matching the `.sha` file. The five files in the diff are the five named Outputs.
- **Not run:** pytest was not run, since the sandbox is read-only. "Green after" is the builder's claim; I traced every test against the code by reading and found none that should fail. "Red before" holds trivially, because all five files are new.
- **Docstrings:** the diff has none, and I raise no finding. ADR-034 (accepted) strikes ADR-015's docstring clauses and tells reviewers not to ask for them.
- **Handoff items 1 to 9:** each is met in code and has a test.
  - **Recipient:** the address is a constant in `kgme/alert.py`, and no argument, config key or environment variable reaches it.
  - **Lock:** the count, the slug check and the intent line run under one `flock` in the main checkout's git directory. The send runs outside it, behind the open intent.
  - **Secret:** the password travels only on `security`'s stdout and into `server.login`. It appears in no argument list, and errors are reported by type name only.
  - **Ledger and dry run:** ledger lines hold the slug, the route and the result, never the text. `--dry-run` reads the ledger only and writes nothing.
- **Not built on redaction alone:** the 39-character slug cap is what keeps a slug from matching `redact`'s 40-character token pattern.
- **Why F1 is not blocking:** ADR-043 §4 frames code refusal as "what it can recognise". The two signs are rare and the fix is one line, but it is a real gap against item 5's wording.
- **Choice beyond the handoff:** an intent with no recorded outcome (a crash mid-send, or an outcome write that failed) refuses that slug for good. This is the conservative reading of "one send", and the report states it.
- **Outcome class:** every failed outcome is recorded as `blocking`, including timeouts. That is defensible once both routes are exhausted.
- **Command registry:** `kgme/commands/alert.py` is a direct command with no `ORDER`, so it sorts last in the epilog. The fixed epilog prefix in `tests/test_commands.py:193` and the eighteen-subcommand set in `tests/test_smoke.py:82` should be unaffected.
- **For the integration review:**
  - `make check` was not run here.
  - Acceptance steps 2 and 3 are live and pending with Michou, as the report says.
  - The report flags that the argument shape of `hermes -p default send --to telegram "<text>"` is an assumption, not yet confirmed against `hermes send --help`.
  - The second sentence is composed by code as `Answer in the chat "<name>".`, which Michou judges at step 2.
