---
id: HANDOFF-0160
type: handoff
created: 2026-12-25T19:03:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T19:35:47-08:00
report: docs/audit/2026-12-25-rules-page-in-place.md
depends_on: [HANDOFF-0148]
---

# Proposal 0160: put the rules page in place

## Why
HANDOFF-0148 landed the code, but `docs/rules.md` does not exist, so no launch carries a rule. The guard now opens one exact path to a loose builder whose open handoff names it. The launcher still carries the main checkout's deny list, where `Edit(/docs/*.md)` refuses that path. The conductor's fence refuses it too, and stays as it is.

## What
**Part 1, the launcher and the review findings (AUDIT-0438, AUDIT-0441).**
1. **`carry_policy` leaves room for the opened path.** When this run's Outputs name a human path, and the guard's own rule would open it, the one deny line that covers it is not carried. Every other file that line covers today is denied by its own line instead. With no such Output, the settings are byte for byte what they are now. `memory/` never opens.
2. **More rules need his quote:** topics `land` and `review`, and the words publish, submit and sign in their forms.
3. **A stale pattern with a quantifier or a character class touching a space is refused,** since it silently stops matching.
4. **A committed page that does not parse is not carried.** The launch records `rules_error`, as for a missing page.
5. **`rules` is a known optional field of a role.**

**Part 2, the page, after part 1 is on `main`.** Copy the text in `docs/audit/2026-12-25-current-rules.md` to `docs/rules.md`, with these two lines in place of the old ones:

```
- `his.alerts` One send needs no yes: an alert to Instinct's fixed address when an agent is stuck on his act, once per problem, with no daily limit. (ADR-043, ADR-044)
- `data.nous` Nous is open for building and reviews, with code and documents only, never `memory/` or `logs/`. (01MAQKRN1XRJXVCN75M8ZPP4CA, 2026-12-25)
```

His words for them, 2026-12-25: "don't worry about the 3 times a day limit do it as many times as necessary lol" and "nous is now clear, you can use nous sourced reviewers. i recommend putting down code with deepseek or glm models."

## Tests, red first
- Outputs with `docs/rules.md`: that path is not denied, and `docs/charter.md`, `docs/STATUS.md` and `CLAUDE.md` still are.
- Outputs without a human path: the settings do not change.
- A note under `memory/notes/` in Outputs stays denied, in any spelling.
- `land.green` and a rule that says "publish" need a quote.
- `work ?on` is refused as a pattern. A broken page is not carried.

## Outputs
- `kgme/session_logic.py`, `kgme/session.py`
- `kgme/rules.py`, `kgme/rules_io.py`, `kgme/checks/stale_rule.py`, `kgme/roles.py`
- `tests/test_rules_in_place.py`, `tests/test_rules.py`, `tests/test_stale_rule.py`
- `docs/rules.md` (part 2)
- one report under `docs/audit/`

## Not here
The stale check inside `kgme lint` waits until the old Nous wording is gone from `kgme.toml` and the conductor's files. `tight`, `work`, planner and Codex sessions get the page in a later handoff.

## Acceptance test
1. `make check` passes.
2. `kgme rule list` prints 51 rules on `main`, with the two lines above.
3. The next builder launch carries the page. (judge: conductor, from the ledger)

## Needs from Michou
Nothing. It touches the launcher, so it lands on two PASSes.
