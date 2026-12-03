---
id: ADR-033
type: decision
status: accepted
created: 2026-12-02T20:30:00-08:00
author: claude-code
source: stated
sources: ["ADR-017", "HANDOFF-0055", "HANDOFF-0112", "memory/inbox/friction-log.md (2026-12-02 20:06 and 20:18)", "logs/ledger/2026-12.jsonl"]
tier: 2
supersedes: null
---

# ADR-033: The v0 cockpit and its design are retired, the design track closes, and what replaces the cockpit is decided separately (amends ADR-017)

*Drafted by the conductor from Michou's words of 2026-12-02. It retires work he approved and takes suites out of the gate, so it needs his acceptance and his commit.*

## Context
Michou, 2026-12-02:
- "the cockpit is unusable in its current state and lowk does not work"
- "it starts but its just useless and convoluted as things are. it doesnt really accomplish its initial purpose of making tracking activity easier and making intervention and planning more streamlined for loop cretaion"
- "i think the design itself should be up for replacement."

The facts this rests on:
- **The design track is a branch with its own lanes** (`kgme.toml [tracks.design]`): the drawings under `docs/design/`, its own handoffs and audits (`CDH-NNNN`), its readers, and four test suites, `tests/test_design_*.py`. It produced ten boards, a cast of characters and the station page. The station replays 40 sample events; it does not read the live ledger.
- **Nothing in the build queue builds from it.** The app in `cockpit/` was last changed on 2026-10-26.
- **Its suites run in every gate of every handoff.** The station suite alone is 416.80 s of a `make check` of about 12 minutes.
- **They fail on changes that cannot reach them.** The ledger for 2026-12-01 and 12-02 holds nine red gates and one red merge trial on diffs that touch no design file. Seven of the nine were started from the conductor's session, and seven of its seven were red. Eight of the nine gates and the trial are known to have failed in the station suite; the ninth (14:16 on 12-02, one failing test) was not read. The last, at 20:06 on 2026-12-02, ran at a full 60 frames a second from Michou's terminal and failed one comparison by 0.03 ms (phone GPU P95 2.418 ms against a paired baseline of 2.387 ms).

## Decision
1. **The v0 cockpit and its design are retired as the way to a cockpit.** `cockpit/` and `docs/design/cockpit-v0/` stay in the repository as the record until a later handoff archives them. This ADR deletes nothing.
2. **The design track closes.** No new `CDH` handoff is adopted, and `kgme merge design` refuses with one line naming this ADR. The `design` branch and its worktree stay until the same later handoff.
3. **The design suites leave `make check`.** They guard a drawing nothing is built from. They stay runnable by hand as `make check-design` until they are archived with it.
4. **The purpose stands.** Michou's words above are the measure of any replacement: tracking activity is easier, and intervening and planning a loop are more direct. ADR-017's principle also stands: the files are the system, the app is a window, and it holds no state the ledger does not.
5. **What replaces the cockpit is not decided here.** Before anything is drawn or built, a one-page statement of the need is written from real sessions: what Michou tried to find out or do, and what it took. ADR-017 gave the cockpit four jobs. Where each stands today:
   - **Launch:** done by `kgme loop` and `kgme crew`, dispatched by the conductor (ADR-032).
   - **Ingest:** done; every event reaches the ledger.
   - **Gate:** done by `kgme approve` and the conductor's rulings.
   - **Render:** not done. On 2026-12-02 Michou asked the conductor for status four times and once took a running check for a stuck one.

## Alternatives considered
- **Freeze the design as the spec for a later build** (the conductor's first recommendation). Rejected by Michou: the design itself is up for replacement.
- **Repair the flaky checks** (proposal 0112: step the page's clock, add a margin). It spends builder time on tests of a retired drawing.
- **Leave the suites in the integration gate only** (HANDOFF-0113). Every crew would still end on a check that fails by chance.

## Consequences
- Proposal 0112 and HANDOFF-0113 are superseded by the handoff that applies this ADR (proposal 0117).
- A `make check` falls from about 12 minutes to about 5, to be measured.
- The copies of the vendored three.js that HANDOFF-0104 and HANDOFF-0105 put into workspaces and trials have no reader in the gate. They stay until the archive handoff.
- HANDOFF-0105's remaining acceptance step asks that no review gate is red on `tests/test_design_*`. Once no gate runs those suites, Michou decides whether that closes it.
- The open design handoffs (`CDH-0019`, and `CDH-0034`, proposed) are his to archive.
- `CLAUDE.md`'s repository map, the charter and the Phase 1 plan name the cockpit and the design worktree. Those edits are his, listed in the archive handoff.
- Whether gates started from the conductor's session pass again is tested by the applying handoff. All seven of its red gates were in the station suite.
