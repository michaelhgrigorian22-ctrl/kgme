---
id: ADR-041
type: decision
status: proposed
created: 2026-12-23T02:27:00-08:00
author: claude-code
source: stated
sources: ["01MAH7G30AN0B3GW1DCBQ4WW25", "ADR-023", "ADR-035 §7", "ADR-040", "AUDIT-0402", "charter v0.3 §3.12"]
tier: 2
supersedes: null
---

# ADR-041: Code checks first, a model only for what code cannot decide (amends ADR-040 §1)

## Context
Michou, 2026-12-23 (vault note in the frontmatter): checks should be as deterministic as they can be, agents should check their own work with code, and reviewers come after that and only when needed. That night a review blocked HANDOFF-0142 on two points code could have settled: a request for docstrings that ADR-034 bans, and whether a model id exists. The ledger holds 150 BLOCK verdicts, and nobody has yet sorted which of them a check could have caught.

## Decision
1. **Order.** Code decides whatever it can decide. A trained classifier comes next, where the input is language and a score is enough. A model comes last, for judgement.
2. **An agent proves its work by commands,** with their output on record. Its own statement that something works counts for nothing.
3. **Every handoff names its checks.** Each acceptance line is a command with an expected result. A line no command can test is marked as judgement, and says who judges it.
4. **A model reviews a diff only when one of these holds:** it touches safety code; it changes a test, a check or a threshold; it adds behaviour that no test written before the code covers; an acceptance line is marked as judgement; or it is drawn in the sample of 5. Any other diff lands on green checks alone.
5. **One in five of the diffs that land without a review is reviewed afterwards.** A real defect found there reopens the question for that kind of diff.
6. **A finding becomes a check.** When a reviewer blocks for a reason code could test, the check is written with the fix, so no model is asked for it twice.

## Alternatives considered
- **No model review at all.** Code finds only what someone thought to test, and a builder can write a weak test for its own work. That is why §4 keeps the review whenever a test or a check changes.
- **Review everything, as today.** It is the cost he ruled against.

## Consequences
The count of model reviews falls and the count of checks grows. The sample in §5 is the measure of whether that is safe: one in five is the conductor's number, and it moves on evidence. The path rule of HANDOFF-0108 becomes the code that applies §4.

## How to check it
Once built: a fixture diff with green checks and no trigger lands with no model call in the ledger. The same diff with one changed assertion asks for a review.
