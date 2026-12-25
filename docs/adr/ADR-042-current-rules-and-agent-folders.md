---
id: ADR-042
type: decision
status: proposed
created: 2026-12-25T14:05:00-08:00
author: claude-code
source: stated
sources: ["memory/inbox/friction-log.md (2026-12-25 14:01)", "01M8XF8XKZ8FXP8F5NTSEDM68R", "ADR-025", "ADR-032", "ADR-040", "ADR-041"]
tier: 2
supersedes: null
---

# ADR-042: Agents read the current rules, never the history, and an agent is one folder (amends ADR-011, ADR-014 and ADR-025 §2)

## Context
Michou, 2026-12-25 (friction log): an agent answered him from a November ruling. Measured that day: 14 ADRs amend an earlier record, and no amended ADR says so. The constitution still described adoption and merging as they were before ADR-037 and ADR-040. The conductor's skill was 99,642 bytes against a cap of 4,000 characters.

## Decision
1. **One page holds the rules in force.** Each rule is one line: a key, the rule in the present tense, its source. A new ruling replaces the line.
2. **ADRs, closed handoffs and audits are history.** No launch carries them and no atlas slice lists them, unless the task's handoff names one.
3. **Other files cite a rule by its key and never restate it.** A replaced rule leaves behind a pattern of its old wording, and lint refuses that pattern in any file an agent boots with.
4. **His ruling in chat takes effect by one command,** which replaces the line and records his words. No ADR is needed first.
5. **An agent is one folder,** by department and role. It holds its instructions, its declaration, its rubric, its lessons, its evals and a run space that git ignores.
6. **A manager's folder names the agents it may start.** The manager returns a task list, and code starts the workers. ADR-025 §3 and §5 stand: a folder grants no power, and there are three levels at most.
7. **Every agent has a boot budget that code measures.** The constitution keeps the boundary, the map and a pointer to the rules, in 4,000 characters.

## Alternatives considered
- **Mark each old ADR as amended.** Agents would still load the old text and have to work out what is left of it.
- **Delete the old ADRs.** The reasons would go too, and settled questions would reopen.
- **Rely on each harness's nested instruction files alone.** They load differently in Claude Code, Codex and Hermes, and a `loose` launch loads none. The launcher carries the folder's file, and the nesting is a convenience.
- **Every project on the machine in one tree.** ADR-006 keeps projects apart. Strike this line if "one main project folder" meant all of them.

## Consequences
`CLAUDE.md`, the charter's reading order and the role registry change. HANDOFF-0148 builds §1 to §4, and HANDOFF-0149 builds §5 to §7.

## How to check it
Once built: replace a rule on a fixture, leave its old wording in a skill, and lint exits non-zero naming the file. The boot command prints each file an agent loads, with its size, and exits non-zero over budget.
