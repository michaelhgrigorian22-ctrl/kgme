---
id: HANDOFF-0148
type: handoff
created: 2026-12-25T14:05:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T17:45:26-08:00
report: docs/audit/2026-12-25-current-rules.md
depends_on: [HANDOFF-0145, HANDOFF-0147]
---

# Proposal 0148: one page of current rules, and the check that keeps it current (applies ADR-042 §1 to §4)

First of two; 0149 follows. Built after 0145 and 0147, which move the commands and add the checks folder. Replaces proposal 0109.

## Why
- **Old rulings read as live.** 14 ADRs amend an earlier record in their title. The amended ones still say `accepted`, with nothing pointing forward.
- **A ruling has no way in.** On 2026-12-25 at 13:56 Michou opened KGME to Nous. The words went to a vault note, while `kgme.toml`, the conductor's persona and its skill went on saying the opposite.
- **Slices serve history.** `kgme/atlas_slice.py` ranks every ADR and handoff that names a file, whatever its status.
- **Nobody can fix `CLAUDE.md`.** ADR-040 lets safety files land on two PASSes, but the guard refuses every builder a path in `[hooks] human_paths`.

## What
1. **The page.** One line per rule under a topic heading: key, rule, source id. Written from all accepted ADRs, the charter and the vault's rulings, the latest winning. At most 6,000 characters. The report maps every ADR decision to a key, or to "history" with the reason.
2. **`kgme rule list`**, by topic, and **`kgme rule set <key> "<rule>" --word "<quote>" --stale "<pattern>"`**. It replaces the line, stores the pattern, writes one ledger event and commits. The quote is checked as `kgme yes` checks one. A rule on providers, tiers, budgets or his own acts is refused without a quote.
3. **The stale check.** Lint refuses a stored pattern in any file an agent boots with: `CLAUDE.md`, the README, readers, skills, roles, the persona, `kgme.toml` and open handoffs. History is never searched. Each hit names the file, the line and the key.
4. **Slices skip history.** An ADR, a closed handoff or an audit enters a slice only when the task's handoff names its id.
5. **Launches carry the rules** by topic, after the constitution. A role names its topics; none named means all.
6. **The guard opens a human path** to a `loose` builder when an open handoff names that exact file under Outputs, never a folder or a glob. `memory/` stays closed. Landing still takes two PASSes.

## Tests, red first
- A replaced rule with its old wording left in a fixture skill: lint exits non-zero. The same wording in an ADR: it passes.
- A provider rule with no quote, or a quote he never sent, is refused and nothing is written.
- A slice on a file named by an amended ADR leaves it out; with the ADR's id in the handoff, it is in.
- The guard refuses `CLAUDE.md` with no handoff, with a folder in Outputs and with a closed handoff. It allows the exact path in an open one.
- A pattern that matches the rule's new wording is refused.

## Outputs
- `docs/rules.md`, `kgme/rules.py`, `kgme/rules_io.py`, `kgme/commands/rule.py`, `kgme/checks/stale_rule.py`
- `kgme/atlas_slice.py`, `kgme/atlas_read.py`, `kgme/session_read.py`, `kgme/roles_run.py`, `kgme/hooks/guard.py`, `kgme/hooks/pre_tool_guard.py`
- `tests/test_rules.py`, `tests/test_stale_rule.py`, `tests/test_guard_outputs.py`
- one report under `docs/audit/`, with the page's full text if the guard still refuses it

## Acceptance test
1. `make check` passes.
2. `kgme rule list` prints the Nous rule of 2026-12-25, and lint finds no stale wording of it.
3. Judgement, by the conductor: ten rules drawn at random match the latest ruling on their subject.

## Needs from Michou
Nothing. It lands on two PASSes, with a diff sheet.
