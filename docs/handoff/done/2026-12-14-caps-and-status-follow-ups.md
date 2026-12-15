---
id: HANDOFF-0130
type: handoff
created: 2026-12-14T02:14:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T20:09:15-08:00
report: docs/audit/AUDIT-0377-review-handoff-0130:build-cycle-1.md
depends_on: [HANDOFF-0121]
---

# Proposal 0130: the follow-ups the review of caps and the generated STATUS left open

Drafted by the conductor; it stands alone. Each item is an advisory of AUDIT-0358 (PASS, cycle 5) that the arbiter accepted for later, reasoned from the code at head e35d546 and not run.

## Why
- **AUDIT-0358 F4.** The lint module is 413 lines against ADR-015's about 300. HANDOFF-0121's Outputs named no caps module.
- **AUDIT-0358 F16.** The status module holds its reads and its render together. An unreadable handoff and a failed git call are skipped without a word. The path of STATUS is a literal, and the help text does not list the command.
- **AUDIT-0358 F9.** When the git call that dates the skills fails, every skill over its cap counts as created now and blocks once `since` is set, with no message.
- **AUDIT-0358 F10.** A skill is dated by the earliest commit that adds its path, renames not followed. A skill moved after `since` is dated by the move. No test pins either case.
- **AUDIT-0358 F13.** The 6,000 character bound of STATUS rests on line limits. The reviewer counts a worst case near 6,150.
- **AUDIT-0358 F15.** The cap on the waits list and the refusal of a STATUS without frontmatter have no test.
- **AUDIT-0358 F17.** The report says eight tests where there are ten.
- **Not in a finding.** A branch Michou merges with the merge script leaves no ledger line the landings list reads. Not verified: whether HANDOFF-0122's landing writes one.

## What
1. **The caps code moves to its own module.** The lint module ends under 300 lines.
2. **The status reads move to their own module;** the render stays pure. The STATUS path comes from the paths module. An unreadable handoff and a failed git call each print one line on stderr.
3. **A failed git call in a checkout is loud:** lint prints git's message and exits 2. Outside a checkout a skill still counts as created now.
4. **A moved skill keeps its first date:** the dating follows renames.
5. **Each status row is cut to a fixed width,** so the worst case is a product of constants.
6. **The landings list reads hand merges:** the ledger event of HANDOFF-0122's landing if it writes one, otherwise the merge commits on `main` whose message names a handoff.
7. **The help text lists `status` and `commit`.**

## Tests, red first
- A skill committed before `since`, moved after it, over its cap: advisory.
- The dating call patched to fail inside a checkout: exit 2 and git's message.
- One hundred open handoffs with long unit names: the output is under the reader cap the caps code gives.
- Eleven waits print ten and a count line. A STATUS without frontmatter is refused with exit 2.
- A hand merge appears in the landings.
- Every test builds its own tree, ledger and settings in a temporary folder.

## Outputs
- `kgme/lint.py`, `kgme/vault.py`, `kgme/caps.py` (new)
- `kgme/status.py`, `kgme/status_io.py` (new), `kgme/cli.py`, `kgme/cli_parser.py`
- `tests/test_caps.py`, `tests/test_status.py`
- one report under `docs/audit/`, which also corrects the test count of AUDIT-0353

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.
3. `kgme status` on `main` prints the last three hand merges.

## Reversibility
One commit per item; items 1 and 2 move code only.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A moved skill keeps its first date, so a move cannot make an old skill blocking | 2 | 0.4 | 0.8 | no, listed |
| A failed git call stops lint instead of blocking every skill or none | 2 | 0.3 | 0.6 | no, listed |
| Hand merges are read from git when the ledger has no line for them | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
Adoption after HANDOFF-0121 is merged. Strike item 4 to keep a move as a new file.
