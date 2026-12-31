---
id: HANDOFF-0149
type: handoff
created: 2026-12-25T14:05:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: [HANDOFF-0148]
---

# Proposal 0149: one folder per agent, and a small boot for each (applies ADR-042 §5 to §7)

Second of two, after 0148, whose guard change lets a builder edit `CLAUDE.md`.

## Why
- **One agent is spread over three places:** its declaration and rubric under `roles/`, its instructions and lessons under `skills/`, its runs in scratch. On 2026-12-03 Michou asked for one organised subfolder per agent (vault note 01M8XF8XKZ8FXP8F5NTSEDM68R).
- **Boot files have outgrown their use.** `CLAUDE.md` is 13,126 bytes and goes whole to every `loose` builder. The conductor's skill is 99,642 bytes in its Hermes profile, and the repository holds a different one of 3,995.
- **Vendor guidance, read 2026-12-25:** Claude Code's memory page says longer files reduce adherence, and that contradicting instructions get picked between arbitrarily. Codex joins the files from the root down to the working folder.

## What
1. **The folder,** by department, then role:
   - `AGENTS.md`: objective, done state, steps, never-list; 4,000 characters. `CLAUDE.md` is a link to it, never a file (Michou, 2026-12-30; HANDOFF-0179).
   - `role.toml`: today's fields, plus `workers`, `rules` (topics) and `boot_limit`.
   - `rubric.md`, `lessons.md`, `evals/`.
   - `runs/<run id>/`, ignored by git: the brief, what was loaded, the output. Code is still built in worktrees.
2. **Move the five roles** (planner, builder, integrator, auditor, conductor) with `git mv`, their skills included. `roles/` goes. `skills/` keeps only what several agents share.
3. **Managers and workers.** A manager returns a task list; code refuses an agent outside its `workers`, a fourth level or a cycle, then starts each one through `kgme agent run`.
4. **`kgme agent boot <id>`** prints every file the agent loads, home-level files included, with sizes and the total, and exits 1 over `boot_limit`. Lint holds the repository's part.
5. **`AGENTS.md` at the root, at most 4,000 characters:** the non-negotiables, what counts as an instruction, the map, where the rules are. All else goes to the rules page or to one agent's folder.
6. **The conductor's folder is the source of its skill.** The profile's copy is sorted line by line: a rule, a check to build, a reference opened on demand, or dropped. The report holds the table.
7. **`kgme agent new`** writes this shape, so the next department starts from it.

## Tests, red first
- Each moved agent launches with the same tools, level and model as before.
- A session opened in an agent's folder loads the root file, then the folder's, in Claude Code and Codex. The report quotes both.
- A worker outside `workers`, a fourth level and a cycle are each refused.
- One character over `boot_limit` exits 1.
- No live file names a path under `roles/`.

## Outputs
- `agents/`, `roles/`, `skills/`, `AGENTS.md`, `README.md`, `.gitignore`
- `kgme.toml`: `[layout]` lists `agents` and drops `roles` (HANDOFF-0178)
- `kgme/roles.py`, `kgme/roles_io.py`, `kgme/roles_run.py`, `kgme/skills.py`, `kgme/coherence.py`, `kgme/atlas.py`, `kgme/atlas_read.py`, `kgme/crew_io.py`, `kgme/session_read.py`, `kgme/commands/agent.py`
- `tests/test_agent_folders.py`, `tests/test_boot.py`, `tests/roletools.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. `kgme agent boot` is within its limit for all five agents, with the before and after sizes in the report.
3. One builder task from the last week, replayed on the new boot, passes in no more review cycles than it took.

## Needs from Michou
Nothing to build it. Installing the new persona in the Hermes profile is its own step, after landing.
