---
id: HANDOFF-0176
type: handoff
created: 2026-12-28T21:45:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-28T22:54:43-07:00
report: docs/audit/2026-12-28-two-real-jobs.md
depends_on: []
---

# Proposal 0176: two small real jobs through the lab

Item 4 of HANDOFF-0171. It answers what practice tasks cannot: does the lab's engine finish real KGME work, and at what cost? Michou's choice in HANDOFF-0151 waits for it.

## Why
208 live lab builds ran on practice repositories. None ran on KGME itself, whose files are larger, whose tests are many and whose full check takes minutes. Both jobs below are real faults, small, and touch no safety file.

## The two jobs
1. **The scheduled jobs take today from the Mac's clock** (AUDIT-0494 F3). `jobs/daily/run.py` and `jobs/brief/run.py` still default to the machine's zone, which HANDOFF-0175 fixed for the commands. Both use `brief_read.read_today`. The test runs each entry point in Denver, Tokyo and Los Angeles, at an instant when their days differ.
2. **A test reads another run's note** (AUDIT-0472 F3). `tests/policy/test_agents_sessions.py` takes the last session note of a ledger that every run shares, so a second run can turn it red. It picks the note by its own run id. A second note, written later by another run, must not change the result.

## How
1. The conductor clones `main` into a scratch folder with no remote and runs each job there with the lab at 03e739a: `run`, `check`, `land`, with Claude as builder. The lab lands in the clone only.
2. One KGME builder copies the landed files into this handoff's workspace. It changes nothing; the report gives the sha256 of each file in both places.
3. KGME's own review and landing decide, as for any change.
4. **The report's table,** per job: minutes, dollars, review cycles, what KGME's review then found that the lab's had missed, and every place where the lab needed help to run on this repository.

A job the lab cannot finish in three cycles is a result. The report says why, and a KGME builder builds that job.

## Outputs
- `jobs/daily/run.py`, `jobs/brief/run.py`, `tests/test_job_day.py`
- `tests/policy/test_agents_sessions.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The report holds the table for both jobs.
3. Judgement, by Michou, with the table before him: move to the lab, take parts of it, or drop it.

## Needs from Michou
Nothing to run it. His choice comes after.
