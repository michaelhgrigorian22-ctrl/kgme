---
id: AUDIT-CDH-0033-IMPLEMENTATION
type: report
created: 2026-10-28T23:44:00-07:00
author: codex
source: inferred
sources: [CDH-0033, AUDIT-CDH-0033-DIRECTION, AUDIT-CDH-0033-DIRECTION-2]
tier: 2
status: final
handoff: CDH-0033
period: "2026-10-28"
reviewed_sha: 604c63d
---

# CDH-0033: inside the ship

Implementation checkpoint for 4 ordered increments, A through D. Michou selected direction 1 at 23:00, recorded in `604c63d` with score 4 × 0.8 = 3.2 and tally 11 of 11. The governing GPU limits are 10 ms mean and 12 ms P95 at 1440 × 900, with the 400 × 700 profile no worse than `9c360af`. The earlier handoff's geometry restriction and frame-budget wording are superseded by that direct ruling. Direction 2 remains a future row, “the approach”; direction 3 is recorded and not built. Cowork's native pass and Michou's look remain pending.

## A. Render

The perspective concourse has 7 furnished bays, 5 glass roof spans and an open end. The retained nebula, planets and dreadnaught occupy the view above the rooms. Each room keeps its original button as its only door sign. Its 4 px inset, 1 px line gap and 205 px event-line budget remain; the state line now has the same 205 px cap so longer state text cannot enlarge the sign. Complete text remains in the DOM, accessible name, pane and wall.

Procedural roughness, metalness and wear shade the copper and furniture; a 64 px procedural nebula cubemap supplies environment reflection. One directional key supplies PCF soft geometry shadows, at 2048 px on desktop and 1024 px on the compact profile. Static meshes share batches by material, and shadow maps update when geometry changes. The original SVG crew retain CSS drop shadows; they do not receive WebGL shadow maps. State-driven light pools supply the faint deck reflection, with additive room volumes, local haze and retuned bloom. Idle drift moves the scene slowly while the sign camera stays stable; follow travel remains 480 ms.

The phone keeps a smaller orthographic set, with the 7 original buttons packed into 5 rows between the HUDs. Desktop materials, shadows, reflection, volumes, haze and drift are disabled there. The phone's original bloom path remains. Reduced motion freezes the visual clock and disables bloom and depth of field. Calm removes the stage and labels and makes 0 composer calls.

Follow-only depth of field is **off by default**. A 30-second, ×2 Workshop comparison measured 6.9391 ms mean / 10.2799 ms P95 without it and 7.3602 / 12.2827 ms with it. The latter exceeds the 12.00 ms P95 limit. The optional query flag `?dof=1` retains the measured candidate; it never runs on the deck, phone or under reduced motion. [DoF evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-follow-dof-1/manifest.json).

The baseline self-check exposed a historical refusal being replayed as a fresh 1.8-second flash despite a paused replay. Over 4 seconds, reduced-motion captures changed by 42,186 / 41,457 / 91,085 pixels at 400 / 800 / 1440. Hydration now reconstructs old events without replaying their transient walks, bubbles or flashes; live events retain those responses. All visual deadlines use the frozen motion clock. For calm parity, both baseline and candidate are compared after the same explicit settling interval, with written states checked before the exact pixel comparison. [Baseline evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/baseline-selfcheck-1/manifest.json).

Optional desktop costs have independent query switches: `fx=0`, `shadows=0`, `materials=0`, `environment=0`, `reflection=0`, `volumes=0`, `fog=0`, `bloom=0` and `drift=0`. The read-only stationDiagnostics snapshot reports requested and effective settings, camera, profile and shadow resolution. No new dependency, texture file or build step was introduced; all served verification uses the existing pinned local Three 0.182.0 package, with external requests blocked.

## Measurements and remaining increments

Part A's served acceptance passes. B will add the promenade routes and post poses; C will add rows-only CSS3D wall screens; D will commit the standing station tests. The row remains open. Safari runs after D.

| Increment | 1440 GPU mean / P95, ms | 400 GPU mean / P95, ms | Paired 9c360af at 400, ms | Evidence |
| --- | ---: | ---: | ---: | --- |
| A render | 6.7629 / 10.4348 | 1.6999 / 1.9636 | 2.1138 / 2.4239 | [57 checks](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/manifest.json) |

A has 1,801 GPU samples per case. RAF mean is 16.6660 ms at both sizes; P95 is 16.7000 ms at 1440 and 16.8000 ms at 400. All 16 contrast cases pass across 1,314 measured text nodes, minimum 4.59258:1, with 0 unmeasured painted nodes. Chip overlaps are 0 / 0 / 0 at 400 / 800 / 1440 in both motion preferences, and all boxes fit 215 × 57 px. All 54 focus stops and Enter, Esc, a, c, p, r and 1–7 pass. All 6 calm comparisons differ by 0 pixels and make 0 stage render calls; the 6 reduced-motion deck/follow pairs differ by 0 pixels over 4 seconds. Page errors and external requests are 0; no new request occurs during the 30-second replay samples. Screens are absent in A and become required in C.

A's repository gate passes: 489 tests, 10 agent tests deselected, Ruff and formatting clean, 0 blocking lint findings, 147 advisory and 6 cosmetic. The precision suite now executes the actual station camera using local CDP request interception while preserving its board checks and 3 overlap assertions. [Gate log](../../../logs/scratch/design-review/cdh-0033/part-a-gate.log).

GPU timings use Chromium on Metal, DPR 1, 30 seconds at replay ×2, with disjoint timer queries around the complete WebGL composer. They exclude CSS composition; RAF timing is recorded separately. Each phone comparison measures `9c360af` immediately before the candidate in the same isolated browser. There is no tolerance added to the phone comparison. Contrast uses the established composited glyph measurement, at DPR 2, with every unmeasured painted element treated as a failure.

Implementation decisions: batching static geometry and caching its shadow map scores 2 × 0.2 = 0.4; analytic reflected light pools score 2 × 0.2 = 0.4; retaining the smaller phone set to meet its unchanged budget scores 3 × 0.2 = 0.6 and belongs on the approval screen. Depth of field's default is determined by the measured budget, not a taste decision.

## Captures and source identity

These A captures use the final measured source. Calm pairs have identical file hashes as well as 0 differing pixels. Each linked manifest retains the full capture inventory and dependency hashes.

| Capture | Before, 9c360af | After A |
| --- | --- | --- |
| 1440 × 900 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/baseline/1440-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/candidate/1440-deck.png) |
| 400 × 700 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/baseline/400-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/candidate/400-deck.png) |
| 1440 × 900 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/baseline/1440-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/candidate/1440-calm.png) |
| 400 × 700 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/baseline/400-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/candidate/400-calm.png) |

| A evidence item | SHA-256 |
| --- | --- |
| Station source | 19b26bc075b7a972ca347b6029c3ddab958e221bc7effaa345eed0822d367438 |
| Precision test, real perspective projection adapter | d4a34eeb0280f9090d6c0779dcf677e60e318f9fcc401d3956ba1030e89c249c |
| 1440 deck before | 50b9be902bf8b225ecef8e2f18f564e613af4ea303340d9494fcdbc80fb84192 |
| 1440 deck after | 7bfc9fefa2216e691a8fb5d91d3ce5c12febbc41a29f5360583c3d6212d00c70 |
| 400 deck before | 1c230703e506b01fa3c5c7a2bd307abb944534894e0e13d76848c9c569d125bb |
| 400 deck after | 644370885c533826a36f1be9c43bdd1c6a892b291e7abea301bfc81eac54178e |
| 1440 calm, both | 9549ab002052c7c34d5f02d4d703a570ee563a83d994751ee05d162577a67059 |
| 400 calm, both | 4766571b0fe74e2a9bc15f16d5b186629621df06cdd70124e6ff711ad0eeaa19 |
