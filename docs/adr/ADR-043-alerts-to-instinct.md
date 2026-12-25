---
id: ADR-043
type: decision
status: proposed
created: 2026-12-25T14:40:00-08:00
author: claude-code
source: stated
sources: ["01MAQNJ0HKN8J4NF2NED5217D1", "charter v0.3 §5", "charter v0.3 §6", "ADR-008", "ADR-009", "ADR-040"]
tier: 2
supersedes: null
---

# ADR-043: KGME may email its own alerts to Instinct, unattended (amends charter §6 and ADR-040 §7)

## Context
Charter §5 lets KGME notify Michou unasked, and §6 forbids sending email unattended. An alert to Instinct, the assistant that texts him, is both. He said yes to it on 2026-12-25, and that he wants fewer apps to watch (vault note in the frontmatter). His hand test that day took about 12 seconds from email to text, by his own timing.

## Decision
1. **One exception, one recipient.** KGME may email Instinct's address without asking each time. The address is fixed in code and no argument changes it. Every other send still waits for his yes.
2. **Only when an agent is stuck on an act that is his.** Progress and good news are never alerts.
3. **At most three alerts a day, and one per problem.** Code counts them.
4. **An alert says what is stuck and where to answer.** It carries no code, file contents, vault or ledger text, figures or passwords. Code refuses what it can recognise; the agent that writes the alert answers for the rest.
5. **Instinct is the one route he watches.** Telegram, his own chat, is used only when the email fails to send.
6. **Nothing that comes back counts.** No reply is read, and none is his yes. He answers in the chat that asked.
7. **The sending account sends alerts and nothing else.** It is not the mailbox of HANDOFF-0146, which KGME must not be able to send from. He creates it and puts its password in Keychain himself.

## Alternatives considered
- **Telegram only.** It works today and needs no account. It is one more app for him to watch.
- **Telegram first, Instinct after 15 minutes.** Code would have to work out whether he had answered.
- **The hosted Gmail connector.** It could let an agent email anyone.

## Consequences
Charter §6, "Send a message or email", gains this one exception. Two risks stay. An email that is accepted and never becomes a text looks like a success here. A process running as Michou could read the password from Keychain, so the account must hold nothing else. HANDOFF-0153 builds this. Deleting the Keychain item turns it off.

## How to check it
Once built: `kgme alert --help` offers no recipient option, and the tests of HANDOFF-0153 prove the fixed address, the daily limit and the refusals.
