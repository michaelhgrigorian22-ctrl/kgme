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
period: "2026-10-28/2026-10-30"
reviewed_sha: c045e01
---

# CDH-0033: inside the ship

The 4 ordered increments, A through D, are complete and pass the Chromium/repository gate: 500 tests and 0 blocking lint. The final default measures 4.1175 ms GPU mean / 4.7714 ms P95 at 1440; the phone is below its paired baseline. Desktop bloom and follow depth of field are off by default behind the documented flags. Safari verification is complete on the unchanged source: 34 contrast cases, 14 screen-coverage checks, 54 focus stops, 33 native clicks, exact calm and reduced-motion pixels, and 0 errors. **Row 21 is done.** Cowork's native pass and Michou's look remain pending.

Michou selected direction 1 at 23:00, recorded in `604c63d` with score 4 × 0.8 = 3.2 and tally 11 of 11. The governing GPU limits are 10 ms mean and 12 ms P95 at 1440 × 900, with the 400 × 700 profile no worse than `9c360af`. The earlier handoff's geometry restriction and frame-budget wording are superseded by that direct ruling. Direction 2 remains a future row, “the approach”; direction 3 is recorded and not built.

## A. Render

The perspective concourse has 7 furnished bays, 5 glass roof spans and an open end. The retained nebula, planets and dreadnaught occupy the view above the rooms. Each room keeps its original button as its only door sign. Its 4 px inset, 1 px line gap and 205 px event-line budget remain; the state line now has the same 205 px cap so longer state text cannot enlarge the sign. Complete text remains in the DOM, accessible name, pane and wall.

Procedural roughness, metalness and wear shade the copper and furniture; a 64 px procedural nebula cubemap supplies environment reflection. One directional key supplies PCF soft geometry shadows, at 2048 px on desktop and 1024 px on the compact profile. Static meshes share batches by material, and shadow maps update when geometry changes. The original SVG crew retain CSS drop shadows; they do not receive WebGL shadow maps. State-driven light pools supply the faint deck reflection, with additive room volumes, local haze and retuned bloom. Idle drift moves the scene slowly while the sign camera stays stable; follow travel remains 480 ms.

The phone keeps a smaller orthographic set, with the 7 original buttons packed into 5 rows between the HUDs. Desktop materials, shadows, reflection, volumes, haze and drift are disabled there. The phone's original bloom path remains. Reduced motion freezes the visual clock and disables bloom and depth of field. Calm removes the stage and labels and makes 0 composer calls.

Follow-only depth of field is **off by default**. A 30-second, ×2 Workshop comparison measured 6.9391 ms mean / 10.2799 ms P95 without it and 7.3602 / 12.2827 ms with it. The latter exceeds the 12.00 ms P95 limit. The optional query flag `?dof=1` retains the measured candidate; it never runs on the deck, phone or under reduced motion. [DoF evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-follow-dof-1/manifest.json).

The baseline self-check exposed a historical refusal being replayed as a fresh 1.8-second flash despite a paused replay. Over 4 seconds, reduced-motion captures changed by 42,186 / 41,457 / 91,085 pixels at 400 / 800 / 1440. Hydration now reconstructs old events without replaying their transient walks, bubbles or flashes; live events retain those responses. All visual deadlines use the frozen motion clock. For calm parity, both baseline and candidate are compared after the same explicit settling interval, with written states checked before the exact pixel comparison. [Baseline evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/baseline-selfcheck-1/manifest.json).

Optional desktop costs have independent query switches: `fx=0`, `shadows=0`, `materials=0`, `environment=0`, `reflection=0`, `volumes=0`, `fog=0`, `bloom=0` and `drift=0`. The read-only stationDiagnostics snapshot reports requested and effective settings, camera, profile and shadow resolution. No new dependency, texture file or build step was introduced; all served verification uses the existing pinned local Three 0.182.0 package, with external requests blocked.

## B. Inhabit

Live runs enter at the dock, cross the concourse, pass through their bay's doorway and aisle, and reach their workpost. Each walking step lasts 480 ms and covers at most 3 world units; longer straight sections contain repeated steps. Closing runs retrace the route to the dock. A run that closes during arrival turns from its actual position and retraces only the path already reached. Historical runs attach at their posts without replaying an arrival. Calm and reduced motion settle routes and prop transitions; reopening the stage does not replay accumulated travel.

The original builder stands beside its bench, with the existing jackhammer and boots on the floor. Reviewers lean over their lecterns; seated actors use the existing drawing, positioned against the real worktop, which masks the lower body. The guard paces its Airlock post, and Michou turns toward the followed room. No cast artwork, rendered mesh or light was added by B. A CPU sightline check against 54 bounds taken from the existing solid architecture hides characters and their tags/bubbles behind walls. Glass and the open concourse remain transparent to that check.

One written snapshot drives both the original views and the room props: working brightens the Workshop benches, transient lights the Review lecterns amber, refusal pulses the Airlock door, and a sync outcome opens the Archive hinge. Engine remains dark and dashed. Material emission is measured as linear colour luminance multiplied by intensity, not the intensity scalar alone. The phone settles cast at posts and omits the new route, pose and prop animation loop. Its paired sign rows now cap content to the available half-row width, preserving 16 px outer margins and an 8 px gap when later replay states make both signs long; single signs retain the 205 px content cap.

The full B acceptance pass observes 6 late-replay viewport cases, immediate hydration, a 14-step Workshop arrival, an 8-step departure and a sync run's mid-arrival reversal. Its 526 prop observations include 112 refusal frames and an actual Archive hinge movement of 1.05 radians. In the Review-follow case, 5 other-bay characters are correctly hidden behind solid bounds and the followed reviewer remains visible. All 7 original chip facts survive follow and Escape. Sightline and step-length choices each score 2 × 0.2 = 0.4; paired phone clipping is a measured budget repair, preserving the complete text in the accessible name, pane and wall.

## C. Logic windows

Seven CSS3D panels display the same snapshot and row formatter as the pane, without a second room-name heading. Their text remains selectable DOM text. The passive row containers add 0 Tab stops; the original pane retains keyboard interaction. The panels have an opaque ground, a faint scanline below the text, copper framing and an external glow. The 49 framing pieces share 1 instanced draw. The phone releases both the screen DOM and its hardware; calm removes the complete screen layer.

Following brings the selected panel beside the pane in the existing 480 ms travel. The overview shows a 48 px scroll viewport; follow allows 176 px. The quiet qualifier wraps within a followed row so it cannot squeeze out the event text. Room controls keep their original words and budgets. Both panel visibility and crew visibility use the architecture's shared sightline test. Engine and Dock resting mounts are calculated from the settled deck camera and original sign layout, so returning from a room restores the same positions.

At the compact width, Workshop and Review overview screens sit immediately outside their own signs with an 8 px horizontal gap. The original placements put 3 partially painted and 2 fully covered text nodes behind crew artwork. The moved mounts preserve the screen size, type and follow pose while restoring measurable text. This local placement choice scores 2 × 0.2 = 0.4.

Interaction checks cover 5 paths: calm interrupting travel and returning to a different room; a new run arriving between word updates followed by phone/desktop resize and Escape; changing lifecycle words without restarting unchanged panel travel; reduced motion turning off before a new follow; and Workshop followed by Escape restoring all 7 screens and their original sign gaps. The pane and screens use a fresh shared snapshot on direct refresh and resize. Text changes invalidate screen geometry only when its measured bounds change.

## D. Standing station checks

The station test module contains 11 pytest cases backed by 1 observed Chromium session. It embeds the 12 harness modules, materializes them in pytest's temporary tree, and reads the real station source. The historical baseline is extracted from `9c360af` and checked against its recorded SHA-256. The existing local Three 0.182.0 package and installed Chrome/Metal renderer are prerequisites; their absence fails the test instead of skipping it. No dependency, build step or Makefile change is added.

The suite measures the 3 paired 30-second GPU runs, the 12 chip cases, all 54 focus observations, every room's pane/screen parity, exact calm pixels, four-second reduced-motion pixels and diagnostics, crew routes, room props, 5 screen interaction paths and the complete contrast/coverage sweep. Six focus inventories require exactly the original 9 sequential controls, so an extra Tab stop cannot hide after the fixed traversal. Hidden screen descendants remain required by text coverage. Runtime errors, external requests, source mutation and missing GPU queries fail the suite. A bounded 840-second browser watchdog precedes the 900-second subprocess timeout.

The first D gate caught a desktop GPU tail failure on C's unchanged source: 7.9513 ms mean / 13.7544 ms P95 against 10 / 12 ms. The paired phone observation passed at 1.6259 / 1.9081 versus 2.2689 / 3.5355. All other station checks passed. Four policy canaries also failed because the chosen pytest base directory was inside the worktree, making their intended outside paths permitted repository paths. A second custom base under `/private/tmp` left 2 of those failures because that directory is also explicitly permitted by the repository configuration. Both guard tests pass with pytest's normal temporary location, which the final gate restores while keeping the uv cache inside the worktree. No policy code changes follow from those fixture mistakes. The failed evidence is retained; D is not accepted by substituting the earlier passing C timing. [First D observation](../../../logs/scratch/design-review/cdh-0033/part-d-pytest-1/station-native0/evidence/manifest.json), [second D observation](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-2/manifest.json).

Four serial 30-second comparisons reproduced and isolated the render cost. Default measured 8.4437 / 13.7108 ms; bloom off measured 4.2161 / 4.8620; shadows off measured 7.2425 / 9.8807; half-dimension bloom targets measured 6.2030 / 9.2791. The half-dimension candidate preserved the look in the captured comparison, but the second full gate still measured 8.1408 / 13.0804 despite confirming the intended 360 × 225 bright target. D therefore applies Michou's explicit budget fallback: bloom is off by default on nonphone profiles, with the retuned effect retained behind `?bloom=1`. That opt-in uses half-dimension targets; `?bloom=1&bloomScale=1` restores the former full targets. Neither opt-in is certified within the default budget. Copper, glass, soft shadows, state-light pools, volumes and the full-resolution scene remain; the phone keeps its original bloom path. The discarded half-target default scored 2 × 0.2 = 0.4; the final switch is determined by the hard budget rule. [Comparison evidence](../../../logs/scratch/design-review/cdh-0033/part-d-perf/ablation-1/manifest.json).

## Safari verification, closed 2026-10-30

Safari 26.6.2 passes the remaining verification on D's unchanged source. The final evidence combines [D-safari-resume-4](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-resume-4/manifest.json), whose contrast and native-click suites pass, with the complete [D-safari-behavior-only-3](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-behavior-only-3/manifest.json), which passes the unchanged shared behavioral assertions in 1 session. The first manifest remains **FAIL overall** because its behavioral suite was interrupted; the second explicitly closes that suite. Both retain 0 errors, 0 warnings and matching source hashes before and after. No production source or standing test changed during either attended resume.

The 34 contrast cases comprise 16 base, 4 compact and 14 followed-screen cases. All 2,908 measured text nodes pass, including 190 screen observations, at minimum 4.54877:1, with 0 failed or unmeasured painted nodes. All 14 coverage checks account for all 48 expected text-node identities. Native clicks pass at 400, 800 and 1440: 21 room clicks and 12 control clicks. The completed behavioral session passes 6 chip cases with 0 overlaps, oversized signs, invisible signs or out-of-bounds signs; 6 inventories of exactly 9 controls; all 54 focus stops; and Enter, Escape, a, p, r and 1–7 with screen/pane parity. All 6 calm comparisons against `9c360af` differ by 0 pixels and make 0 stage render calls. All 6 reduced-motion deck/follow pairs differ by 0 pixels over 4 seconds, with identical choreography and screen diagnostics.

The earlier 181,208-pixel phone difference in resume 4 and 27,756-pixel desktop difference in resume 2 are retained as failed observations. The phone difference did not recur in a focused [6-sample probe](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-settle-probe-1/manifest.json): both the native screenshot and direct WebGL framebuffer remain identical through 8 seconds, with 0 active animations. Michou confirmed app switching and then kept Safari in front. The final behavioral run passes every original pixel assertion; it adds no tolerance or settling delay. Its 0 retried frame waits distinguish that completed pass from the interrupted attempts. Earlier failed runs are not relabeled as passing.

The scratch adapter now permits 1 recovery when native visibility or focus is lost during a frame wait, only after the OS explicitly reports unlocked. Each attempt retains its 3-second deadline; a visible, focused timeout still fails, as do a locked or unknown lock state and a failed second attempt. The adapter never repeats a key, click or product assertion. The final run needed 0 such recoveries. Current scratch hashes are 9ba53206463964fe9e2005fee75d87153469730aeb5b09d72f938af10a189cc8 for safari-lib.mjs and 2133ee678f963404deb6b934f1c7d3d6d48d71a8524eed752ffcb9f6696f8749 for safari-behavior-only.mjs. The full runner and lossless crop hashes recorded below remain unchanged.

The final native [1440 deck](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-behavior-only-3/candidate/1440-deck.png), [400 deck](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-behavior-only-3/candidate/400-deck.png) and [Workshop screen](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-resume-4/contrast/screen-2-visual.png) supplement the paired before/after captures below. Their manifests retain each capture's SHA-256 and original full-window image. A, B, C and D remain `7274997`, `f5e514e`, `8367014` and `c045e01`; the row closes without another production patch. Cowork's native pass and Michou's look are the next steps. No other work is taken.

This 3-document closeout passes all 19 coherence tests and git diff whitespace checks. [Final lint](../../../logs/scratch/design-review/cdh-0033/final-closeout-lint.log) reports 0 blocking, 147 advisory and 6 cosmetic findings. The unchanged production source and standing tests retain D's 500-test repository gate; Safari was the last served verification.

### Earlier attended checkpoints, superseded by the completed pass above

At the 02:25 checkpoint, Safari 26.6.2 successfully starts through safaridriver, but its document remains hidden and unfocused, with 0 frames and 0 composer calls. A diagnostic retry activates Safari and retains the same 3-second frame bound; it records 0 frames after 3.195 seconds. The read-only OS check reports both IOConsoleLocked and CGSSessionScreenIsLocked true. The source loads, but Safari render, contrast, keyboard and native-click verification remain unverified at that checkpoint. [Safari evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-smoke-2/manifest.json), [lock-state evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-smoke-2/lock-state.json).

The first resumed command found 2 harness problems. Plain Tab did not traverse Safari's controls under the user's existing keyboard preference; native Option-Tab does. Safari's iframe-element screenshot also omitted or displaced CSS3D pixels despite correct DOM bounds. Six CSS-property probes and a projection-equivalent coordinate probe made no production change. A paired capture of the unchanged page then showed the Workshop rows correctly in the full-window screenshot and absent from the iframe-element screenshot. The adapter now crops the full-window sRGB capture at exact device-pixel bounds, verifies every copied pixel and retains the original window capture. It does not resize, reconstruct or substitute screen content. [Paired capture evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-capture-probe-1/manifest.json), [actual Workshop window](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-capture-probe-1/workshop-window-crop.png).

With that capture correction, Safari 26.6.2 passes all 34 contrast cases: 16 base, 4 compact and 14 followed-screen cases. It measures 2,907 text nodes, including 190 screen observations, with minimum 4.54877:1, 0 failed or unmeasured painted nodes, all 14 complete screen-coverage records, 0 errors and 0 warnings. The source hash remains the delivered D hash. [Safari contrast evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-resume-2/manifest.json). That run is **FAIL overall**, because behavior and native clicks did not complete successfully; its contrast result is not a whole-row pass.

The first resume passed 21 native room clicks and 12 control clicks across 3 sizes, with 0 errors. Subsequent focus instrumentation found a visible but unfocused document: `:focus-visible` was false while native Tab traversal still moved the active element. The adapter now raises the actual station window, uses native Option-Tab and checks visible focus before input and capture. A focused probe passes all 9 controls at 400, and a fresh reduced-motion page at 1440 changes 0 pixels over 4 seconds. These probes do not replace the required 54-stop and complete reduced-motion pass. The earlier full behavioral attempt also recorded 27,756 changed pixels in its 1440 reduced pair; that observation remained unresolved at this checkpoint. [Focus and still-frame probe](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-motion-probe-2/manifest.json).

The October 29 rerun stopped during initialization with a hidden document and 0 or 1 frame within the 3-second bound. The read-only OS check again reports IOConsoleLocked true. No station source or standing test changed during this resume, and no browser preference was changed. [Attended stop](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-resume-3/manifest.json), [lock evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-safari-resume-3/lock-state.json).

This met Michou's explicit attended-stop condition. A, B, C and D were committed as `7274997`, `f5e514e`, `8367014` and `c045e01`; the handoff and queue row 21 remained open. The recorded resume command, subsequently executed on October 30, was:

```sh
node logs/scratch/design-review/cdh-0033/implementation-verify/safari-run.mjs D-safari-resume-4 --screens-required
```

That command repeated the complete Safari behavior, 21 native room clicks, 12 native control clicks and contrast/screen sweep. The remaining 54 focus stops, all calm/baseline comparisons and all reduced-motion pairs have now passed together in the final behavioral session above. This historical resume instruction is complete.

The October 29 scratch resume adapter hashes are 44c16a59841865da42644209f499f34480f6f98f38580dfd5a99f1441418a8f6 for safari-lib.mjs, 05d836db1a39b1926d723211c6c0d2c49acb8a8a9eefbe26c5ae358f33c92f49 for safari-run.mjs and 627e5a302e27b512cfe062fde42d7549f964ab77b6e9424fd4d977fb9fae25d8 for safari-png-crop.mjs. The native capture and focus corrections are verification mechanics, with 0 visual decisions or production changes.

The October 29 checkpoint changes only the report and design README. Its 19 coherence tests pass, git diff whitespace checks pass, and lint reports 0 blocking, 147 advisory and 6 cosmetic findings. The unchanged code retains D's 500-test repository gate; no further served check ran before that checkpoint committed. [Checkpoint lint](../../../logs/scratch/design-review/cdh-0033/safari-resume-doc-lint.log).

## Measurements

Parts A, B and C pass their served acceptance, committed as `7274997`, `f5e514e` and `8367014`. D's full repository gate passes at `c045e01`. Safari verification is complete as recorded above; row 21 is done pending Cowork's native pass and Michou's look.

| Increment | 1440 GPU mean / P95, ms | 400 GPU mean / P95, ms | Paired 9c360af at 400, ms | Evidence |
| --- | ---: | ---: | ---: | --- |
| A render | 6.7629 / 10.4348 | 1.6999 / 1.9636 | 2.1138 / 2.4239 | [57 checks](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/A-final-1/manifest.json) |
| B inhabit | 6.4516 / 9.9430 | 1.7465 / 2.0116 | 2.1063 / 2.4283 | [B observations](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/B-full-1/manifest.json) |
| C logic windows | 7.5117 / 10.1363 | 1.5516 / 1.9138 | 1.9970 / 2.3753 | [C observations](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/manifest.json) |
| D final default | 4.1175 / 4.7714 | 1.6420 / 1.8978 | 2.1241 / 2.3886 | [119 observations](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/manifest.json) |

A has 1,801 GPU samples per case. RAF mean is 16.6660 ms at both sizes; P95 is 16.7000 ms at 1440 and 16.8000 ms at 400. All 16 contrast cases pass across 1,314 measured text nodes, minimum 4.59258:1, with 0 unmeasured painted nodes. Chip overlaps are 0 / 0 / 0 at 400 / 800 / 1440 in both motion preferences, and all boxes fit 215 × 57 px. All 54 focus stops and Enter, Esc, a, c, p, r and 1–7 pass. All 6 calm comparisons differ by 0 pixels and make 0 stage render calls; the 6 reduced-motion deck/follow pairs differ by 0 pixels over 4 seconds. Page errors and external requests are 0; no new request occurs during the 30-second replay samples. Screens are absent in A and become required in C.

A's repository gate passes: 489 tests, 10 agent tests deselected, Ruff and formatting clean, 0 blocking lint findings, 147 advisory and 6 cosmetic. The precision suite now executes the actual station camera using local CDP request interception while preserving its board checks and 3 overlap assertions. [Gate log](../../../logs/scratch/design-review/cdh-0033/part-a-gate.log).

B repeats the 3 × 30-second GPU runs with 1,801 samples each. All 16 contrast cases pass across 1,308 painted text nodes, minimum 4.59258:1, with 0 unmeasured painted nodes. The 54 focus stops pass; all 12 chip cases across 2 replay snapshots, 3 sizes and 2 motion preferences have 0 overlaps and 0 out-of-viewport signs. All 6 calm comparisons and all 6 four-second reduced-motion pairs differ by 0 pixels. Frozen choreography diagnostics also match exactly. Page errors, external requests and requests during the performance observations are 0.

B's repository gate passes: 489 tests, 10 deselected, Ruff and formatting clean, 0 blocking lint findings, 147 advisory and 6 cosmetic. [Gate log](../../../logs/scratch/design-review/cdh-0033/part-b-gate.log).

C's repository gate passes: 489 tests, 10 deselected, Ruff and formatting clean, 0 blocking lint findings, 147 advisory and 6 cosmetic. [Gate log](../../../logs/scratch/design-review/cdh-0033/part-c-gate.log). Its unchanged source also passes 54 focus observations, all 12 chip cases, all 6 exact calm comparisons, all 6 four-second reduced-motion comparisons, the crew/prop observations and all 5 screen-interaction paths. Both frozen choreography and frozen screen diagnostics match exactly. Page errors and external requests are 0.

C's final contrast sweep passes all 34 cases: 16 base, 14 followed screens and 4 compact screen views. It measures 2,901 text nodes, including 190 screen observations, at a minimum 4.59258:1, with 0 failed or unmeasured painted nodes. All 14 followed-room coverage records pass. [Final contrast evidence](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-contrast-final-1/manifest.json). This sweep replaces the contrast portion of C-full-1, whose only failures were the 2 phone-pane whitespace slivers described below; the source SHA-256 is identical across both runs. The full run supplies the GPU and behavioural evidence, and the final sweep supplies the corrected contrast evidence.

D's final repository gate passes: **500 tests, 10 deselected, 0 blocking lint**, 147 advisory and 6 cosmetic; Ruff and formatting are clean. [Gate log](../../../logs/scratch/design-review/cdh-0033/part-d-gate-3.log). The standing test's 119 observations pass in one session, with 1,801 GPU samples per timing case, 0 invalid/pending queries, 0 page errors and 0 external requests. All 34 contrast cases measure 2,901 text nodes, including 190 screen observations, at minimum 4.59258:1, with 0 failed or unmeasured painted nodes and all 14 screen coverage checks complete. The 12 chip cases, 54 focus observations, 6 complete focus inventories, 6 exact calm comparisons, 6 four-second reduced-motion comparisons, crew/prop observations and 5 screen interactions pass. Source and test hashes below identify the delivered default. Evidence copies retain captures, manifests and fixture HTML, excluding browser profiles.

GPU timings use Chromium on Metal, DPR 1, 30 seconds at replay ×2, with disjoint timer queries around the complete WebGL composer. They exclude CSS composition; RAF timing is recorded separately. Each phone comparison measures `9c360af` immediately before the candidate in the same isolated browser. There is no tolerance added to the phone comparison. Contrast uses the established composited glyph measurement, at DPR 2, with every unmeasured painted element treated as a failure.

C extends the dense-text fallback with paired white and coloured swatches, the same 3 × 3 opaque-core rule as the glyph path, original-node ownership and unchanged text ranges. The previous fallback counted antialiased rectangle edges: one recorded edge measured 1.27004:1 while 112 solid pixels in the same swatch measured 11.04803:1. The 4.5:1 threshold is unchanged. A failed core may be excluded only if an isolated, unstroked original white glyph produces exactly 0 changed pixels across all original ranges, with every range unchanged; the captures and explicit exclusion remain in the evidence. This distinguishes the phone pane's exposed whitespace from actual unmeasured ink. Followed-screen coverage requires every original text node, including hidden descendants, to be measured over real scroll positions, which caught the squeezed Workshop event and prevents hiding text to pass.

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

B source SHA-256 is 1cafd3a4e278a53f87ae262239a99babd72572599a80bbe37df5b4b13a2aef97. Its [1440 deck](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/B-full-1/candidate/1440-deck.png) hashes to c0e1085c2eca6dad4affbcad0763defeb7a6b4e7cb63d27832acbb7367987afc; its [400 deck](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/B-full-1/candidate/400-deck.png) hashes to 7a1ca291e7fd9a488fa7a8f92222b825e61d41f2efe1462c30f29b558b074c0a. The [27 room captures](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/B-visual-2/manifest.json) retain all followed views and their hashes.

C source SHA-256 is 41ec37acba5fafcc38aa5e65908b8d0b85485fe23406cc5f065c574620c05ce8. Its 1440 deck capture hashes to d6a2dd4f45034474dc89d12bfec4244c5c4f40ee7dc3af1048717214c12aec63; its 400 deck capture hashes to 4a70432b9b4277879a08c740c0409118170c357a274daa7f13e9707f573af062. Calm retains the identical 1440 and 400 hashes listed for A.

| Intermediate C capture | Before, 9c360af | After C |
| --- | --- | --- |
| 1440 × 900 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/baseline/1440-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/candidate/1440-deck.png) |
| 400 × 700 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/baseline/400-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/candidate/400-deck.png) |
| 1440 × 900 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/baseline/1440-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/candidate/1440-calm.png) |
| 400 × 700 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/baseline/400-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/C-full-1/candidate/400-calm.png) |

| D delivered code | SHA-256 |
| --- | --- |
| Station source, measured bloom fallback | fd589365aae27cd40db0fe56b17810dec778ad77c97fb75857512614befeba5b |
| Station test module | 6abf881154d3a5d84be91df6731d561da1530ca4feac718370410d4fcb36659d |
| Precision test retained from A | d4a34eeb0280f9090d6c0779dcf677e60e318f9fcc401d3956ba1030e89c249c |

| Final capture | Before, 9c360af | After D |
| --- | --- | --- |
| 1440 × 900 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/baseline/1440-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/candidate/1440-deck.png) |
| 400 × 700 deck | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/baseline/400-deck.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/candidate/400-deck.png) |
| 1440 × 900 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/baseline/1440-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/candidate/1440-calm.png) |
| 400 × 700 calm | [Before](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/baseline/400-calm.png) | [After](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/candidate/400-calm.png) |

Final 1440 deck hashes are 50b9be902bf8b225ecef8e2f18f564e613af4ea303340d9494fcdbc80fb84192 before and 378334aa9075d9a64838042ba7a3c5bfda3c36151c462b7e9f4d16ca47272940 after. Final 400 deck hashes are a0ad6dc3109202befea68c2130f8a4f66164ea224f163e2845ce8d6eab65185f before and 7a1ca291e7fd9a488fa7a8f92222b825e61d41f2efe1462c30f29b558b074c0a after. Both calm pairs retain the identical hashes listed for A. The final [Workshop follow capture](../../../logs/scratch/design-review/cdh-0033/implementation-verify/runs/D-gate-3/contrast/screen-2-visual.png) shows the crew at their benches with the rows beside the unchanged pane; its hash is in the manifest.
