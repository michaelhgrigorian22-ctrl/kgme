---
id: HANDOFF-0140
type: handoff
created: 2026-12-18T22:15:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: []
---

# Proposal 0140: the Finance Buildout brief (inventory, then the playbook, then the tree)

Drafted by the conductor from Michou's words of 12-17 and 12-18. It starts the Finance Buildout session and builds no code. His rulings are vault note 01MA6ESAXQ1PJMXK86TH5QVPPB.

## Why
- **ADR-025 names Finance as the first new department,** and the roles folder holds none.
- **What he wants:** a research cycle on one name that he supplies, about 95% automated, with his own part placed where the alpha is. It is not an idea generator, not a news tracker and not a one-shot consensus memo.
- **What exists is unsorted:** nine pitched names, 105 flat archive entries and instruction files that contradict each other (the 12-17 audit, given in session, not filed).

## Rulings on record (Michou, 12-18)
1. The archived pitches are his own work, not a firm's.
2. Public-company figures are Tier 3.
3. CapIQ through his own browser session is allowed on his word. The conductor has not read its terms. The login stays his.
4. Nous may read this research. `kgme.toml` still says `none` and ADR-036 holds it there, so this needs an ADR and his config edit. The scope the conductor proposes: Tier 3 research material only, with his contact network and this repository kept off it.

## The shape, to be corrected by the study
1. This year's 10-K against last year's, risk section first.
2. Informational branches, in parallel: management, culture, community, shareholders, customers, suppliers.
3. Product and market, with the top-down and bottom-up revenue builds.
4. Cost structure.
5. A council that turns new input into questions only he can route.
6. Scores for the qualitative findings.
7. The model and the memo.

Rules that hold the shape:
- **The tree is the pipeline:** one folder per name, one numbered folder per stage, one artifact with a fixed name per stage. A stage runs when its upstream artifacts exist.
- **Knowledge lives in files, and the agents stay thin:** one playbook per stage, written from the pitches, his notes and his readings. Changing the process is editing a file.
- **Every model assumption cites a finding or becomes a council question.**
- **The council's questions reach him as one ranked, capped list per cycle.**
- **The hub is a read of the tree,** with no state of its own: a row per name, a column per stage, the question list.

## What
1. **Inventory the finance project folder.** Each entry is classed as framework source, reference or dead. Nothing moves.
2. **Study the pitches whole.** Extract the stages he followed, their artifacts and their order. Two names are held out as eval cases, so the playbook is tested on pitches it was not written from.
3. **Take in his two legal pads and his readings.** Getting them in is his act.
4. **Bring the finance Hermes profile to a known state:** memory under its cap, a decision on its fence, its fallback chain.
5. **Then draft, each as its own proposal:** the stage playbooks, the tree, the rubric (his to write) and the hub.

Steps 1 and 2 run as read-only children on Anthropic.

## Outputs
- An inventory file and a framework file at the top of the finance project folder. The work product lives there, not in this repository.

## Acceptance test
1. Every entry of the finance project folder has a class in the inventory.
2. Each stage in the framework file cites the pitch files it was read from.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Two pitches are held out as eval cases | 3 | 0.4 | 1.2 | no, listed |
| Nous is scoped to Tier 3 research material | 4 | 0.3 | 1.2 | no, listed |

## Needs from Michou
The pads and the reading list, and his go. Strike ruling 4's scope line to open Nous wider.
