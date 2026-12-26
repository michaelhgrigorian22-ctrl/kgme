---
id: AUDIT-0456
type: report
status: final
handoff: HANDOFF-0163:sender
author: codex
source: inferred
sources: ["HANDOFF-0163:sender", "staged diff sha256 cdb9b9d552757250e668ea91b0785305119abfdd7ab209b406d61854d237cfd9"]
tier: 2
created: 2026-12-25T20:57:37-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0163:sender, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `cdb9b9d552757250e668ea91b0785305119abfdd7ab209b406d61854d237cfd9`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:53 | Still open. The report names the session fields and the code depends on the literal `dm` (kgme/yes.py:26). The report gives no source for either and says the live database was not opened. A search of the repo for `chat_type` and `origin_json` finds only this diff's files. If Hermes uses another column name or another word for a direct chat, Telegram is refused even with the key set. That is the safe side, and the refusal names a reason. | State in the report which Hermes version and file the field names and `dm` come from, or have the conductor confirm them by field name against the live database when he first sets the key. |
| F2 | advisory | kgme/rules_io.py:111 | Still open. `read_answer` is called without an id, so `kgme rule set` refuses every Telegram message. With the key set, the refusal would say "no plain id is given for him", which is then untrue. This is outside the task's Outputs, on the safe side, named in the report and covered by the conductor's ruling. | The follow-up the report names: pass `yes.telegram_user(settings)`. |
| F3 | advisory | tests/test_yes.py:44, :229 | Two edits outside the task's Outputs, `telegram` to `gui`. Verified in the patch: only those two lines change, and no assertion changes. | None; allowed by the conductor's ruling. |
| F4 | advisory | kgme/yes.py:55, :63, :143, :156; kgme/yes_io.py:44 | Still open. The new functions have no docstrings, and neither module has one, against the letter of ADR-015. The diff follows the existing style of these two files. | Weekly review: decide whether ADR-015's docstring rule is enforced for `kgme/yes*.py` as a whole. |
| F5 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:44 | Still open. Setting the key puts his account id in the tracked, pushed `kgme.toml`, and so in git history. The handoff does not bar that, and the report says it plainly. | Weekly review: consider whether the id belongs somewhere untracked. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:53 | Still open. The report names the session fields and the code depends on the literal `dm` (kgme/yes.py:26). The report gives no source for either and says the live database was not opened. A search of the repo for `chat_type` and `origin_json` finds only this diff's files. If Hermes uses another column name or another word for a direct chat, Telegram is refused even with the key set. That is the safe side, and the refusal names a reason. | State in the report which Hermes version and file the field names and `dm` come from, or have the conductor confirm them by field name against the live database when he first sets the key. |
| F2 | advisory | kgme/rules_io.py:111 | Still open. `read_answer` is called without an id, so `kgme rule set` refuses every Telegram message. With the key set, the refusal would say "no plain id is given for him", which is then untrue. This is outside the task's Outputs, on the safe side, named in the report and covered by the conductor's ruling. | The follow-up the report names: pass `yes.telegram_user(settings)`. |
| F3 | advisory | tests/test_yes.py:44, :229 | Two edits outside the task's Outputs, `telegram` to `gui`. Verified in the patch: only those two lines change, and no assertion changes. | None; allowed by the conductor's ruling. |
| F4 | advisory | kgme/yes.py:55, :63, :143, :156; kgme/yes_io.py:44 | Still open. The new functions have no docstrings, and neither module has one, against the letter of ADR-015. The diff follows the existing style of these two files. | Weekly review: decide whether ADR-015's docstring rule is enforced for `kgme/yes*.py` as a whole. |
| F5 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:44 | Still open. Setting the key puts his account id in the tracked, pushed `kgme.toml`, and so in git history. The handoff does not bar that, and the report says it plainly. | Weekly review: consider whether the id belongs somewhere untracked. |

## Verdict
PASS

## Notes
- **Reviewed:** the patch with sha256 prefix `cdb9b9d552757250`, as given. I could not recompute the hash in a read-only session. I ran no tests or tools, so the red-then-green and pass counts rest on the report.
- **The task's What holds on reading:**
  - A Telegram message counts only with a plain configured id, `chat_type == "dm"`, and both `user_id` and `chat_id` equal to it.
  - `local` and `gui` are unaffected, including on a database without the sender columns.
  - A doubted message cannot hide a valid one from the apps.
  - Refusals are one line and carry neither the id nor the message.
- **Other callers:** `read_answer` has two callers, `run_yes` and `rules_io`. The latter gets the default empty id, so it fails closed.
- **Tests:** the new file has 48 cases by my count, matching the report. The 12 it says were green from the start are consistent with the old behaviour.
- **Acceptance:** the report gives no `make check` result and leaves "his next yes in the app" to the conductor. Both belong to the integration review, so I raised no finding on either.
- **ADR-015 size and effects:** both modules are under 300 lines. The new database read is named `read_select`, and the sender logic stays pure in `kgme/yes.py`.
