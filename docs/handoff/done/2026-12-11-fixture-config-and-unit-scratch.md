---
id: HANDOFF-0125
type: handoff
created: 2026-12-11T16:24:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T00:39:44-08:00
report: docs/audit/2026-12-13-fixture-config.md
depends_on: [HANDOFF-0110]
---

# Proposal 0125: tests stop reading his live config, and two reviews can run at once

Stands alone. Built from `main` after the five waiting branches have landed, and before 0122, whose landings run the check against his working tree.

## Why
- **A value Michou set has turned his merge check red twice.** On 2026-12-03 the `closed` key failed 31 tests of `tests/test_merge.py`. On 2026-12-04 his reviewer id failed one test of `tests/test_smoke.py`. Each fix was built within the hour and has waited seven days for a merge.
- **It is a class, not two tests.** 40 calls in 36 files under `tests/` read `kgme.toml` with no path, 22 of them at import as a module constant.
- **The rule is prose today:** a paragraph of the conductor's skill and a sentence in each brief. ADR-035 §7 would make it a check.
- **Two reviews cannot run side by side.** Every cycle writes the same three scratch files in the main checkout, whatever its unit (`kgme/review_run.py`, lines 172 and 201 to 203). On 2026-12-03 a 26-minute fix waited about two hours behind a crew. HANDOFF-0110 already locks the audit counter.

## What
Part A, the config.
1. **Tests read a fixture.** Under pytest a read with no path returns a tracked copy of the config kept with the fixtures. One hook in `tests/conftest.py` swaps the path function before collection. `kgme/config.py` gains no switch a session could use.
2. **One module reads his file.** It asserts relations only: the same tables and keys as the fixture, each value of the fixture's type, the reader's Models table equal to `[models]`, the settings rules covering every live human path.
3. **The builder classes each of the 40 reads first.** A relation between his file and another live file moves into that module. The rest stay as they are.
4. **A scan holds it.** One test fails when a test file outside that module reaches the real file. Not verified: how the 56 mentions of the file's name in 30 test files divide between fixtures and real reads, or which tests start `kgme` as a child in the real checkout.

Part B, the reviews.
5. **The three scratch files carry their unit's name,** the colon of a crew unit replaced. Every reader of the old names changes in the same diff; the builder searches `kgme/` and `skills/` first.
6. Not verified: that nothing else is shared between two cycles. The test below is the proof.

## Tests, red first
- A no-path read inside a test equals the fixture.
- The live module fails on a copy of his file with one key removed, and on one with a value of another type. It passes on a copy with the reviewer id changed and `closed` set.
- The scan fails on a planted test that opens the real file.
- Two cycles of two units started together on a fixture give the patch, hash and audit each gives alone.

## Outputs
- `tests/conftest.py`, `tests/fixtures/kgme.toml`, `tests/test_live_config.py`, `tests/test_config_scan.py`, `tests/test_smoke.py`, `tests/test_merge.py`
- `kgme/review_run.py`, `kgme/review_io.py`, `tests/test_review_run.py`, `tests/test_review_parallel.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. In a scratch clone with the reviewer id changed and `closed` set in `kgme.toml`, `make check` passes. With one key deleted, it fails and names the key.
3. Two builders in two workspaces review in the same minute, and each audit names its own diff hash.

## Reversibility
Revert the commit.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Tests see a fixture; a wrong live value is caught only by the one live module | 3 | 0.3 | 0.9 | no; listed |
| Both parts in one handoff, split into tasks by the planner | 2 | 0.3 | 0.6 | no; listed |
| The fixture is today's committed config, copied once | 2 | 0.2 | 0.4 | no |
