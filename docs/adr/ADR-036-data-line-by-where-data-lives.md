---
id: ADR-036
type: decision
status: accepted
created: 2026-12-11T16:30:00-08:00
author: claude-code
source: stated
sources: ["ADR-002", "ADR-031", "charter v0.3 §7", "memory/notes/but-in-a-way-i-dont-want-you.md", "HANDOFF-0107", "AUDIT-0304"]
tier: 2
supersedes: null
---

# ADR-036: The data line follows where data lives, not who hosts the model (supersedes ADR-031 §2)

## Context
Michou ruled on 2026-12-11 at 10:45, in session; his words are the vault note 01M9KSX6Y6GCBVEQFT86PDVQM2, captured at 16:19. What is sensitive already lives outside this repository and no model should see it, the conductor included. Research and code are not sensitive. Open-weight models that cost less than Opus or Fable should do the grunt work under them. ADR-031 §2 keeps every open-weight model at `diff` (a patch and its handoff, no tree), so none can build. The per-model class code of HANDOFF-0107 passed review (AUDIT-0304) and is not on `main`.

## Decision
1. **The line is the repository's edge.** Tier 1 and Tier 0 stay outside it and outside every model's reach (ADR-002). Inside it, no class depends on which host serves a model.
2. **An open-weight model may take the `code` class and build:** `kgme/`, `jobs/`, `tests/`, `control/`, `docs/` and an atlas slice. It is no longer held to `diff`.
3. **`memory/` and `logs/` stay closed to those models by default.** Michou opens them job by job.
4. **Rank orders review.** These models sit at `standard`. A lower rank never reviews a higher one, so Opus or Fable reviews what they build.
5. **Tools are the second fence.** Such a worker holds its role's tools and nothing more, and its work passes the review gate before it lands.
6. **Unchanged:** ADR-031 §3 (Privacy Mode first), §4, §6 (code holds the rule) and §7. Until the worker lane is built and probed, `nous = "none"` stands and KGME content runs on Anthropic only.

## Alternatives considered
- **Everything in the repository, the vault and the ledger included.** That is the literal reach of his words. Decision 3 holds them back for two reasons: correspondence in the vault carries other people's words, and nobody has checked those two folders against his own standard for what is sensitive. Strike §3 if you want it anyway.
- **Keep ADR-031 §2.** Open-weight models could then review a patch and never build, which is the cost he ruled against.

## Consequences
Charter §7's class list gains the open-weight `code` class: his diff. ADR-031 §2 and the "Nous is out" lines in `docs/STATUS.md` and in the conductor's profile go stale on acceptance. Material under his employer's terms is not his to class and stays out of KGME. One proposal follows, a `standard` worker lane, after HANDOFF-0107 and HANDOFF-0108 are on `main`.

## How to check it
After the lane lands: its probe test hands an open-weight model a path under `memory/` and expects a refusal, then a path under `kgme/` and expects the read.
