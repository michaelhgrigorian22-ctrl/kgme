---
id: HANDOFF-0127
type: handoff
created: 2026-12-13T19:33:00-08:00
from: michou
to: claude-code
tier: 2
status: abandoned
reason: "replaced by HANDOFF-0165 and HANDOFF-0168"
depends_on: [HANDOFF-0107, HANDOFF-0108]
---

# Proposal 0127: a worker lane for open-weight models (applies ADR-036)

Stands alone, after 0108 is built. It changes session, class and crew code, so it lands on Michou's approval.

## Why
- **ADR-036 §2 lets an open-weight model build, and no route lets one.** The cheap lane already gives a `code` model an export with no `memory/` and no `logs/` and brings the result home as a patch (`write_export`, `write_fix` in `kgme/cheap.py`). It takes one red command and no handoff.
- **A Nous model cannot be classed `code`.** `read_class` in `kgme/classes.py` returns `tier2` or the provider's own class.
- **The Nous transport of HANDOFF-0108 sends text and holds no tool,** so a Nous model can review and cannot build.
- **Equal ranks may review each other** (HANDOFF-0108 item 3). ADR-036 §4 wants Opus or Fable above these workers.

## What
1. **`nous_code` in `[providers]`:** exact Nous ids that take `code`, once `nous_privacy_mode` is a date. `nous_tier2` wins when both name an id. No serving-lab evidence is asked (ADR-036 §1).
2. **The lane takes a task.** `kgme session work --model <key> --handoff <id>`, and a crew task whose model resolves to `code`, run in the export. The patch comes home as today and is applied in the task's workspace. A patch naming a path outside the handoff's Outputs, or under `memory/` or `logs/`, is refused whole.
3. **Review from above.** A build by a `code` model takes only a reviewer ranked strictly above it, no rank counting as 0. A `code` model never reviews.
4. **Part B, the Nous worker.** A Hermes profile `kgme-worker` with file and terminal tools only, started by the launcher inside the export. The launcher refuses unless the profile lists the fence hook and no other toolset. Not verified: that the fence can hold a session to the export. The build measures that first, and Part B stops there if it cannot.
5. **Opening `memory/` or `logs/` for one job (ADR-036 §3) is not built.** Until a handoff adds it, closed is closed.

## Tests, red first
- A listed Nous id resolves to `code`; unlisted, or listed with no privacy date, `diff`; in both lists with evidence, `tier2`.
- ADR-036's probe: from the lane, a read under `memory/` is refused and a `kgme/` file in the export is read.
- A patch naming one path outside Outputs: nothing is applied.
- A reviewer of equal rank to a `code` builder is skipped; a list of only such routes ends exhausted.
- Part B, `hermes` stubbed: an extra toolset or a missing hook refuses, and the stub never runs.
- Every test holds with `nous_code` empty and with ids in it.

## Outputs
- `kgme/classes.py`, `kgme/cheap.py`, `kgme/session.py`, `kgme/crew.py`, `kgme/cli_parser.py`, `kgme/review_tier.py`
- `kgme/worker_lane.py` (new), `kgme/hermes_worker.py` (new, Part B)
- `tests/test_worker_lane.py` (new), `tests/test_model_classes.py`
- one report under `docs/audit/`

## Michou's part
- **Charter §7, one diff for ADR-031 and ADR-036:** the `tier2` line gains the Nous models `kgme.toml` names; the `code` line gains the open-weight models it names, on any host, never `memory/` or `logs/` unless he opens them for a job; the `diff` line becomes every other Nous model. The exact lines are on board card t_18c8cdaf.
- `kgme.toml`: `nous_code` with the ids he picks, and their ranks below Opus and Fable.
- Part B: create the profile and approve its hook.

## Acceptance test
1. `make check` passes.
2. One live task built by an open-weight model ends in a PASS whose ledger intent names an Opus or Fable reviewer.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Ollama cloud first, since its lane exists; Nous is Part B | 3 | 0.4 | 1.2 | no, listed |
| `nous_tier2` keeps 0107's serving-lab evidence, which ADR-036 §1 could drop | 4 | 0.3 | 1.2 | no, listed |
| Reviewer strictly above a `code` builder | 3 | 0.3 | 0.9 | no, listed |
