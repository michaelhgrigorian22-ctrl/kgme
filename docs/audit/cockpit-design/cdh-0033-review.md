---
id: AUDIT-CDH-0033-REVIEW
type: report
created: 2026-10-30T17:55:00-07:00
author: cowork
source: inferred
sources:
  - CDH-0033
  - docs/audit/cockpit-design/cdh-0033-direction-2.md
  - docs/audit/cockpit-design/cdh-0033-implementation.md
  - AUDIT-CDH-0019-CHIP-BUDGET-REVIEW
  - docs/design/cockpit-v0/station/ at f845239
  - logs/scratch/design-review/cdh-0033/
  - logs/scratch/design-review/cdh-0033-review/
tier: 2
status: final
handoff: CDH-0033
period: "2026-10-30"
reviewed_sha: f845239
review_canvas: "private artifacts: KGME Station https://claude.ai/artifact/HgsBCZ7fbFcZzFPVod6pWf version 20 (f845239; the live body matched 9c360af before the publish); KGME Cockpit v0 review copy stays at service version 42 (5be85a8; no board changed)"
---

### Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| CW42 | record | `docs/audit/cockpit-design/cdh-0033-implementation.md`, the default render | Desktop bloom and the follow-only depth of field are **off by default**: with the tuned bloom the full gate measured 8.14 ms mean / 13.08 ms P95 at 1440 against the 10 / 12 ms limit adopted with direction 1 (`604c63d`), so Codex applied the budget fallback and kept both behind `?bloom=1` (half-dimension targets; `&bloomScale=1` for the former full ones) and `?dof=1`. The handoff wrote 16.7 / 20 ms; the adopted 10 / 12 is tighter, so the fallback is a hard-rule outcome and not a defect. Whether the station should carry bloom by default is a look call that only Michou makes: it means raising the P95 line to ~14 ms, or accepting the off default. | Record for Michou's look; the two renders to compare are Codex's ablation captures under `logs/scratch/design-review/cdh-0033/part-d-perf/ablation-1/` and `?bloom=1` on a served copy. The flag cannot be checked through the artifact URL (the query does not reach the embedded page), so the comparison is not made here. 4 × 0.5 = 2.0, asked. |

### Verdict

PASS. Nothing blocks; one taste decision is recorded for Michou (CW42). `f845239` is the approval candidate once it is an ancestor of `main`.

### Notes

**Scope.** Cowork's native and standalone review of CDH-0033 (A `7274997`, B `f5e514e`, C `8367014`, D `c045e01`, closed in `f845239`): direction 1, inside the ship, chosen by Michou on 2026-10-28 at 23:00 with three conditions (the sky stays visible through the glass roof, the seven chips become the rooms' door signs, the sketch-1 render pass). ADR-023: the reviewer is never the builder; Codex's reports are read as data and their checks repeated by other means. Since `c045e01` only the report, the handoff's `status` and the README changed; the station source is byte-identical (`fd589365…`), so the standalone pass on `c045e01` holds for `f845239`.

**Delivered and republished.** The station at `f845239` was published as KGME Station version 20 after the live body's hash was compared with `9c360af` (equal; no editor drift). The sprites and the sample ledger did not change and carry forward. No board changed, so the review copy stays at version 42.

| check | Codex measured | Cowork measured | holds |
|---|---|---|---|
| Direction 1's three conditions | the glass roof and open end, the original buttons as door signs, crew at their posts | Natively at 1440 × 900 (version 20): the nebula, the ringed planet and the dreadnaught through five roof spans and the open end; one door sign per room over its bay; the builders at the workshop bench, the reviewer at its lectern, the guard at the airlock, Michou on the bridge (`native-station-v20-1440-deck.jpg`) | yes |
| Frame budget | 4.1175 ms mean / 4.7714 ms P95 GPU at 1440 (default); 400 at 1.6420 / 1.8978 against `9c360af`'s 2.1241 / 2.3886; bloom-on 8.14 / 13.08 | Not re-timed: SwiftShader paints a frame every 0.6 to 1.4 s and the browser pane runs the page as a background page, so Codex's Metal numbers are the record (CW42) | recorded |
| Chip overlaps (CW34, CW40) | 0 / 0 / 0 at 400 × 700, 800 × 600, 1440 × 900, Chromium and Safari | Standalone on the committed page (`station33.py`): **0 / 0 / 0**, 7 chips in view at each size, heights 57 and 40 px (the CW40 budget). Natively at 800 × 600 and at the pane's own 800 × 1083 the seven door signs sit clear of one another (`native-station-v20-800x600.jpg`, `native-station-v20-800x1083.jpg`) | yes |
| The logic window equals the pane | 14 screen-coverage checks, 48 text-node identities, 190 screen observations | Standalone: following the workshop, `#panerows` and `#logic-windows .logic-screen[data-room=workshop] .console-rows` hold the same 2 rows, equal text row for row; 7 `.logic-screen` panels, one per room. Natively: the workshop's wall screen and the pane show the same two runs, `c70d687b…8447` and `3f9e21aa…c0d1`, both working (`native-station-v20-1440-follow-workshop.jpg`) | yes |
| Esc, calm, reduced motion | 54 focus stops, 6 exact calm comparisons, 6 exact 4 s reduced-motion pairs | Standalone: `Esc` returns to "the whole deck" and hides the pane; `c` hides the stage and `#logic-windows`, 7 rooms remain. Natively at 1440: calm shows the wall, 7 rooms in 3 columns, no stage (`native-station-v20-1440-calm.jpg`). Reduced motion not re-captured; Codex's pixel-identical pairs are the record | yes (motion recorded) |
| Contrast | 34 Safari cases, 2,908 nodes, minimum 4.549; Chromium 16 cases earlier | The composited sweep (`sweep33.py`) read the 400 deck at 0 failures, minimum 4.78, and the 1440 deck at 74 of 76 measured nodes ≥ 4.5 with two readings of 1.0 on chip labels. Both are the method's artifact, not the page's: the door signs are re-projected from the camera every frame, so a chip that moved between the sweep's two captures reads as foreground equal to background; a direct read of the painted frame gives the same labels `rgb(207,230,239)` on `rgb(10,12,16)`, about 15:1 (`standalone-c045e01-chip-crop-1440.png`). The sweep's overlays-hidden pass is unusable on this layout for the same reason and is not counted. Codex's two-engine record stands | yes (recorded) |
| No network, no errors | 0 new requests, 0 errors | Standalone at three sizes: 0 external requests, 0 page errors; one 404 on a first load at 1440 did not reproduce on two further loads and names no station resource | yes |
| The standing test | `tests/test_design_station.py`, 500 tests, 0 blocking lint | Read; not re-run on the VM; the gate output in the report is the record | recorded |
| Scope | the station, the test, the report; A–D by pathspec | `git diff --stat 9c360af..f845239 -- docs/design/` touches only `station/index.html`; `main` is at `80cde6e` and has not yet absorbed `c045e01`..`f845239` | yes |

**Rulings.** Codex's own scores on the open list (static batching 0.4, analytic light pools 0.4, the smaller phone set 0.6) are recorded there for the approval screen; none is disputed here. CW42 is the one item asked.

**Observation, not a finding.** In the portrait pane (800 × 1083) the workshop's wall screen is partly off the left edge; the pane is the accessible source of truth and serves the same rows, as CDH-0033 C.8 allows. The sweep lesson joins the lessons file: a two-capture contrast method needs a layout that does not move between captures.

**Evidence** is under `logs/scratch/design-review/cdh-0033-review/`; hashes taken on the Mac after delivery.

| File | SHA-256 |
|---|---|
| `station33.py`, `station33.json` (chips, pane↔screen parity, Esc, calm, errors, requests on `c045e01` at three sizes) | `45ad54f3ee260c43df8ce6cb60bc5554f04c66988462a4ac78602e48a4f77988`, `6fc56431efdd4237142ebfc266308cae11c0967d1513e8eba1376f918efcd8d9` |
| `sweep33.py`, `sweep33.json` (the composited sweep of the deck at 1440 and 400) | `1c2ba76d95ab1212c94ac7dfa7ca8e6365ba195a7e0c816a38fe42b4a135fc2f`, `3c3e9f675b49eceb2c036102a2a0d9d184acbff2b44fc744b9dc5b4520a7460a` |
| `standalone-c045e01-chip-crop-1440.png` | `07604e429c36419239e924e6d1d48214ab648f1d18826e90d070840434199c10` |
| `native-station-v20-1440-deck.jpg`, `native-station-v20-1440-follow-workshop.jpg`, `native-station-v20-1440-calm.jpg` | `33b91e776b2ff3eac236278a8a2c60f16cd0c2b906ce1cacce1bd432e4011df0`, `8cdc6bdc53b129833e1ca7a24be56bf2f4b0dcff7049c7ee3b9ef67226b2c304`, `d983b66abec76ba8dfe55a457d602fcf5c7cb50da67f44e699d7b724d9ac0fb4` |
| `native-station-v20-800x600.jpg`, `native-station-v20-800x1083.jpg` | `7e4b9ce5b70c728d169b44e417ee76c3af198d47fee1e354b123ebee586e5f75`, `a69b3bad748c91d0afc37c023f90b675198bfda7411218997b156b4b3fdf2b9c` |

**Next.** Michou looks at version 20 and answers CW42. `f845239` lands on `main` with its next commit; then `kgme approve --what canvas --sha f845239 --note "…"` supersedes the `9c360af` candidate. This report is not that approval.
