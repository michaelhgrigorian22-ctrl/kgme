---
id: ADR-040
type: decision
status: proposed
created: 2026-12-23T01:48:00-08:00
author: claude-code
source: stated
sources: ["01MAH4NZ7W1YN2QCRRH6N13SRH", "01MAH4ACJXPD38WCXFKN40GWFP", "charter v0.3 §6", "charter v0.3 §8", "ADR-030", "ADR-035", "ADR-037"]
tier: 2
supersedes: null
---

# ADR-040: The repository runs without Michou's hand (amends charter §6 and §8, ADR-030, ADR-035 §1 and §3)

## Context
Michou's demand and his answers of 2026-12-23 (vault notes in the frontmatter): nothing in the repository waits for him, safety code included. On the day, 20 of the board's 50 cards were acts only he could do, most of them a pasted line.

## Decision
1. **Green work lands itself, whatever it touches.** Ordinary code needs a green gate and one PASS from a model that is not the builder.
2. **Safety code needs two.** The guard, the fences, `control/`, the landing code, `kgme.toml`, `CLAUDE.md` and the charter need two PASSes on the same diff from two models, neither the builder, at least one as capable as it. The rules that judge a diff are the ones on `main`, never the diff's own.
3. **He gets a diff sheet** for each safety landing: what changed, which limit moved, who reviewed it, and how to undo it.
4. **Every landing can be undone** by one command on his word in chat. Safety landings are undone newest first.
5. **An ADR is a record and stops nothing.** Code accepts it with the work that applies it, or on his word.
6. **His word in chat is enough** wherever a yes is still needed. Code checks the quoted words against the message Hermes stored from him. No terminal line is asked of him for work in the repository.
7. **What always waits for that yes:** sending, buying, deleting his files, logins, Tier 1 and Tier 0, a new provider or a wider data class, and a higher budget. The monthly budget beyond his plans is 50 dollars, and plans come first.

## Alternatives considered
- **Safety code waits for his yes** (the conductor's recommendation). He chose two reviews and a sheet.
- **The provider, tier and budget keys land like the rest.** That is the literal reach of his answer. §7 holds them because they carry the limits he named in the same answer. Strike them there if you want it anyway.

## Consequences
Charter §6 loses three lines: landing on `main` without his approval, and changing the charter, an ADR or `CLAUDE.md`. Two reviewers can share a blind spot, and today both come from one lab, so the undo is the real safeguard until a second lab reviews. HANDOFF-0144 builds this and is the last landing that needs his terminal.

## How to check it
After HANDOFF-0144 lands: a fixture diff to the guard with one PASS is refused, with two it lands and writes a sheet, and the undo brings `main` back to the tree it had.
