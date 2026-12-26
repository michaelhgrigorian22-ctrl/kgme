---
id: ADR-044
type: decision
status: accepted
created: 2026-12-25T17:02:00-08:00
author: claude-code
source: stated
sources: ["01MAQXT9ES80TR7FH7R8KQQF7P", "ADR-043", "HANDOFF-0153"]
tier: 2
supersedes: null
---

# ADR-044: Alerts have no daily limit (amends ADR-043 §3)

## Context
ADR-043 §3 set at most three alerts a day and one per problem. The first real alert reached Michou on 2026-12-25, and minutes later he said: "don't worry about the 3 times a day limit do it as many times as necessary lol" (vault note in the frontmatter).

## Decision
1. **No daily limit.** KGME alerts him as many times as there are problems only he can solve.
2. **One delivered alert per problem stays.** He lifted the count, not the repeat rule, and it is what stops a loop from texting him the same thing.
3. **The rest of ADR-043 stands:** one recipient, only when an agent is stuck on an act that is his, no private content, and no reply counts as his yes.

## Alternatives considered
- **A higher limit, such as twenty.** He asked for none, and a hidden one would drop an alert he expects.

## Consequences
An agent that invents a new name for the same problem can text him twice, and no count stops it. The ledger holds every alert, so it can be seen and fixed at the source. HANDOFF-0156 builds this. Until it lands, the fourth alert of a day is refused.

## How to check it
Once built, the tests of HANDOFF-0156 send more than three alerts in one day, and a repeated problem is still refused.
