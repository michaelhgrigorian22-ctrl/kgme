---
id: ADR-041
type: decision
status: accepted
created: 2026-12-23T02:27:00-08:00
author: claude-code
source: stated
sources: ["01MAH7G30AN0B3GW1DCBQ4WW25", "ADR-023", "ADR-035 §7", "ADR-040", "AUDIT-0359", "AUDIT-0402", "charter v0.3 §3.12"]
tier: 2
supersedes: null
---

# ADR-041: Code checks first, a model only for what code cannot decide (amends ADR-040 §1)

## Context
Michou, 2026-12-23 (vault note in the frontmatter): checks should be as deterministic as they can be, agents check their own work with code, and reviewers come after that, only when needed. The same night 158 past blocking findings were sorted, a sample of 41 percent. Of the 154 valid ones an ordinary check could have caught 14 percent, a missing test 44, and 42 needed judgement. In three of them a test asserted the defect.

## Decision
1. **Order.** Code decides whatever it can decide. A trained classifier comes next, where the input is language and a score is enough. A model comes last, for judgement.
2. **An agent proves its work by commands,** with their output on record. Its own statement counts for nothing.
3. **Every handoff names its checks.** Each acceptance line is a command with an expected result, or is marked as judgement with who judges it.
4. **No model sees a diff before every code check is green.** The review then looks only for what code cannot see.
5. **A kind of change stops being reviewed when it has earned it:** its last 20 reviews found nothing blocking that the checks had missed. Code keeps the count. One in five of the diffs that skip is still reviewed, and one real defect brings the review back for that kind.
6. **Never exempt:** safety code, landing and commit code, anything that deletes or writes his text, plans, and a diff that changes an existing assertion, a skip or a threshold.
7. **A finding becomes a check.** When a reviewer blocks for a reason code could test, the check is written with the fix.

## Alternatives considered
- **Skip the review now for any diff with green checks and no trigger.** This is closest to his words, and it was the first draft. On the sample it would have let up to 36 of the 65 judgement findings through. Strike §5's count of 20 if you want it anyway.
- **Review everything for good.** It is the cost he ruled against.

## Consequences
At first the saving is in cycles, not in reviews: fewer blocks for reasons a check could give. Reviews fall as kinds of change earn their exemption. HANDOFF-0147 builds the checks and the count.

## How to check it
Once built: a diff with one failing check starts no model. A kind with 20 clean reviews lands without one, and a planted defect found in the sample ends its exemption.
