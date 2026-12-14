---
id: ADR-035
type: decision
status: accepted
created: 2026-12-11T11:20:00-08:00
author: claude-code
source: stated
sources: ["charter v0.3 §3.10", "charter v0.3 §6", "ADR-023", "ADR-011", "memory/inbox/friction-log.md (2026-12-11 11:09)"]
tier: 2
supersedes: null
---

# ADR-035: Michou sets objectives, code does the clerking, prose is capped (amends charter §6 and ADR-023 §5)

## Context
Michou's two friction entries of 2026-12-11: moving handoffs and filing documents needs his hand and he has no time for it, and the documents are too long to read. Measured that day: five reviewed branches had waited seven days for him, `docs/STATUS.md` was 89,852 characters, and ADRs averaged 2,400 characters up to ADR-018 and 6,700 after.

## Decision
1. **His hand.** Michou states objectives and budgets, and approves any change to the guard, the fences, `control/`, `kgme.toml`, `CLAUDE.md`, the charter or an ADR. The rest of charter §6 stands.
2. **A handoff opens on his word.** When he says go in a session, code moves the conductor's handoff into the queue and commits it, with his words in the ledger.
3. **Green work lands itself.** A diff that touches none of the paths in 1, with a green gate and a PASS from a model that is not the builder, is merged, pushed, filed and closed by code. A diff that touches one waits for `kgme approve`.
4. **State is generated.** `docs/STATUS.md` is written by code from the ledger and the handoff folders. No one appends to it.
5. **Prose is capped, and lint holds the cap:** an ADR 3,000 characters, a handoff 4,000, a skill 4,000, a reader 6,000. Over the cap is blocking for a file created after acceptance and advisory for an older one.
6. **An ADR is the rule, one sentence of why, and how to check it.** His words stay in the ledger or the friction log and are cited, never pasted. History and build steps belong to the handoff and the commit.
7. **A lesson that recurs becomes a check.** The second time it is needed, it is built as a test, a guard rule or a script, and its paragraph is deleted.

## Alternatives considered
- **Three file layouts tried side by side first** (his proposal of the same day). Decisions 2 to 5 are the cheapest of the three. The trial follows only if their numbers disappoint.
- **Everything lands itself.** The paths in 1 are where one bad diff removes the checks on every later one. Strike the path list in 1 if you want it anyway.

## Consequences
Charter §6, "Land code on `main` without Michou's approval", is narrowed to the paths in 1: the dial of §3.10 turned for one class. ADR-023 §5 loses "merge to `main`" for every other path. `CLAUDE.md` changes where it describes handoffs and proposals. All three are his diffs.

## How to check it
After the handoffs land: `kgme lint` on a new ADR one character over the cap exits non-zero.
