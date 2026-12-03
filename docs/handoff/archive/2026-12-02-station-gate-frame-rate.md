---
id: HANDOFF-0112
type: handoff
created: 2026-12-02T00:55:00-08:00
from: claude-code
to: claude-code
tier: 2
status: superseded
depends_on: []
---

# Proposal 0112: the station checks must not fail on the machine's frame rate

Drafted by the conductor during the night run of 2026-12-01 to 12-02.

## Why
- **The gate has been red five times in a row on a diff that cannot cause it.** HANDOFF-0105's diff is two Python files, two tests and a report. Its gate was green once (ledger, 2026-12-01T11:22:55-08:00) and red at 23:40, 23:56, 00:11, 00:26 and 00:42 (ledger keys `gate:HANDOFF-0105:2` to `:6`, failing 2, 3, 2, 2, 2). The loop halted at 00:42:37 on "the failing-check count has not fallen in 3 gates".
- **Every failure is in the station suite of the design tests.** The last two gates each failed `test_station_crew_routes_and_hydration_are_observed` and `test_station_session_has_no_runtime_or_resource_errors`, on the choreography checks `builder-to-workshop` and `dock-run-to-exit`, with "Actual position did not advance across leg N" (`verifyRoute`, `tests/test_design_station.py:404`; read from the harness output). By the builder's account the 23:40 and 00:11 gates failed on `builder-to-workshop` too, and the 23:56 gate failed the GPU budget and "Replay did not advance at x2" (line 234).
- **The measured cause is the frame rate, not the scene.** The harness samples the page once per `requestAnimationFrame`. The mean gap between frames at 1440 px was 98.6 ms, 77.3 ms, 41.8 ms and 90.1 ms in the last four gates. Sixty frames a second is 16.7 ms. GPU time per frame stayed at 3.4 to 4.1 ms against a budget of 10. A route leg that gets too few frames cannot show the progress the check asks for.
- **Why the frame rate fell is not proven.** Three things differ between the green gate and the red ones, and tonight's runs cannot tell them apart:
  1. The gate drives the installed Google Chrome (`tests/test_design_station.py:88` and `:760`), which updates itself. It went from 158.0.8127.37 to 158.0.8127.107 on 2026-12-01 at 16:04 (the dates of the version folders inside the app).
  2. The Mac was restarted at about 22:37 (`uptime` at 00:27 read 1:51).
  3. The red gates were all started from the conductor's Hermes Desktop session, as background processes. Who started the green one is not in the ledger.
- **Load from the conductor is ruled out as the whole cause.** The gate at 00:42 ran with the display off and the conductor idle, and its frame gap was 90.1 ms, worse than the 41.8 ms of the gate before it.
- **What it costs.** Every review runs `make check` first, so no handoff can pass review on this machine until this is fixed or the cause goes away. `make check` on `main` is likely red for the same reason.

## What
1. **Find the cause first.** Run the station harness alone under each condition and record the mean frame gap: from a terminal Michou opened and from the conductor's session; with the installed Chrome and, where one can be had, with a pinned Chrome for Testing build of the earlier version. The report names which change moved the number.
2. **Choreography is checked on the page's clock, not the wall clock.** The route checks (`verifyRoute` and the `sample` helper that feeds it) step the motion clock in fixed increments through the test hook the page already has (`__stationTest`, and the `__freeze` switch the harness injects at line 78), and read the position after each step. A slow machine then takes longer and observes the same frames.
3. **Timing checks say when the machine could not measure.** The performance checks (the GPU budget, replay at x2) stay on real time. When the mean frame gap of a 30 second sample is over a stated limit, the check's result is `UNMEASURED`, the suite fails with the line "station: frame gap N ms, the machine cannot measure this run", and the gate note in the ledger carries that sentence. A red gate for this reason is then told apart from a regression at a glance. It is still red.
4. **The browser is named in the gate's record.** The station manifest already holds the Chrome product string. The harness prints it in its final line, so a change of browser between two gates is visible without opening the manifest.
5. **Pinning the browser is decided after item 1.** If the self-update is the cause, the fix is a pinned Chrome for Testing build, fetched once like the three.js folder and listed in `docs/toolbox.md`. That is a dependency and a download, so it is its own decision, with its version and source stated. This proposal does not take it.

## Addendum, 2026-12-02 14:05 (the conductor): the cause is where the gate is started
The experiment under "Michou's part" was run, three times over, and it settles the "Why":
- **From Michou's terminal: green, at exactly 60 frames a second.** The station suite alone (11 passed), the HANDOFF-0105 gate at 11:35 and `make check` on `main` from 13:13 to 13:25. In that last run the mean frame gap at 1440 px was 16.666 ms, with 1,801 GPU samples in the 30 seconds.
- **From the conductor's Hermes Desktop session: red, every time.** Six gates overnight and two more in daytime, inside the HANDOFF-0079 crew, at 13:45 and 13:59 (ledger keys `gate:HANDOFF-0079:base-facts:2` and `:3`, failing 2 each). Mean frame gaps of 71 and 101 ms at 400 px in the first, 52.5 ms at 1440 px in the second.
- **Same machine, same Chrome, same boot, twenty minutes apart.** So the Chrome update, the restart and the time of day are ruled out. A process tree that descends from the Hermes app draws the headless page at a third to a sixth of the rate.
- **The mechanism is not known.** Candidates to test first: the scheduling class macOS gives the app's child processes, and the stripped environment the fence launches `kgme` with.

What changes in this proposal: item 1 is answered, so the build starts at item 2. A new item comes first and is the real fix: find why the conductor's process tree is throttled and start gates so they are not. Items 2 to 4 still stand, because a gate that goes red on the machine's frame rate with no word of it cost a night. Until the fix lands, crews and reviews that need a gate are started from Michou's terminal.

## Addendum, 2026-12-02 16:45 (the conductor): a third case, from Michou's terminal, on battery
The HANDOFF-0079 crew of 14:58 lost its first task at the merge trial, and the trial's only failure was the station suite's performance comparison:
- **The task was good.** `base-facts`: gate green at 15:18 and 15:30 (60 frames a second, 1,801 GPU samples, pytest folder `pytest-13`), review PASS (AUDIT-0248), commit `be6dd92`.
- **The trial two minutes later drew at exactly 30 frames a second.** `pytest-14`, 15:32 to 15:44: mean frame gap 33.33 ms at all three widths, 901 GPU samples each. Same terminal, same `caffeinate -dis`.
- **What failed:** one check, `performance-budget`, on the rule at `tests/test_design_station.py:244` (phone GPU P95 must not exceed the paired baseline's): 2.756 ms against 2.381 ms. Desktop was 4.12 ms mean against a limit of 10. No choreography check failed; 120 checks ran.
- **The machine was on battery throughout,** 44% at 14:52 and 16% at 16:00, and was plugged in at 16:12. Low Power Mode was off (`powermode 0`). Whether the falling charge caused the halved rate is not established; the two gates before it were also on battery and ran at 60.
- **Two more things this shows.** The paired comparison fails on a 0.4 ms difference between two 30-second samples, with no tolerance, so it can fail with nothing wrong. And the trial's `make check` output is captured and dropped (`kgme/crew_io.py:440`), so the refusal says "make check is red on the merge result" and nothing else; the cause had to be read out of pytest's temporary folder.

What this adds to the build: the suite states the frame rate it measured and refuses to judge, rather than fails, when it is not 60; the paired phone comparison gets a tolerance or a repeat; and the trial keeps its `make check` output where the refusal can name it.

## Tests, red first
In the station suite's own file, with a fixture page and no browser where one is not needed:
- A route sampled at one frame in six still passes, because the clock is stepped (red today).
- A route whose position jumps a waypoint still fails.
- A 30 second sample with a mean frame gap over the limit gives `UNMEASURED` and the one-line message, not a budget failure.
- The final line of the harness names the browser's product string.

## Outputs
- `tests/test_design_station.py`
- one report under `docs/audit/`, with the frame gaps measured in item 1

If item 2 needs a change to the station page's test hook, the page's path is added here before adoption; the conductor did not read the page.

## Michou's part
- **Which track builds it.** The design tests reached `main` with the design branch (`047e8f03ff2a`), so a change made on `main` alone would meet the design branch's copy at the next landing. Recommended: the design track builds it and it lands by `kgme merge`.
- **One free experiment, two minutes of his time:** from a terminal he opened himself, with the display on, in the main checkout: `uv run --frozen pytest -q tests/test_design_station.py`. Green there and red from the conductor means cause 3, and the fix is how the conductor starts a gate, not the tests.
- **The halt on HANDOFF-0105** is cleared by his `kgme review override --handoff HANDOFF-0105 --reason …` once a gate can go green.

## Acceptance test
1. The station suite passes three times in a row from the conductor's session, on the machine as it is.
2. With the page's frame loop slowed on purpose, the choreography checks still pass and the timing checks report `UNMEASURED`.
3. `make check` passes.

## Reversibility
The change is to one test file. Reverting the commit restores today's checks.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Not using `--skip-check` to get a verdict on 0105 tonight | 4 | 0.2 | 0.8 | no, listed |
| Stepping the clock for choreography instead of raising the frame thresholds | 3 | 0.3 | 0.9 | no, listed |
| `UNMEASURED` still fails the gate | 3 | 0.4 | 1.2 | no, listed |
| The design track builds it | 3 | 0.5 | 1.5 | yes |
| Pinning the browser left out until the cause is known | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
1. The experiment above, first thing: it decides what kind of fix this is.
2. Which track builds it.
3. Whether a run the machine could not measure should fail the gate (drafted: yes) or pass it with a warning.
