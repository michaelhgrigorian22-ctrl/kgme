---
id: HANDOFF-0143
type: handoff
created: 2026-12-23T01:37:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: [HANDOFF-0142]
---

# Proposal 0143: a model registry that updates itself (applies ADR-039)

Built after 0142 and before 0108. It replaces items 2, 3, 5 and 7 of HANDOFF-0108 (route lists, ranks, model page, replay eval). Items 1, 4, 6 and 9 stay there and call this one.

## Why
- **Ids are pinned by hand and go stale.** On 2026-12-23 the builder was a release behind, and so were the reviewers 0108 names and the Haiku that 0142 defaults to.
- **The live list is already on disk.** Hermes writes each provider's models, with the fetch time, to `provider_models_cache.json` in the profile's folder. Read that night, it held the new Opus.
- **Labelled reviews exist.** `write_evidence` in `kgme/review_run.py` keeps each patch, and `write_findings` its findings. 56 review units have a folder; how many hold a usable pair is not verified.

## What
1. **`kgme models refresh`** reads that list for every provider whose class is not `none`, and writes the registry to the scratch folder: id, provider, family, class, first seen, trial results. It starts no model. A list older than two days is reported as stale and changes nothing.
2. **`kgme models trial <id> --role reviewer`** replays recorded patches through a read-only call and scores blocking findings caught and false blocks raised. At most 30 calls. With fewer than 15 usable patches it says so and qualifies nothing. The recorded findings came from earlier reviewers, so the report says the score measures agreement with them.
3. **`pick(role, data_class, builder, registry, settings)`,** pure: a pin wins, then the cheapest qualified model, else the last one that worked. Price comes from a dated table Michou can edit; an unpriced model is never called cheapest.
4. **The builder's successor:** same family, higher version, no higher price. It is probed once, and the usage record must name the id asked for. Red gates and review cycles over its next three builds are compared with the predecessor's last ten. Worse on both brings the predecessor back.
5. **Two-step review.** A cheaper qualified reviewer may run first and block. A PASS counts only from a model at least as capable as the builder.
6. **Sessions, crews and reviews call `pick`.** With no registry, today's keys are used.
7. **`kgme models`** prints one row per role: the model, why, since when, and any candidate waiting. It is generated, so no page goes stale.
8. **The refresh runs** at the start of a crew and in the daily brief.

## Tests, red first
- A new id becomes a candidate, and no role picks it untried.
- A provider of class `none` is never read into the registry.
- A pin beats every choice. The builder's own id never reviews.
- A PASS from a less capable model does not count; its BLOCK does.
- A probe answered by another id refuses the switch.
- A successor worse on both measures is reverted, with one ledger line.
- A stale or missing list changes nothing.

## Outputs
- `kgme/models.py`, `kgme/models_io.py`, `kgme/models_trial.py`
- `kgme/session.py`, `kgme/crew.py`, `kgme/crew_io.py`, `kgme/review_run.py`, `kgme/brief.py`, `kgme/cli.py`
- `tests/test_models.py`, `tests/test_models_trial.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. `kgme models refresh` on the real list shows every Claude id it holds.
3. One reviewer trial ends with a score in the report.

## Needs from Michou
ADR-039, and after landing the `kgme.toml` diff that turns the ids into pins or removes them.
