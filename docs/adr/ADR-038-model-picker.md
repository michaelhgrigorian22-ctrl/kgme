---
id: ADR-038
type: decision
status: proposed
created: 2026-12-23T01:01:00-08:00
author: claude-code
source: stated
sources: ["01MAH2191F3Z76GA9EYX3APQ4C", "01MAH219PVBJ2YAT7YMX98W0F3", "ADR-007", "ADR-018", "ADR-036", "HANDOFF-0059", "charter v0.3 §3.11"]
tier: 2
supersedes: null
---

# ADR-038: The model picker is a trained classifier, and the top model checks cheap answers before Michou sees them (amends ADR-018)

## Context
Michou's two vault notes of 2026-12-23 (ids in the frontmatter) ask for a logistic classifier trained on his own prompts, with cheap answers checked by the top model and the results used as training data. ADR-018 left the choice to the executive model. On 2026-10-25 he ruled per-prompt routing out for mods inside one session (HANDOFF-0059); this ADR reverses that for the picker only.

## Decision
1. **Data class first.** The picker chooses only among models whose class may see the prompt and its context (charter §7).
2. **One classifier per cheap model.** Each predicts whether that model's answer would pass the check, from the prompt and the conversation before it. The cheapest model above the threshold answers; when none is, the top model does.
3. **Checked before delivery.** While a cheap model is in training, the top model grades each of its answers before Michou sees it. On a fail, the same call writes the replacement, and he gets that.
4. **Every graded answer is a training row,** passes and failures alike. A small random share of prompts bound for the top model also goes to the cheap one, unseen, so the classifier learns what it wrongly holds back.
5. **The check comes off per model** at 95% passing over its last 200 graded answers. After that a random sample is graded after delivery, and a failure there is shown to him. Below 95% on the sample, the check returns.
6. **Text answers only.** A turn that needs tools goes to the top model until a later ADR covers it.
7. **The choice is visible and can be overridden** (charter §3.11).

## Alternatives considered
- **Labels of easy, medium and hard** (his first wording). They describe the prompt, and their meaning moves with every model swap. Strike §2 if you want them anyway.
- **Checking every answer for good.** The grader reads the whole context each time, so on long conversations it costs close to answering.
- **A language model as the picker.** It adds a paid call and a wait to every prompt.

## Consequences
- A local answer to Tier 1 material has no checker, because no cloud model may read it.
- Open-weight models stay out while the context holds vault or ledger text (ADR-036 §3).
- While a model is in training, its answers arrive slower than the top model's own.
- HANDOFF-0142 measures first. No live picker is built before its result.

## How to check it
Once a picker is built: with a stub cheap model that always fails, every answer delivered is the top model's, and each prompt adds one failed row.
