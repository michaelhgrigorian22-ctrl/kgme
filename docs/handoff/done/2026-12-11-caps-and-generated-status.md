---
id: HANDOFF-0121
type: handoff
created: 2026-12-11T11:25:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T02:11:35-08:00
report: docs/audit/2026-12-14-caps-and-status.md
depends_on: []
---

# Proposal 0121: lint holds a size cap on prose, and STATUS is generated (applies ADR-035 §4 and §5)

First of two; 0122 is the second. Built from `main` after the waiting branches have landed, because it edits `kgme/cli.py`, which three of them change.

## Why
- `docs/STATUS.md` is 89,852 characters. The conductor appends to it at every event.
- ADRs average 6,700 characters since ADR-019, against 2,400 before. Open handoffs average 6,800, against 3,400 in September.
- Nothing checks a size. `kgme lint --all` prints 337 advisories, most of them one line repeated on every review audit.

## What
1. **Caps.** `kgme lint` reads an optional `[caps]` table from `kgme.toml`. The defaults live in code: ADR 3,000 characters, handoff 4,000, skill 4,000, reader 6,000. Over the cap is blocking when the file's `created` is later than `[caps] since`, and advisory otherwise. With no `since`, every such finding is advisory.
2. **Skills are measured.** The cap covers each skill file under `skills/`. Not verified: whether lint reads that folder today. Read `kgme/vault.py` first.
3. **`kgme status`.** From the ledger and the handoff folders, in under 60 lines: each open handoff with its last gate, verdict, audit id and branch head; what waits on Michou, one line each with its command; the last five landings. The same input gives the same bytes.
4. **`kgme status --write`** replaces `docs/STATUS.md` with that text under its frontmatter.
5. **`kgme lint --quiet`** prints the blocking lines and the last line only.

## Tests, red first
- An ADR fixture one character over the cap, created after `since`, is blocking. Created before, it is advisory. At the cap there is no finding.
- With no `[caps]` table the defaults apply and nothing is blocking.
- Every test reads the cap it checks, so it holds for any value Michou sets.
- `kgme status` on a fixture ledger with one PASS and one halt prints both, twice with the same bytes.
- The text `--write` produces passes lint and is under the reader cap.

## Outputs
- `kgme/lint.py`, `kgme/vault.py`, `kgme/cli.py`, `kgme/cli_parser.py`
- `kgme/status.py`, `tests/test_caps.py`, `tests/test_status.py`
- one report under `docs/audit/`

## Michou's part
`kgme.toml`: a `[caps]` table with `since` set to the day he wants the caps to block.

## Acceptance test
1. `make check` passes.
2. `kgme status` shows HANDOFF-0107 with the verdict and audit id the ledger holds for it.
3. After `kgme status --write`, `docs/STATUS.md` is under 6,000 characters.

## Reversibility
Revert the commit. The old STATUS text is in git once the current file has been committed.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The first `--write` drops STATUS's history from the file | 3 | 0.4 | 1.2 | no; listed |
| Older files over a cap are advisory and are not rewritten here | 3 | 0.3 | 0.9 | no; listed |
| Caps are defaults in code that his keys override | 2 | 0.3 | 0.6 | no; listed |
