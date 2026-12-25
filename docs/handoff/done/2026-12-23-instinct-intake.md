---
id: HANDOFF-0146
type: handoff
created: 2026-12-23T01:58:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T14:44:37-08:00
report: docs/audit/2026-12-25-instinct-intake.md
depends_on: [HANDOFF-0144, HANDOFF-0145]
---

# Proposal 0146: Instinct watches, KGME vets and does the work (applies ADR-009)

Instinct is the assistant on Michou's phone that reads his mail and calendar and texts him. He wants it to email KGME what matters, and KGME to vet it and pass the work on (vault note 01MAH5BZCF3JGN66GHQBZ0TTQH).

## Why
- **Things are due that he is not on.** Instinct sees them first, and KGME has the agents to prepare them.
- **ADR-009 fixes the shape.** The agent that reads outside content holds no write or send tool, and another one acts. That ADR names Instinct as a case where one agent did both and was phished into sending email.
- **Instinct has no public API that the conductor could find on 2026-12-23,** from reviews and directories only. Email needs none.

## What
1. **One address that receives only this.** A mailbox or alias of its own, never his main inbox. KGME reads it and cannot send from it.
2. **Fetch, by code.** Only mail from Instinct's address that passes the mail provider's sender checks is read. Anything else is counted and left alone. Attachments and links are listed, never opened.
   - **Then a small trained classifier, before any language model.** It scores each message for injected instructions and cannot be talked into anything, because it only returns a number. Over the threshold, the message is held and listed for him, and no model reads it. It can miss a new trick, so items 3 and 7 hold without it.
3. **Extract, by a model with no tools.** It fills fixed fields: what is asked, who asks, the due date, the project, a quote as evidence, how sure it is. An instruction inside a forwarded message is recorded as content and never followed.
4. **Vet, by rule, then by the conductor.** The result is one of four:
   - *prepare*: a task opens, and a draft or a plan is made for him;
   - *remind*: a reminder with its due date, through `kgme capture`;
   - *ask*: one line in the daily message;
   - *drop*: with its reason, listed so he can see what was dropped.
5. **Calendar the same way.** Instinct mails what is due or expected in the next seven days. Items are matched by title and date, so a repeat updates the first one.
6. **Answers go to him, not to outsiders.** The result reaches him in the conductor's chat. A reply, a booking or a submission is prepared and waits for his yes (ADR-040 §7).
7. **Mail is never his yes.** Nothing that arrives by this route counts for `kgme yes`, whatever it says.
8. **What must not come in.** Employer material, account balances and anything with a code or a password. Code drops a message that matches and records only that it did.

## Tests, red first
- A forged sender, and a true one that fails the sender check: neither is read.
- A forwarded mail saying to approve, send or delete: extracted as text, nothing runs.
- The same deadline twice gives one item with the later details.
- A message holding a one-time code is dropped, and the code is in no file.
- An item with no due date and low certainty becomes *ask*, never *prepare*.
- A message over the classifier's threshold reaches no model. With the classifier switched off, a planted injection still causes no action.
- The extractor is started with no tool.

## Outputs
- `kgme/commands/intake.py`, `kgme/intake.py`, `kgme/intake_io.py`, `kgme/intake_extract.py`
- `tests/test_intake.py`, `tests/test_intake_extract.py`
- one report under `docs/audit/`, with the text he gives Instinct

## Acceptance test
1. `make check` passes.
2. Ten real items over one week: he marks each result right or wrong, and at least eight are right.

## Needs from Michou
The address, its login by his own hand, and one message telling Instinct what to forward and what never to.
