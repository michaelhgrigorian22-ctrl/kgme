---
id: AUDIT-0423
type: report
status: final
handoff: HANDOFF-0154
author: claude-code
source: inferred
sources: ["HANDOFF-0154", "HANDOFF-0146", "AUDIT-0412", "AUDIT-0414", "ADR-009", "ADR-016", "ADR-034", "kgme/commands/intake.py", "kgme/intake.py", "kgme/intake_io.py", "kgme/intake_file.py", "kgme/intake_extract.py", "kgme/capture_io.py"]
tier: 2
created: 2026-12-25T17:00:00-08:00
period: 2026-12-25
---

# HANDOFF-0154: the intake command, and the faults fixed before real mail

`kgme intake` works against a fake mailbox. **It has never read a real mail, and it cannot yet:** no code opens a mailbox, because the address and its login do not exist. Until they do, `read` says what is missing and stops.

## The command

| Command | What it does |
|---|---|
| `kgme intake read` | fetches new mail, sorts it, and lists what changed |
| `kgme intake list [--all]` | shows what waits, what is still missing, and what the last run dropped or held; `--all` shows every run |
| `kgme intake file ID [--as remind]` | files an item as the rule said, or lower |
| `kgme intake ask ID` | keeps an item as a question for Michou |
| `kgme intake drop ID [--why "..."]` | drops an item; a reason that looks like it holds a code is refused |
| `kgme intake release ID` | lets a held message past the classifier once, on the next read |

Every subcommand takes `--dry-run`, which opens no mailbox and writes nothing. None sends mail.

## What changed since AUDIT-0414
- **F3, slow text.** The 20,000 character limit is applied to the decoded text before any pattern runs. The two patterns the audit names now take time in proportion to the length.
- **F6, an outage.** An unanswered mail is tried again after 5 minutes, then 10, then 20, up to once a day, for as long as it takes. It is never held for that reason, and it does not block the mail behind it.
- **F2, a cleared folder.** Each message's result and each item's route, date and title go in the ledger. After a clean, everything is restored from there and no message is read again.
- **F1, provenance.** A filed item is written as `source: fetched` with `origin: "mail:<message id>"`. A capture of Michou's own words is written as before.
- **F7, the model.** The extractor has its own default, `claude-haiku-4-5-20251001`. That is the id the picker and the canaries already use; it was not called in this build.
- **F5, two modules.** `kgme/intake_io.py` reads and cannot reach capture. `kgme/intake_file.py` files and never sees the mailbox. Every module is under 300 lines.
- **F4, the approval test** now sees every form of import.
- **F8.** Intake stays a command with `--dry-run`, by the conductor's ruling.

## Found on the way, and fixed
- **Four more slow spots.** A mail of blank lines took 3.4 seconds at 20,000 characters, the worst of all. The others were long unbroken text in the secret check, a long content header, and deeply nested parts.
- **A crafted `From` header stopped the whole run.** Thousands of nested brackets raised an error on every run, so no mail behind it was read. It is now only counted.

## What the login step needs from Michou
Unchanged from AUDIT-0412: an address that receives only this, its login by his own hand, the message for Instinct, and an `[intake]` table in `kgme.toml`:

| Key | What it is |
|---|---|
| `sender` | the exact address Instinct sends from |
| `provider` | the name the mail provider writes first in `Authentication-Results` |
| `employer` | a list of employer names and mail domains to keep out |
| `threshold` | optional; the classifier's limit, 0.5 when absent |
| `model` | optional; the model that reads the mail, the cheap one above when absent |
| `classify` | optional; `false` switches the classifier off, on when absent |

A small piece of code that opens the mailbox and passes it to the command is also still to be written.

## Choices to know about
- **Titles of waiting items are now in the ledger,** which is in git. Without them a cleared folder would lose what waits, or read it again and file it twice under a new name. They pass the same screen for codes and employer names first. A restored item has lost its other details, and says so.
- **A message is known by its `Message-ID`.** The same mail delivered twice is read once.
- **A release only lifts the classifier's hold.** A mail that is too long, cannot be parsed, or holds a code stays out.
- **The classifier trains itself** from the planted examples when no model file exists, so a cleared folder does not stop intake. A damaged file still holds everything.

## Known limits
- **HTML counts towards the length limit, tags included.** A heavily formatted mail can be held although its text is short. Instinct is asked for plain text.
- **A cheap model may misread more.** One malformed reply still drops the whole message, listed with that reason, and a release does not bring it back.
- **A held or dropped row is listed in full once,** then only counted. `list --all` shows it again.
- **If the machine stops between writing a note and recording it, the folder is then cleared, and the item is filed on a later day,** the note can be written twice.

## How it was tested
The slow-text and outage tests were run against the old code and failed there, then passed on the new. The other tests were written before the code but not run against the old version. Time is measured as processor time, so other work on the machine does not count, and growth is compared with a margin of three times.

## How to check it
`uv run --frozen pytest -q tests/test_intake_command.py tests/test_intake.py tests/test_intake_extract.py tests/test_capture.py`

## How to remove it
Delete `kgme/commands/intake.py`, the four `kgme/intake*.py` modules, their three test files and `logs/scratch/intake/`. The `origin` argument in `kgme/capture_io.py` can stay; nothing else uses it.
