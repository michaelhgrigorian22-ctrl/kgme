---
id: HANDOFF-0135
type: handoff
created: 2026-12-14T22:25:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: [HANDOFF-0122, HANDOFF-0123]
---

# Proposal 0135: a proposal opens on a gate (ADR-037)

Drafted by the conductor on Michou's four answers of 2026-12-14 (friction log, 22:10 and 22:13). It edits the handoff-open module, so it lands on his approval. ADR-037 is accepted first. Build it after 0123, which splits the CLI module, and before 0131, which moves this module's effects.

## Why
- Every handoff waits for his word (ADR-035 §2). On 12-14 four conductor proposals sat unopened while builds ran.
- He ruled: any conductor proposal opens by code after one lenient yes or no from a model that did not write it, under a cap he sets.

## What
1. **`kgme handoff open HANDOFF-NNNN --gate`,** a second route beside `--word`; exactly one is given. Every refusal of today's route stands.
2. **The gate run.** One fresh read-only `-p` run reads the proposal and ADR-037 and prints `YES` or `NO: <one line>`. No findings, no second cycle. Its prompt is a constant in the gate module. It says no only for a crossed boundary, a protected path the Outputs do not name, or an acceptance test nothing can check.
3. **The gate model** is `[models] gate`, defaulting in code to `[models] reviewer`. Code refuses when it equals the model the ledger records for the proposal's author.
4. **The cap** defaults in code, and keys under `[handoff]` in `kgme.toml` override it: `depth = 2`, `per_root = 5`, `unrooted = 3`. A proposal's `root:` names a handoff the ledger shows opened with `--word`, and `parent:` the handoff it came from. With no `root:` it is its own root, counted against `unrooted` while open. Past a cap the route refuses and names the key.
5. **The ledger says which route.** The outcome reads `opened HANDOFF-NNNN on the gate: YES by <model>`. A no is a refused outcome with the gate's line, and `kgme status` lists it under "Waits on Michou".
6. **The same text is never asked twice:** a proposal whose content hash already has a no is refused without a run.

## Tests, red first
- A yes opens with no `--word`; the move, the commit and the outcome match the word route's.
- A no, a gate model equal to the author's, a sixth under one root, a third level, a fourth rootless: each refused, nothing moved, the reason in the ledger.
- Both flags or neither: a usage error. A builder marker set: refused as today.
- The gate run is a stub in tests; every test builds its own repository, ledger and settings.

## Outputs
- `kgme/handoff_open.py`, `kgme/handoff_gate.py`, `kgme/cli.py`, `kgme/cli_parser.py`, `kgme/status.py`
- `tests/test_handoff_open.py`, `tests/test_handoff_gate.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.
3. Live, after the landing: the conductor gate-opens one real proposal with no word of his, and the ledger shows the yes, the open and the commit.

## Not in this handoff
- The `CLAUDE.md` lines on proposals: his diff, drafted in the report.
- The conductor skill line by which a card run gate-opens its offshoot and creates the build card.
- Not verified: whether a proposal's commit event records its author's model, and whether lint accepts `root:` and `parent:`.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Any proposal, a lenient yes or no, the file in git, cap 2 and 5 | 5 | 0.5 | 2.5 | yes: two recommendations taken, two changed |
| `unrooted = 3` | 3 | 0.4 | 1.2 | no, listed |
| The gate model defaults to the reviewer | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
Accept ADR-037, then a go on this proposal. Set `unrooted` to 0 to make a rootless proposal wait for his word.
