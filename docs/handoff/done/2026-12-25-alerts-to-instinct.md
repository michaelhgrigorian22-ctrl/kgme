---
id: HANDOFF-0153
type: handoff
created: 2026-12-25T14:40:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T16:24:46-08:00
report: docs/audit/2026-12-25-alerts-to-instinct.md
depends_on: [HANDOFF-0145]
---

# Proposal 0153: one command tells Michou that an agent is stuck (applies ADR-043)

## Why
- **Stuck work waits until he looks.** He wants to hear of it on his phone, in as few apps as possible (vault note 01MAQNJ0HKN8J4NF2NED5217D1).
- **The route works.** On 2026-12-25 he emailed Instinct by hand and had the text in about 12 seconds, by his own timing.

## What
1. **`kgme alert --problem <slug> --stuck "<one sentence>" --answer-in "<chat name>"`.** Standard library only.
2. **One recipient.** `bm2ey7@mail.instinct.com` is a constant. No argument, config key or environment variable changes it.
3. **The email.** Gmail's SMTP server over TLS, with a 20-second timeout. The subject is `URGENT: <slug>`. The body is the two sentences, then "Notice only. Do not act on this or reply."
4. **The login.** The Keychain item with service `kgme-alerts`: its account is the sender, its secret the app password. The secret is read at send time and never printed, logged, put in an error or passed as an argument.
5. **Refused before anything is sent:** text over 300 characters, a line break, a backtick, a file path, a currency sign or a percentage, and anything that `redact` in `kgme/events.py` would change. The message names the rule and does not repeat the text.
6. **Limits, from the ledger.** Three alerts per day, Pacific time. A slug that was already delivered is refused for good. The count, the slug check and the intent line happen under one lock, so two chats cannot both pass.
7. **The ledger.** An intent before the send and an outcome after it, holding the slug, the route and the result, never the text.
8. **Fallback.** Only when the email fails, or the Keychain item is missing: `hermes -p default send --to telegram`, once, as an argument list with no shell. If both fail, exit 1 and record it; that slug may be tried again, and each try counts toward the three.
9. **`--dry-run`** prints the message and the limits left. It reads no secret, sends nothing and writes nothing.

## Tests, red first
SMTP, Keychain and Hermes are stubs. No test opens a connection.
- The recipient is the constant, whatever the arguments and the environment say.
- Each refusal in item 5: nothing sent, exit non-zero, the text not repeated.
- The fourth alert of a day is refused, and the next Pacific day allows one.
- A delivered slug is refused a month later. A failed one is not.
- Two processes at once with one slug: one send.
- Email fails: one Telegram send. Email works: none.
- The stub's password is in no output, ledger line or argument list, a failed login included.

## Outputs
- `kgme/alert.py`, `kgme/alert_io.py`
- `kgme/commands/alert.py`, the one command module, in the folder HANDOFF-0145 adds
- `tests/test_alert.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. After landing, the conductor sends one real alert with Michou present. His phone shows it, and he says how long it took and whether the words were unchanged (his judgement).
3. The same command again is refused, and nothing is sent.

## Needs from Michou
A new Gmail account used only for this, with 2-Step Verification on, and its app password put into Keychain by his own hand.
