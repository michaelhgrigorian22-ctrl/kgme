---
id: HANDOFF-0144
type: handoff
created: 2026-12-23T01:48:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-23T04:20:35-08:00
report: docs/audit/2026-12-23-land-without-a-paste.md
depends_on: [HANDOFF-0142]
---

# Proposal 0144: landing, undo and his yes, with no terminal (applies ADR-040)

Built right after 0142 and before everything else: each later handoff lands through it. It is the last one that lands by his paste.

## Why
- **`read_refusal` in `kgme/land_io.py` stops on any protected path** and prints an approve line for his terminal.
- **`check_adr` in `kgme/commit.py` refuses any ADR status but `proposed`,** so each acceptance is a script he pastes.
- **His word already opens a handoff** (`kgme handoff open --word`), but the words are recorded as the conductor quotes them. Nothing checks them.

## What
1. **Two PASSes instead of the stop.** For a protected diff, `kgme land` asks that the whole diff be covered twice, by two reviewer ids that differ from each other and from the builder. With one, it refuses and names what is missing. ADRs leave the protected list.
2. **`kgme review --second`** reviews a diff that already has a PASS, with another model, as its own cycle. The same-diff halt does not fire on it.
3. **Keys that still need his yes:** a diff that changes `[providers]`, a `tier1` path or a budget key in `kgme.toml` lands only with a yes on record that names the handoff.
4. **`kgme yes <act> <id> --words "<quote>"`.** Acts: `open`, `accept`, `land`, `undo`, `override`, `remove`. It opens the Hermes databases read-only and looks for the quote in a message of role `user` from the last 24 hours, in a chat with him. A message that Hermes generated (a bracketed notice, a carried-over context block, a board or subagent session) never counts. Quotes under two characters are refused. One message can serve several acts, each its own ledger line with the message id.
5. **`kgme land undo <id>`** reverts that landing's merge commit, runs the check, commits and pushes. On a red check or a conflict it puts the tree back and says so. It needs a yes.
6. **The diff sheet.** After a protected landing, one page in the scratch folder: files, each changed limit before and after, both reviewers with audit ids, the undo words. A ledger note carries its path, and the conductor sends it to him.
7. **`kgme commit` takes an accepted ADR** when a yes for it is on record, or the handoff that applies it has landed.

## Tests, red first
- Protected, one PASS: refused. Two from one model: refused. Two from two models: lands, sheet written.
- A diff that edits the landing rules is judged by `main`'s copy.
- A budget change with two PASSes and no yes: refused.
- A quote that only the assistant said, one in a generated notice, one 25 hours old: each refused.
- Undo restores the earlier tree. Undo on a conflict changes nothing.
- An ADR accepted with no yes and no landed handoff: refused.
- Databases are unchanged after a read, and no message text but the quote reaches the ledger.

## Outputs
- `kgme/land.py`, `kgme/land_io.py`, `kgme/land_undo.py`, `kgme/yes.py`, `kgme/yes_io.py`
- `kgme/commit.py`, `kgme/commit_io.py`, `kgme/review.py`, `kgme/review_run.py`, `kgme/cli.py`, `kgme/cli_parser.py`
- `tests/test_yes.py`, `tests/test_land_two.py`, `tests/test_land_undo.py`, `tests/test_land.py`, `tests/test_commit.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. After landing: one safety change lands from a chat with no terminal, and its undo works.
