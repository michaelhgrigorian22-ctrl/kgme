---
id: AUDIT-0454
type: report
status: final
handoff: HANDOFF-0163
author: claude-code
source: inferred
sources: ["HANDOFF-0163", "HANDOFF-0144", "ADR-034", "ADR-040", "kgme/yes.py", "kgme/yes_io.py", "kgme/rules_io.py", "tests/test_yes.py", "tests/test_yes_sender.py"]
tier: 2
created: 2026-12-25T20:33:00-08:00
period: 2026-12-25
---

# HANDOFF-0163: a yes counts only when he sent it

Built on `crew/HANDOFF-0163/sender`. `kgme yes` now takes a Telegram message only when its session's `chat_type` is `dm` and both `user_id` and `chat_id` are his id. In a Telegram direct chat those two are the same number. Everything else on Telegram is refused.

## What is refused, and what it says
The refusal is one line. It gives the reason and never the id or the message.

| Case | Reason given |
|---|---|
| no key, or a value that is not a plain id | no plain id is given for him |
| a missing column, an empty sender, chat or chat type | its database does not say who sent it and where |
| a group, a channel, any type but `dm` | it is not from a direct chat |
| another id, or his id in another chat | it is not from his own id in his own chat |

The columns are read before the query, so a database without them still serves `local` and `gui`. The id is compared in memory and dropped: the message object keeps only the reason.

## The key, if he wants Telegram to count
`kgme.toml` was not edited. The lines, with a made-up value:

```toml
[yes]
telegram_user = "1234567890"
```

A plain id is digits only, as text or a number, with no leading zero. `kgme.toml` is tracked and pushed, so the id would be in git history. That is his choice when he sets it.

## What a session can and cannot say
A message row has no sender. The sender is known only for its session.
- **Direct chat:** only he and the bot are in it, so the session's sender is the message's sender.
- **Group chat:** many people can write in one session, and the row cannot say which one did. So no group message counts, even one he wrote. He says it in the direct chat or in the app.
- **Forwarded text:** if he forwards someone's words into the direct chat, nothing read here tells them from his own.

## `local` and `gui`
They count exactly as before. Their sessions have the same fields: `source`, `user_id`, `chat_id`, `chat_type`, `origin_json`. This change does not read those fields for them, and his live database was not opened, so whether they are filled there is not checked.

Could anyone else appear there? Not another Telegram user. But anyone at his unlocked Mac could, and so could any program there that starts a Hermes session under one of those sources. Neither is new, and neither is closed here.

## Tests
- **Red first:** 36 of the 48 cases in `tests/test_yes_sender.py` failed before the check existed, among them no key, bad key values, another id, group, empty sender and old database. The 12 that were green from the start are the ones where a message must count: his id in a direct chat (4) and the two apps (8).
- **`tests/test_yes.py`:** two edits by the conductor's ruling, the default source of `say` and the source in one raw insert, from `telegram` to `gui`. No assertion changed.
- **Now:** `tests/test_yes.py` and `tests/test_yes_sender.py` pass (120), and `tests/test_rules.py` passes unedited (70), its four borrowed tests included.

## Follow-ups
1. `kgme/rules_io.py` calls `read_answer` without an id, so `kgme rule set` refuses every Telegram message even with the key set. That is the safe side. The fix is to pass `yes.telegram_user(settings)`.
2. Acceptance line 2, his next yes in the app, is the conductor's to judge.

## How to check it
`uv run --frozen pytest -q tests/test_yes_sender.py`
