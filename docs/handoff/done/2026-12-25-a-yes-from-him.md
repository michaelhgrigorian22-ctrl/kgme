---
id: HANDOFF-0163
type: handoff
created: 2026-12-25T20:30:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T20:48:10-08:00
report: docs/audit/2026-12-25-a-yes-from-him.md
depends_on: [HANDOFF-0144]
---

# Proposal 0163: a yes counts only when he sent it

## Why
`kgme yes` looks for his quote in the Hermes databases. The query in `kgme/yes_io.py` keeps messages by role and source, and `telegram` is one of the sources. It never reads who sent the message. A person let into a Telegram chat with the bot could write the words, and a conductor that quotes them would record his approval. `gpt-6.3-astra` found this in the trial of 2026-12-25, on the first diff of HANDOFF-0144, and it is still true on `main`. It is unlikely, and it is his approval.

## What
1. **A Telegram message counts only from his own id, in a direct chat.** The id is an optional key, `[yes] telegram_user`. With the key absent or empty, no Telegram message counts.
2. **The other two sources stay as they are.** `local` and `gui` are the apps on his own machine and phone, behind his own login. The report says what the database holds for them, by field name only, and whether anyone else could appear there.
3. **A missing column, an empty sender or a group chat** is not his. A database without those columns still serves the other two sources.
4. **The refusal says why** in one line, without printing the id or the message.

The key's value is an account id. It never appears in the report, a test, the ledger or an error.

## Tests, red first
- A Telegram message with his quote and no key set: refused.
- With the key set: his id in a direct chat counts; another id, a group chat and an empty sender do not.
- `local` and `gui` messages count as today, with and without the key.
- An old database without the sender column: Telegram refused, the others served.

## Outputs
- `kgme/yes.py`, `kgme/yes_io.py`
- `tests/test_yes_sender.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. His next yes in the app is still found. (judge: conductor)

## Needs from Michou
Nothing now. If he wants a yes on Telegram to count, he sets the key.
