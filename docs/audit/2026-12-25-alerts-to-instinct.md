---
id: AUDIT-0424
type: report
status: final
handoff: HANDOFF-0153
author: claude-code
source: inferred
sources: ["HANDOFF-0153", "ADR-043", "ADR-016", "ADR-034", "kgme/alert.py", "kgme/alert_io.py", "kgme/commands/alert.py", "tests/test_alert.py"]
tier: 2
created: 2026-12-25T16:30:00-08:00
period: 2026-12-25
---

# HANDOFF-0153: one command tells Michou that an agent is stuck

The command is built and tested against stubs. **No real alert has been sent.** Acceptance steps 2 and 3 are pending, with Michou present.

## What works now
`kgme alert --problem <slug> --stuck "<one sentence>" --answer-in "<chat name>"`

- **It emails Instinct**, at an address fixed in `kgme/alert.py`. There is no recipient option.
- **If the email fails, or the Keychain item is missing, it tries Telegram once.** If both fail it exits 1, and that problem may be tried again.
- **Three tries a day, Pacific time, and one delivered alert per problem, ever.** The count, the check and the intent line happen under one lock.
- **`--dry-run`** prints the message and how many alerts are left. It reads no secret and writes nothing. It exits 2 if the real command would be refused.

Exit codes: 0 delivered, 1 failed, 2 refused.

## Choices to know about
- **A try that never recorded a result is not repeated.** If the process dies mid-send, the alert may have arrived, so that slug stays refused. Use another slug.
- **Slugs are lowercase words joined by hyphens, at most 39 characters.** The ledger's redaction treats 40 or more as a secret.
- **The text rules are strict.** Any slash, `~` or name like `notes.txt` counts as a file path, so "and/or" is refused. "Percent" in words is refused too. Reword and try again.
- **Refusals are not written to the ledger.** The handoff asks for an intent and an outcome, and a refusal has neither. The message on screen names the rule, not the text.
- **Errors are reported by type only**, such as `SMTPAuthenticationError`, because a mail server's own words could repeat something private.

## Pending: Michou makes the sending account
He does this by his own hand. No agent does any of it or sees the password.

1. Create a new Gmail account, used only for this. It must not be the mailbox of HANDOFF-0146 (ADR-043 §7).
2. In that account, open Google Account, Security, and turn on 2-Step Verification.
3. Open `https://myaccount.google.com/apppasswords`, create an app password named `kgme-alerts`, and keep the page open. It shows 16 letters.
4. In his own Terminal, not in an agent's chat, run this with the new address in place of `NEW_ADDRESS`:

   `security add-generic-password -U -s kgme-alerts -a NEW_ADDRESS -w`

   `-w` comes last with nothing after it, so the command asks for the password and it stays out of the shell history. Paste the 16 letters, press Return, then paste them again. Nothing shows while pasting. Spaces do not matter.
5. Check that the item exists, without showing the password: `security find-generic-password -s kgme-alerts`. The `"acct"` line shows the address.
6. Close the app password page.

Adding the item with `security` lets the same tool read it later without a prompt. An item made in the Keychain Access app may ask him each time, and an unanswered prompt becomes a Telegram message after 20 seconds.

To turn alerts by email off: `security delete-generic-password -s kgme-alerts`. Telegram is then used instead.

## Pending: the conductor's acceptance, with Michou present
1. Confirm that `hermes -p default send --to telegram "<text>"` takes the message as its last argument (`hermes send --help`). This session may not run hermes, so it is an assumption.
2. After landing, run the command once with `--dry-run`, then for real:

   `uv run --frozen kgme alert --problem first-real-alert --stuck "This is the first real alert from KGME" --answer-in "KGME conductor"`

   It should say `sent by email`. His phone shows the text; he says how long it took and whether the words were unchanged.
3. Run the same command again. It should be refused with exit 2, and nothing arrives.

## What was checked
- **`tests/test_alert.py`, with stubs only.** No test opens a connection, reads the Keychain or runs hermes.
- **Two real processes with one slug send once.** With the shared lock taken out by hand, that test failed with two sends; the lock was then put back.
- **Not checked:** Gmail accepting the login, the real Keychain, hermes, and whether an accepted email becomes a text. An email that is accepted and never becomes a text looks like a success here (ADR-043, Consequences).

## How to check it
`uv run --frozen pytest -q tests/test_alert.py`

## How to remove it
Delete `kgme/alert.py`, `kgme/alert_io.py`, `kgme/commands/alert.py` and `tests/test_alert.py`, and the Keychain item. Nothing else imports them.
