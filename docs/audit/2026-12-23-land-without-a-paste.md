---
id: AUDIT-0404
type: report
status: final
handoff: HANDOFF-0144
author: claude-code
source: inferred
sources: ["HANDOFF-0144", "ADR-040", "ADR-030", "ADR-034", "ADR-015", "ADR-016", "kgme/land.py", "kgme/land_io.py", "kgme/land_undo.py", "kgme/yes.py", "kgme/yes_io.py", "kgme/commit.py", "kgme/commit_io.py", "kgme/review.py", "kgme/review_run.py"]
tier: 2
created: 2026-12-23T02:52:00-08:00
period: 2026-12-23
---

# HANDOFF-0144: landing, undo and his yes, with no terminal

Built on `crew/HANDOFF-0144/build`, cut from `main` at `cf38bf9`. ADR-040 is still `proposed`: Michou accepts it with this landing.

## What works now
1. **Safety code lands on two PASSes.** `kgme land` asks that two models, different from each other and from the builder, each cover the whole diff. With one it exits 3 and names who passed and what is missing. ADRs left the protected list; the undo module, the yes modules and `kgme/review.py`, which holds the test that two models differ, joined it.
2. **`kgme review --second --reviewer <model>`** is its own cycle on a diff that has a PASS. It refuses, before the gate runs, a diff with no PASS, a model that already passed it, and a diff whose last cycle still blocks, so nobody shops for a kinder reviewer. The same model reviewing the same diff twice still halts.
3. **Held keys.** A diff that changes `[providers]`, or any `kgme.toml` key with `tier1` or `budget` in its name, also needs `kgme yes land <id>` on record, said after its last PASS. A `kgme.toml` that cannot be parsed counts as held.
4. **`kgme yes <act> <id> --words "<quote>"`** reads the Hermes databases read-only and records the act, the message id and the quote, one ledger line per act. A builder session is refused. For `undo`, his message must be newer than the last landing or undo of that handoff, and for `land`, newer than its last PASS or undo. So an old message is never replayed, and a yes to land covers the diff that had passed when he said it, not a later one. Every refusal is on the ledger without the quote.
5. **`kgme land undo <id>`** reverts the merge, runs `make check`, commits and pushes. A conflict, a red check or an interruption puts the tree back. One yes undoes one landing. Safety landings come off newest first.
6. **The diff sheet** is `logs/scratch/land/<handoff>-<sha>.md`, named by a ledger note `sheet=<sha> <path>`. Limits are the changed values of TOML and JSON files and the upper-case constants of Python files.
7. **`kgme commit`** takes an ADR from `proposed` to `accepted` on a yes, or when a landed, not undone handoff in `done/` has `(applies ADR-NNN)` in its title. The ADR must already be committed as proposed, and only its status line may change. An accepted ADR stays closed to edits.

`kgme land` and `kgme land undo` refuse to run from any copy of the code but the main checkout's, so a branch never judges itself.

## Choices to know about
- **A yes is only recorded, except where code reads it.** `land`, `undo` and `accept` are read. `open`, `override` and `remove` leave a line that no command checks yet; `kgme handoff open --word` is as it was.
- **The quote must stand as whole words.** "ok" does not match "look". Code cannot tell that a quote was cut out of "don't land it"; the message id is on record for that.
- **Any other bracketed opening is refused,** for example a reply that quotes the assistant. So is a message with a `display_kind` or a compressed summary.
- **After an interrupted-response block, only the last line of the message counts,** and only when the block has a line of its own. How Hermes joins the two is unknown here, and the last line is his whether a line break, a blank line or a bracketed line parts them. A longer message of his loses its first lines.
- **Undo keeps what the landing added under `docs/audit/`,** and the handoff stays in `done/`. Lint refuses a done handoff whose report is gone, so removing it would block every undo.
- **`slice_budget` is held too,** since its name says budget.
- **`approve_line` in `kgme/land.py` keeps its old name** while it now prints the second-review command: `tests/test_land_after.py`, outside the Outputs, reads it.

## Not verified
- **The real Hermes databases.** The sandbox refused them and the Hermes source, so every test uses fixtures built from the conductor's facts. Assumed: the closing marker reads `[/OUT-OF-BAND USER MESSAGE]` or `[END ...]`, and his own messages have an empty `display_kind`. If either is wrong, a real yes is refused, not invented.
- **The interrupted-response wrapper is assumed to end with his words on a line of their own.** If Hermes ever stored one with no words of his, the assistant's last line would count. Look at one real message of this kind before relying on a yes from one.
- **Acceptance step 2 is pending.** It needs the landing: one safety change landed from a chat with no terminal, then undone.

## Gaps
- **ADR-040 §2 asks that one reviewer be as capable as the builder.** The handoff does not, and nothing in the repository ranks models. The sheet names the builder and both reviewers.
- **Code landed by `kgme approve` or by hand has no landing note,** so `kgme land undo` refuses it. That includes this handoff.
- **An undone branch cannot land again as it is.** Its commits stay in `main`'s history, so git would leave them out. `kgme land` refuses the undone head and says the route: a fresh branch from `main` that reverts the undo commit. New commits on top of an undone branch are not caught, and would land without the old ones.
- **`docs/readers/commit.md`** still says an ADR's acceptance is only Michou's commit. It is outside the Outputs.
- **`kgme/land.py` and `kgme/land_io.py` are over ADR-015's 300 lines.** The Outputs name no new file to split them into.

## How to check it
`uv run pytest -q tests/test_yes.py tests/test_land_two.py tests/test_land_undo.py tests/test_land.py tests/test_commit.py`
