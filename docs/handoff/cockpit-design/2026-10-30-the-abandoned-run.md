---
id: CDH-0034
type: handoff
created: 2026-10-30T18:10:00-07:00
from: michou
to: codex
model: gpt-6-astra
tier: 2
status: proposed
depends_on: [CDH-0033, CDH-0019]
design_track: HANDOFF-0036
---

# CDH-0034: The abandoned run

## Outcome and authority

HANDOFF-0061 §4 (Michou, 2026-10-26 09:40, his first look at the cockpit's `w` views) asked the design track for a lifecycle rule and left the rule alone on `main`; the substantive session renewed the request on 2026-10-30 at 18:02, while Michou watches the live cockpit during the first real `kgme loop` queue: **the header is pinned to "halted" by 139 Claude Code sessions from as far back as September**, blocked on a guard refusal and never closed (they predate `session:end`), and the same leftovers give "166 working · 126 waiting". This row is that rule. It is a lifecycle rule, so the station prototype decides it first; `cockpit/render.py` and the page mirror it with pinned cases on `main` after it lands (that part is not built here). It goes ahead of any further CDH-0033 work.

**The rule, in Michou's and the substantive session's words.** A run whose newest event is older than a day and that has no `session:end` is **abandoned**: drawn grey, listed after the live runs, counted apart in the header; its open intents leave the "open" count; it never sets the header's halted state.

**What does not change.** The one rule (every fact in words; the scene mirrors them); AUDIT-CDH-0011 S1 (one snapshot feeds the HUD, the chips, the pane, the wall and the screens); the quiet threshold of CDH-0013 for live runs; `runClosed()` as it stands (a `session:end` note still closes a hook session; an abandoned run is not closed, it is set aside); the chip budgets, the contrast rule, the frame budget of CDH-0033, no new dependency, no network.

## Do

1. **The rule in `lifecycle()` / `liveRuns()`** (`docs/design/cockpit-v0/station/index.html`): before any other word, a run that is not closed and whose newest event of any kind is older than 24 h at the snapshot's `now` gets `word: 'abandoned'`, no quiet qualifier. The threshold is one day exactly, measured against the replay clock (the page replays at `?at=`), so the drawn samples decide it deterministically.
2. **Set apart, everywhere the snapshot is read.** `summarize()` counts only live words and appends `· N abandoned` in the dim token when N > 0 (so the header reads "2 working · 1 waiting · 139 abandoned", never "166 working"); `worst()` ignores abandoned runs (they never colour a room amber or red); `activeHalt()` is not consulted for them, so the hull never reads HALT from an abandoned run; the pane and each room's wall screen list live rows first and abandoned rows after, grey (`c-none`), with an `abandoned · last event <date>` life line; wherever an open-intent count is shown (the pane's system block, the wall), an abandoned run's open intents are not counted. The deck draws no crew for an abandoned run (the promenade is for the living); the rooms' door signs count them apart the same way the header does.
3. **A drawn sample.** Add one abandoned run to `station/sample-events.jsonl` — a Claude Code hook session from September blocked on a guard refusal (`pre_tool_guard` refused, no `session:end`), the shape of the 139 — so the replay shows the rule: the hull stays nominal, the header carries `· 1 abandoned`, the pane lists it last in grey. The sample stays small; the boards' other drawn samples do not move.
4. **The reader.** One Decided line in `docs/readers/cockpit-design.md` stating the rule and its source (HANDOFF-0061 §4, this row); one lessons line only if a lesson was learned.
5. **The checks.** In `tests/test_design_station.py`: the sample's abandoned run is drawn `abandoned`, not `blocked`; the hull is nominal with it present; the header's live counts exclude it and the `· 1 abandoned` part is present; the pane lists it after every live run; the open-intent count excludes its intents; a run one second under the day is still live with its usual word. The same facts through the composited contrast sweep for the new grey rows (≥ 4.5 as painted).

## Judgement calls, scored (ADR-023)

- The deck draws no crew for abandoned runs; they live in words only — stakes 2 × edge 0.3 = 0.6, decided here, listed for the approval screen. The alternative (a dimmed sprite seated apart) adds clutter for runs nobody is waiting on.
- `· N abandoned` in the header rather than a separate line — 1 × 0.2 = 0.2, decided here.
- Anything that would change the 24 h threshold or the `session:end` condition is Michou's and the substantive session's; raise it, do not decide it.

## Verify

- The standing station checks (CDH-0033 D) plus the new tests; 0 blocking lint; the chips 0 overlaps at the three sizes; the composited sweep over the pane with the grey rows showing.
- Before/after captures of the header, the pane and one room's screen at 1440 × 900 and 400 × 700 with the sample's abandoned run present.
- Safari through `safaridriver` for the pane and the screen rows (CDH-0030's method) — a served page, so attended (server: yes).

Report, close out and commit as for CDH-0023 (by pathspec: the station, the sample, the test, the reader line, the report, the README row). Then stop for Cowork's native pass.

## Outputs

- `docs/design/cockpit-v0/station/index.html`, `docs/design/cockpit-v0/station/sample-events.jsonl`.
- `tests/test_design_station.py` (the abandoned cases).
- `docs/readers/cockpit-design.md` (the Decided line).
- `docs/audit/cockpit-design/cdh-0034-implementation.md`: the report, with every delivered file's SHA-256, every check and every score.

## Acceptance

- With the sample's September run present the hull reads nominal, the header's live counts are the live runs only with `· 1 abandoned` set apart, the pane and the screens list it last in grey, and no open intent of it is counted.
- A run one second under the day keeps its live word.
- The tests keep it, and `render.py` can mirror it from the written rule alone.
