---
id: ADR-031
type: decision
status: accepted
created: 2026-12-01T20:55:00-08:00
author: claude-code
source: stated
sources: ["charter v0.3 §3.11", "charter v0.3 §7", "ADR-002", "ADR-026", "HANDOFF-0077", "https://portal.nousresearch.com/privacy", "https://hermes-agent.nousresearch.com/docs/integrations/nous-portal"]
tier: 2
supersedes: null
---

# ADR-031: Nous may see Tier 2, model by model, once Privacy Mode is on (amends charter §7)

*Drafted by the conductor from Michou's answers of 2026-12-01. It changes one line of charter §7, so it needs his acceptance and his commit (charter §8).*

## Context
**Three rulings, and the files disagree.**
- 2026-11-18: Nous is out. `kgme.toml` still says `nous = "none"`, and `docs/STATUS.md` still says "Nous is out".
- 2026-11-24: Nous gets a `diff` class, the diff under review and its one handoff (charter v0.3 §7, ADR-026). Proposal 0077 records the reason: Nous's privacy policy allows prompts to be retained and disclosed to providers, including for training. 0077 was never adopted, so the class exists in the charter and not in code.
- 2026-12-01, Michou: "Nous should not stay out. At the end of the day, I'm using Hermes as my harness, right? Why would I completely destroy my ability to use it properly?" Asked which class: "tier 2". And in the same session: "I also don't want, for example, DeepSeek to have access to some sensitive things."

**What changed since 2026-11-24.** His ChatGPT subscription is gone. The OpenAI API key works and is "to be used very, very sparsely". He wants reviewers and workers picked per task from the whole catalog: "Just defaulting to one is not a good idea, especially an expensive one like Astra."

**What the terms say** (privacy policy, last updated 2026-11-10, read by the conductor on 2026-12-01):
- **By default,** prompts, inputs and outputs may be disclosed to model providers and other third parties, including to train and fine-tune.
- **With Privacy Mode on,** Nous does not store inference payloads and does not use them for training, product improvement or support. The exceptions are security, operation, legal compliance and fraud. Operational metadata is still kept.
- **Privacy Mode covers Nous only.** A third-party provider processes what it receives under its own terms.
- **It may apply only from the day it is turned on.**

**How routing works** (Hermes documentation; issue 65995 on `NousResearch/hermes-agent`):
- The Portal picks one backend for each model, and that choice can change over time.
- A caller's provider preferences are not honoured.
- In that issue's tests an OpenAI model was served by OpenAI, and an open-weight model by third-party hosts (Together, Morph).

So KGME controls which model id receives what. It does not control which host serves that model.

## Decision
1. **The class is set per Nous model, not for Nous as a whole.** `kgme.toml` names the Nous model ids that may see Tier 2. Every other Nous model keeps the `diff` class of charter §7.
2. **A model enters the Tier 2 list only when its own lab serves it.** The evidence is the `provider` field of a live response, recorded in the model's row in `docs/toolbox.md` with the date. Open-weight models served by third-party hosts (DeepSeek, Kimi, GLM and the like) stay `diff`.
3. **Privacy Mode comes first.** Nothing above `diff` goes through Nous until Michou has turned Privacy Mode on in his Nous account and the date is in `docs/STATUS.md`. Turning it on is his act: it needs his login.
4. **Tier 1 and Tier 0 do not move.** Tier 1 is for local models only. Tier 0 never enters the system.
5. **The OpenAI API key keeps `tier2`,** for critical reviews, sparingly.
6. **Code holds the rule.** The launcher refuses to hand a model anything above its class, and a probe test proves it. Until that lands, `nous = "none"` stays in `kgme.toml` and Nous sees no KGME content.
7. **The terms are re-read when they change.** The policy's "Last Updated" date is recorded in the toolbox row. A different date sends the route back to `diff` until the conductor has read the new text.

This ADR says what Nous may see. Which model is picked for a task is a separate handoff (the successor to 0077).

## Alternatives considered
- **All of Nous at `tier2`.** This is Michou's literal answer of 2026-12-01, given to a question the conductor framed wrongly: it said a per-model class could not be enforced. It can, on KGME's side, by model id. Under this option the vault and the ledger could reach whichever host Nous picks for an open-weight model, which is what he said he does not want. If he wants it anyway, strike §2.
- **Keep `diff`** (the ruling of 2026-11-24). Nous's models could then review a diff and nothing else: no research worker, no review that needs a second document.
- **OpenRouter directly, with zero data retention.** The one route where a host can be pinned. It is another account, paid per request, outside both of his plans.

## Consequences
- **Charter §7** changes from "`diff`: Nous, which sees only the diff under review and its handoff" to name both classes. Michou applies and commits that diff.
- **Proposal 0077 is superseded** by a new handoff carrying the per-model list, the `diff` class and the reviewer routing.
- **These lines go stale on acceptance:** "Nous is out" in `docs/STATUS.md`, the comment above `nous = "none"` in `kgme.toml`, and the same rule in the conductor's Hermes profile.
- **What remains exposed.** Every payload on the route passes through Nous, under Privacy Mode's exceptions. The lab that serves a model applies its own terms. The Tier 2 list is only as current as its last check.

## How to check it
Until the handoff lands: `grep -n 'nous' kgme.toml` prints `nous = "none"`. After it: the probe test that hands a `diff` model a vault path and expects a refusal.
