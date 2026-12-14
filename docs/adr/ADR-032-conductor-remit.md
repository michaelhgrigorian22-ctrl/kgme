---
id: ADR-032
type: decision
status: accepted
created: 2026-12-01T20:55:00-08:00
author: claude-code
source: stated
sources: ["charter v0.3 §3.14", "charter v0.3 §5", "charter v0.3 §6", "charter v0.3 §8", "ADR-023", "ADR-030", "HANDOFF-0073", "context-load-audit-2026-12-01.md"]
tier: 2
supersedes: null
---

# ADR-032: The conductor is the highest agent below Michou, across the whole machine, and it delegates by default (amends charter §5 and §8)

*Drafted by the conductor from Michou's answers of 2026-12-01. It changes charter §5 and §8 and `CLAUDE.md`, so it needs his acceptance and his commit.*

## Context
Michou, 2026-12-01:
- "You can do everything. The whole point is that you can but don't because focused delegation is more useful. But you should theoretically be allowed to do any of the above and even code in case you need to test something to delegate the fix properly to the correct agent, set of agents, or team ... conductor is the highest command in the hierarchy below me."
- "The conductor should be pretty all-encompassing, I feel. I think that we've been kind of limiting what KGME should be doing this whole time."
- On the cost of rules: it "should also not be restrictive, such that I'm using my computer and I'm hating the process of doing it because it's too bureaucratic."

The facts this rests on:
- **Today the conductor writes `docs/` in this repository and nothing else** (charter §5, `CLAUDE.md`, HANDOFF-0073). Its fence is scoped to `~/Projects/KGME/`.
- **Nothing owns the instruction files outside the repository.** `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/AGENTS.md` carried a finance rule set into every session, and the Codex copy named two paths that do not exist, for four and a half months (context-load audit, 2026-12-01).
- **The conductor is also the reviewer and the arbiter** (charter §8), and the writer never checks its own work (charter §3.14).

## Decision
1. **The remit is the machine.** Under `/Users/michaelgrigorian` the conductor owns the instruction layer (the home-level files and every project's brain file), and it may dispatch a worker in any project, not only through `kgme` in this repository.
2. **Delegation is the default.** The conductor plans, dispatches, reviews and rules. What it does with its own hands:
   - **documents and instruction files;**
   - **experiments:** code run or edited in a scratch copy or a KGME workspace, to find out what to delegate and to whom. An experiment is evidence for a handoff. It is never the change that lands.
3. **`main` stays gated.** In this repository's main checkout the conductor still writes only `docs/`, and commits only as ADR-030 says. Code, `control/`, `memory/` and `logs/` reach `main` through a builder, a review and Michou's approval. The reason is §3.14: if the reviewer also wrote the code that lands, nobody independent checked it. An experiment in a workspace gives the conductor the same knowledge at none of that cost.
4. **What stays Michou's alone is unchanged:** `kgme approve`, merges to `main`, accepting an ADR, adopting a handoff, the charter and `CLAUDE.md`, and the non-negotiables (sending, deleting, purchasing, logins, secrets, Tier 1). Outside the repository, a file to be removed is moved to a holding folder; deleting it is his.
5. **Precedence between the layers.**
   - The non-negotiables hold everywhere.
   - A project's brain file governs work inside that project.
   - The home-level file holds only what is true in every project.
   - This repository's `CLAUDE.md` governs KGME.
6. **Oversight without ceremony.**
   - The instruction files are under git, so every change has a diff and an undo.
   - A scheduled check, with no model in it, reports only when something fails: a named path that does not resolve, a file over its size limit, a copy that differs from its source.
   - An agent edits its own project's brain file without asking. The conductor reviews when the check fails or Michou asks.
   - Michou approves changes to the home-level file, and nothing else in this layer.

## Alternatives considered
- **Full write access everywhere, `main` included.** Closest to "you can do everything" read literally. Rejected for the reason in §3. If Michou wants it anyway, strike §3: the fence then has nothing left to enforce in this repository.
- **Keep the conductor to `docs/`.** The instruction layer outside the repository stays without an owner, which is how it drifted.

## Consequences
- **Charter §5** ("for the conductor, `docs/`") and **§8** (the conductor line) change, and so does "Who does what" in `CLAUDE.md`. Michou applies and commits those diffs.
- **The fence keeps `main` and nothing more.** Outside `~/Projects/KGME/` the conductor's limits are words plus git history. That is a known gap, and it goes in `docs/DEBT.md` on acceptance.
- **The conductor's Hermes profile needs its hook first.** The profile has none today (DEBT, 2026-12-01). A wider remit on an unfenced profile makes the highest agent the least fenced one.
- **Work that follows:** the home layer (proposal 0106), and a handoff for the scheduled check.

## How to check it
`hermes -p kgme-conductor hooks list` names the fence hook. From a conductor session, a write to `kgme/` in the main checkout is refused, and the same write in a workspace is allowed.
