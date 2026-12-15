---
id: ADR-037
type: decision
status: proposed
created: 2026-12-14T22:20:00-08:00
author: claude-code
source: stated
sources: ["ADR-035", "ADR-023", "ADR-011", "memory/inbox/friction-log.md (2026-12-14 22:10, 22:13)"]
tier: 2
supersedes: null
---

# ADR-037: A proposal opens on a gate, not on his word (amends ADR-035 §2 and ADR-011)

## Context
Michou's two friction entries of 2026-12-14 and his four answers in session that evening: he wants to put a large idea on the board, see results and iterate, with no word of his for each handoff, and he wants to keep the careful process. Measured that day: HANDOFF-0130 took 51 minutes from his go to `main`, and four conductor proposals (0128, 0131, 0133, 0134) sat unopened while builds ran.

## Decision
1. **Any proposal the conductor writes opens by code** once it passes the gate in 2 and fits the cap in 4. His word still opens one at once: ADR-035 §2 stays as the second route.
2. **The gate is one lenient yes or no.** A model that did not write the proposal reads it once and answers yes or no, with no findings and no cycles. It says no only for a crossed boundary, a protected path the Outputs do not name, or an acceptance test nothing can check. Code holds the rest: lint green, the file committed, no builder session.
3. **A no waits for him,** with its one line of reason on his screen. The same text is never asked twice.
4. **The cap is his key in `kgme.toml`:** two levels below a root and five handoffs per root. A root is a handoff opened on his word. A proposal that names no root is its own, and at most three of those are open at once. Past a cap, a proposal waits for his word.
5. **The file stays the handoff and the card dispatches it.** The handoff lives in git and the gate's verdict in the ledger. A board card carries the build and creates the next card.
6. **Unchanged:** ADR-035 §1 and §3. He states objectives and budgets, and a diff that touches a protected path waits for `kgme approve`.

## Alternatives considered
- **Offshoots of his handoffs only.** He chose any conductor proposal. The three-roots cap in 4 is the conductor's addition: strike it to leave rootless proposals uncapped, or set it to 0 to make them wait.
- **A review with findings and cycles.** He chose binary and lenient. The build's own review keeps both.
- **The card as the handoff.** Review, land and close read the file, and the board's database is outside git (ADR-001).

## Consequences
"An agent never adopts its own proposal" (ADR-011, `CLAUDE.md`) narrows to: the session that wrote a proposal never gives its yes. The `CLAUDE.md` lines are his diff. HANDOFF-0135 builds the route; it edits the handoff-open module, so it lands on his approval.

## How to check it
After HANDOFF-0135 lands: `kgme handoff open HANDOFF-NNNN --gate` opens a committed proposal on a yes with no `--word`. On a no, or a sixth under one root, it exits non-zero and the ledger says why.
