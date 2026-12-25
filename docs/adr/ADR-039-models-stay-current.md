---
id: ADR-039
type: decision
status: accepted
created: 2026-12-23T01:37:00-08:00
author: claude-code
source: stated
sources: ["01MAH3ZECBK1VT56K60KV0GY2J", "01MAH3VHBW077E47NKWMPKY7MQ", "ADR-007", "ADR-035", "ADR-036", "ADR-038", "HANDOFF-0108"]
tier: 2
supersedes: null
---

# ADR-039: Rules name roles, and code keeps the models current (amends ADR-007 and ADR-035 §1)

## Context
Michou's two vault notes of 2026-12-23 (ids in the frontmatter): model choice must follow new models and new access by itself. Measured that night: `kgme.toml` pinned the builder one release behind, HANDOFF-0108 named superseded ids, and Claude Code's own `opus` alias still answered with the older model, while the provider list Hermes had fetched an hour earlier held the new one.

## Decision
1. **Rules name roles, never models.** An ADR, handoff, reader or role file says what a job needs. A model id appears there only as a dated record.
2. **Code keeps one registry,** rebuilt daily and before a crew from the providers' live lists. A new id enters as a candidate, and a vanished one leaves.
3. **A candidate earns each role on recorded work.** A reviewer is replayed on past diffs whose findings are known, and an answering model by the picker (ADR-038). A builder's successor in the same family, at no higher price, takes over at once and is watched for three builds.
4. **Each call takes the cheapest qualified model** whose data class admits the work. A reviewer is never the builder's own model.
5. **Only a model at least as capable as the builder gives a PASS.** A less capable one may raise findings before that. Capability comes from the trials, and a number Michou sets wins.
6. **A switch is recorded, shown and reversible.** Worse results than the predecessor's bring the predecessor back.
7. **Michou keeps the boundary:** providers, data classes, budgets, and a pin that overrides any choice. A new provider or a wider class waits for him.

## Alternatives considered
- **Vendor aliases.** They lag, as measured above, and hide the switch.
- **Always the newest model.** A release can be worse at one role. Strike the trials in §3 if you want it anyway.
- **He approves each switch.** That is the hand edit this replaces.
- **No review at all from a less capable model** (his answer of 2026-12-03, HANDOFF-0108). §5 narrows it to the PASS. Strike its second sentence to keep the old rule.

## Consequences
Model ids leave `[models]` and `[crew]` in `kgme.toml` except as pins: his diff. HANDOFF-0108 keeps its path tiers, fallback and Nous transport. HANDOFF-0143 replaces its fixed lists, hand-set ranks and model page.

## How to check it
Once HANDOFF-0143 lands: add an unknown id to a fixture provider list and run the refresh. It appears as a candidate, no role uses it before its trial, and the ledger holds one line for it.
