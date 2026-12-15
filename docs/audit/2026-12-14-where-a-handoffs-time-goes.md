---
id: AUDIT-0384
type: report
status: final
handoff: HANDOFF-0136
author: claude-code
source: inferred
sources: ["logs/ledger/2026-12.jsonl", "HANDOFF-0136", "HANDOFF-0122", "HANDOFF-0125", "HANDOFF-0133", "HANDOFF-0134", "ADR-037", "kgme.toml", "Makefile"]
tier: 2
created: 2026-12-14T22:45:00-08:00
period: 2026-12-14
---

# Where a handoff's time goes: the builds of 12-13 and 12-14, measured

Written by the conductor on board card t_b46666bf, read-only, for proposal HANDOFF-0136. Every figure is in minutes unless it says otherwise and is read from three records: the December ledger (L = its line number), the main checkout's reflog (R = its line number), and the board's database for cards and runs (the ledger holds neither). Read at 22:30 on 12-14.

## The table

| unit | open to first builder | builder, sessions | cycles, BLOCK | gates, minutes | reviewer | per cycle | last PASS to main | waits on Michou | queued behind | board |
|---|---|---|---|---|---|---|---|---|---|---|
| 0102 | adopted 11-29, outside the window | 49.6, 2 | 4, 2 | 5, 34.2 | 9.4 | 10.9 | 334.4 | 719.4 merge, 12.5 close | nothing | 1 blocked run |
| 0125 | 199.7 | 59.9, 2 | 3, 1 | 5, 32.5 | 7.1 | 13.2 | 512.1 | 502.0 merge | the one-lane rule | 3 blocked runs |
| 0121 | 315.6 | 72.5, 3 | 5, 3 | 8, 43.4 | 10.6 | 10.8 | 440.8 | 435.7 merge, 169.3 close | 0102, 5.3 h, the CLI files | 1 blocked run |
| 0122 | 405.2 | 199.4, 4 | 8, 4 | 10, 85.9 | 19.9 | 13.2 | 234.5 | 224.6 merge | 0102 and 0121, 6.8 h, the CLI files | 2 blocked runs, 1 exit 130 |
| 0130 | 1.9 | 25.2, 1 | 1, 0 | 1, 11.1 | 2.8 | 13.9 | 18.4 | 33.6 trim line | nothing | none |
| 0119 labels | not read | 36.4, 3 | 3, 0 | 3, 26.1 | 4.9 | 10.3 | 61.9 | 1,290.9 label answers | nothing | none |
| 0129 | 102.1 | 50.0, 1 | 3, 2 | 3, 37.7 | 5.7 | 14.5 | not landed | 0 | 0119 labels, 1.7 h, the eval fixture | 1 exit 130 |
| reports of 0104, 0116, 0117 | not read | 61.6, 4 | 6, 2 | 7, 48.5 | 7.1 | 9.3 | 1,069.0 | 1,048.0 merge | the one-lane rule | none |
| 0079 renumber | not read | 9.3, 1 | 1, 0 | 1, 7.9 | 0.8 | 8.8 | 604.1 | 600.5 merge | the one-lane rule | none |
| **total** | **1,024.5 over five** | **564.0, 21** | **34, 14** | **43, 327.2** | **68.4** | **11.6** | **3,275.2 over eight** | **5,036.5** | **13.7 h over three** | **17 blocked runs, 2 exit 130** |

HANDOFF-0128 and 0133 were opened at 22:18 and were in their first builder when read (L7015, L7094), so they have no row.

## How each column is read

- **Open to first builder.** The adoption commit in the reflog (R165 for 0121 and 0122 at 19:40:28, R168 for 0125 at 20:16:37, R79 for 0102) or the `handoff:open` outcome (L6439 for 0130, L6449 for 0129), to the first `kgme.agent` intent of the unit. The follow-up units have no open event.
- **Builder.** Each `agent build.builder` intent to its outcome: 0102 L4171 to L4285 and L4286 to L4439 (two launches before them failed in seconds, L4166 and L4170); 0119 labels L4508 to L4552, L6453 to L6712, L6719 to L6777; reports L4643 to L4693, L4694 to L4733, L4734 to L4781, L4782 to L4806; 0125 L4807 to L5052, L5053 to L5204; 0121 L5206 to L5322 (exit 143), L5323 to L5422, L5423 to L5588; 0122 L5589 to L5855, L5856 to L5978, L5985 to L6138, L6140 to L6374; 0079 L6379 to L6409; 0130 L6467 to L6767; 0129 L6810 to L6996.
- **Cycles and reviewer.** Each `kgme.review` intent to its outcome, 34 pairs between L4314 and L6977. Twenty ended PASS and fourteen BLOCK. The mean reviewer call is 2.0 minutes.
- **Gates.** The ledger records only the end of a gate (the `gate:` note). The start is the builder's Bash intent on the line before it, which is the review command; that pairing is an inference from adjacency. Pairs: 0102 L4312, L4363, L4370, L4415, L5954 to the note that follows each; 0119 labels L4538 to L4539, L6533 to L6670, L6735 to L6768; reports L4668, L4683, L4718, L4723, L4752, L4765, L4794; 0125 L4956, L5001, L5016, L5159, L5172; 0121 L5266, L5273, L5294, L5303 to L5306, L5385, L5402, L5541, L5568; 0122 L5715, L5790, L5835, L6079, L6118, L6287, L6296, L6303, L6350 to L6352; 0079 L6393; 0130 L6694 to L6736; 0129 L6896, L6933, L6966 to L6970.
- **Per cycle** is gate minutes plus reviewer minutes over cycles.
- **Last PASS to main.** The unit's last PASS outcome to the fast-forward in the reflog (R201, R207, R211, R215, R217) or to the land note (L6779, L6798).
- **Waits on Michou.** The creation time of the board card that asked for his act, to the act in the reflog. A night is inside the six merge waits.
- **Queued behind.** The whole wait from the open to the first builder, for a unit built on another unit's branch or held for its landing. The shared files are `kgme/cli.py` and `kgme/cli_parser.py` (the Outputs of 0102, 0121 and 0122) and the eval fixture (the 0129 card's first start condition). For 0121 and 0122 the one-lane rule held in the same hours, so the record does not separate the two causes.
- **Board.** Runs 7 to 58 of the board's run table. A blocked run is one that ended blocked; fifteen of the seventeen were started again.

## Not read

- The start of one gate: 0122's fourth (L5979) follows no builder line, so it was started outside a builder session.
- The check inside the hand merge of the three reports (R217 holds only the merge commit).
- When Michou answered the label card; the wait runs to the start of the run that read his answer.
- Why two gates ran long: 0122's ninth took 30.0 minutes (L6303 to L6304) and 0129's third 16.8 (L6966 to L6970). Each spans one of the two exit-130 crashes of a board worker (runs 33 and 53). The cause is not in any record read.
- Where the time goes inside `make check`. Nothing records a step's or a test's duration.

## The three largest costs

1. **A PASS that waits for a pasted merge line: 3,195 minutes over six units** (0102, 0125, 0121, 0122, the reports, the renumbering), from 234.5 to 1,069.0 each. Every one was a hand merge made before `kgme land` was on `main` (R211, 10:15 on 12-14). The two landings after it took 18.4 minutes (0130) and 61.9 (0119 labels), and 33.6 of the second were red lint on `main`. The label answers add 1,290.9.
2. **The queue from the open to the first builder: 1,024.5 minutes over five handoffs.** All night on 12-13 one builder ran at a time (no two builder spans overlap between L4171 and L6409), under the one-lane rule that HANDOFF-0125 lifted when it landed at 09:11 on 12-14. 0121 and 0122 would have queued without that rule: they were built on 0102's branch because all three edit the two CLI files (the gate tree c097e640 appears under both 0102 and 0122, L5955 and L5979). Eighteen handoff files in the folders name one of the two CLI files in their Outputs, six of them still to build (0123, 0126, 0108, 0127, 0131, 0135). `[crew] parallel` is 1 (his key, `kgme.toml` line 139).
3. **`make check`: 387.8 minutes.** The 42 review gates read took 327.2 minutes, 58 percent of the 564.0 minutes builders ran; reviewers took 12 percent and the builders' own work about 30. Eight gates went red in under a second. The 34 full runs average 9.6 minutes, 8.8 without the two long ones. One full run in 34 was red (0125's fourth, 9 failing, L5160). Six landing checks add 60.6 minutes (R199 to R201, R205 to R207, R209 to R211, R213 to R215, L6778 to L6779, L6797 to L6798), and each repeats the suite on a branch whose last gate was green. Eight gates, 56.4 minutes, were paid by four units whose whole diff was one file in the audit folder (the three reports and the renumbering). With two builders side by side on 12-14 the gates took 9.3, 11.1 and 8.7 minutes. A comment in `kgme/merge_rules.py` still says the check takes a minute and a half.

## Smaller costs

- **Between builders:** 158.6 minutes over the sixteen handovers of the night of 12-13, 9.9 each. From the PASS to the land command it was 8.1 minutes for 0130 and 4.2 for 0129.
- **Red lint on `main`:** 33.6 minutes (R242 at 20:28:57 to R246 at 21:02:33). In that span land refused once (L6792) and `kgme commit` twice (L6790, L6794). HANDOFF-0133 and 0134 are open for it.
- **Board runs that ended blocked:** 253.8 minutes of worker time in seventeen runs. Three cards blocked more than once: the adoption card of 0123, 0125 and 0126 (three), the 0123 crew card (four, the last three on battery power, one of those on red lint as well), the close card of 0122 (two).
- **A red landing check:** 0129's land ran 11.1 minutes and ended red at 22:29:59 (L7013 to L7125) with two builders in flight. The cause is not read.

## What the numbers say about the target

HANDOFF-0130 is the cleanest case: 45.2 minutes from the open to `main`, of which 21.4 were two runs of the same suite, 8.1 the wait for the land command, 11.3 the builder's own work. "Almost 150% quicker" is 18 minutes for that handoff. A four-minute suite brings it to about 32 and a land command with no wait to about 24. The rest has to come from width, which only pays once the gate is short and the CLI files stop forcing a sequence.
