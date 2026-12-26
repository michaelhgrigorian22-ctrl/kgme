---
id: AUDIT-0455
type: report
status: final
handoff: HANDOFF-0163:sender
author: codex
source: inferred
sources: ["HANDOFF-0163:sender", "staged diff sha256 cdb9b9d552757250e668ea91b0785305119abfdd7ab209b406d61854d237cfd9"]
tier: 2
created: 2026-12-25T20:48:10-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0163:sender, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `cdb9b9d552757250e668ea91b0785305119abfdd7ab209b406d61854d237cfd9`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:53 | The report names the session fields (`source`, `user_id`, `chat_id`, `chat_type`, `origin_json`) and the code depends on the literal `dm` (kgme/yes.py:26), but the report says his live database was not opened and gives no source for either. Nothing in `docs/` or the repo records the Hermes schema. If Hermes writes another column name or another word for a direct chat, Telegram is refused even with the key set (the safe side, and the refusal says which reason). | State in the report where the field names and `dm` come from (Hermes version and file), or have the conductor confirm them by field name against the live database when he first sets the key. |
| F2 | advisory | kgme/rules_io.py:111 | `read_answer` is called without an id, so `kgme rule set` refuses every Telegram message. With the key set, its refusal would say "no plain id is given for him", which is then untrue. Outside this task's Outputs, safe side, named in the report and covered by the ruling of 2026-12-25. | The follow-up the report names: pass `yes.telegram_user(settings)`. |
| F3 | advisory | tests/test_yes.py:44, :229 | Two edits outside the task's Outputs (`telegram` to `gui`). Verified: only those two lines change and no assertion changes. They are needed, since the older cases would otherwise be refused for the sender rather than for what each case tests. | None; allowed by the conductor's ruling. |
| F4 | advisory | kgme/yes.py:55, :63, :143, :156; kgme/yes_io.py:44 | The new functions and both modules carry no docstrings, against ADR-015's letter. The files had none before this diff, so the diff follows the existing style of these two files. | Weekly review: decide whether ADR-015's docstring rule is enforced for `kgme/yes*.py` as a whole. |
| F5 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:44 | Setting the key puts his account id in tracked, pushed `kgme.toml`, hence in git history. The handoff bars the id from the report, tests, ledger and errors, not from git, and the report says so plainly. | Weekly review: consider whether the id belongs somewhere untracked. |

## Verdict

PASS

## Reviewer text

Reading is finished; here is the review.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:53 | The report names the session fields (`source`, `user_id`, `chat_id`, `chat_type`, `origin_json`) and the code depends on the literal `dm` (kgme/yes.py:26), but the report says his live database was not opened and gives no source for either. Nothing in `docs/` or the repo records the Hermes schema. If Hermes writes another column name or another word for a direct chat, Telegram is refused even with the key set (the safe side, and the refusal says which reason). | State in the report where the field names and `dm` come from (Hermes version and file), or have the conductor confirm them by field name against the live database when he first sets the key. |
| F2 | advisory | kgme/rules_io.py:111 | `read_answer` is called without an id, so `kgme rule set` refuses every Telegram message. With the key set, its refusal would say "no plain id is given for him", which is then untrue. Outside this task's Outputs, safe side, named in the report and covered by the ruling of 2026-12-25. | The follow-up the report names: pass `yes.telegram_user(settings)`. |
| F3 | advisory | tests/test_yes.py:44, :229 | Two edits outside the task's Outputs (`telegram` to `gui`). Verified: only those two lines change and no assertion changes. They are needed, since the older cases would otherwise be refused for the sender rather than for what each case tests. | None; allowed by the conductor's ruling. |
| F4 | advisory | kgme/yes.py:55, :63, :143, :156; kgme/yes_io.py:44 | The new functions and both modules carry no docstrings, against ADR-015's letter. The files had none before this diff, so the diff follows the existing style of these two files. | Weekly review: decide whether ADR-015's docstring rule is enforced for `kgme/yes*.py` as a whole. |
| F5 | advisory | docs/audit/2026-12-25-a-yes-from-him.md:44 | Setting the key puts his account id in tracked, pushed `kgme.toml`, hence in git history. The handoff bars the id from the report, tests, ledger and errors, not from git, and the report says so plainly. | Weekly review: consider whether the id belongs somewhere untracked. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `cdb9b9d552757250`, matching the `.sha` file. pytest was not run (read-only sandbox), so the red-before and green-after counts (36 of 48 red, then 120 and 70 passing) are the report's statement, not mine. The 48 cases do add up from the parametrisation.
- **What 1 (his id, direct chat, key optional):** `sender_doubt` refuses in order: no key, any empty field, any type but `dm`, then any id but his in both `user_id` and `chat_id`. Any source that is not `local` or `gui` takes the Telegram path, so it fails closed. `telegram_user` accepts only ASCII digits with no leading zero and rejects bools, floats, lists and padded strings.
- **What 2 (`local` and `gui` unchanged):** they return no doubt before the key is looked at; tested with and without the key, with and without the columns.
- **What 3 (missing column, empty sender, group):** `read_select` reads `PRAGMA table_info` and substitutes `NULL` for any absent column, built only from the constant `SENDER` tuple, so there is no injection path. The old-database test also asserts the database was not reported as unreadable.
- **What 4 (one-line reason, no id or message):** reasons are four constants; `assert_refused` checks one line and the absence of both ids, the group id and the quote in stdout, stderr and the ledger. `Message` keeps only the reason string, tested by `repr`.
- **ADR-015:** `yes.py` stays pure logic with no effect imports; the one new effect is `read_select`. Files are 211, 149 and 163 lines. No TODO, no subprocess, no new dependency.
- **Other callers:** `tests/test_desk_notes.py` builds `Message` without `doubt` and is unaffected by the default.
- **Acceptance:** item 1 (`make check`) is not shown by this task's evidence. Item 2 is the conductor's to judge. Both belong to the integration review.
