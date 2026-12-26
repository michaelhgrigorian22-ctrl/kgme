---
id: AUDIT-0462
type: report
status: final
handoff: HANDOFF-0165
author: claude-code
source: inferred
sources: ["HANDOFF-0165", "ADR-034", "kgme/worker_lane.py", "kgme/cheap.py", "tests/test_worker_lane.py", "tests/test_land_two.py"]
tier: 2
created: 2026-12-25T22:25:00-08:00
period: 2026-12-25
---

# HANDOFF-0165: cheap models write the code, from tests written first

All seven items are built. **No real cheap model has run yet; every test uses a stub.** The first real task is the conductor's.

## What the conductor ruled on 2026-12-25
- **One line outside the Outputs changed:** `tests/test_nous_route.py`, line 15. It used GLM and DeepSeek names as reviewers whose PASS lands code, which item 6 now forbids. It now holds two made-up closed names, `acme/frontier-9` and `other/frontier-8`.
- **The family list is wider than the handoff's:** also llama, mistral, mixtral, hermes, gemma, gpt-oss, nemotron and phi. A family counts only as a whole word at the start of a name part, so `openai/gpt-6.3-astra` and the Claude names are not caught.
- **Four files joined the two-PASS list** in `kgme/land.py`: `kgme/worker_lane.py`, `kgme/cheap.py`, `kgme/commands/review.py` and `kgme/crew_io.py`.

## The first real task
A strong model commits the red tests in the task's workspace. Then, from the main checkout:

`uv run --frozen kgme session work --model cheap --handoff HANDOFF-NNNN --task <task>`

`kgme.toml` needs no change for this. `uv run --frozen kgme session work --table` prints what each run took.

## How it behaves
- **Before the start,** it refuses safety code, uncommitted files, a command that names no committed test under `tests/`, and one that is already green. A folder in the Outputs that holds safety code, such as `kgme/`, counts as safety code.
- **The patch** is applied to a throwaway git index, and git lists the paths. It is refused whole for any path that is outside the Outputs, closed, safety code, or under `memory/` or `logs/`. Any symlink is refused, even inside the Outputs.
- **Green:** the patch stays staged and uncommitted. **Red:** it is taken back out, so the next try starts clean. It stays in `logs/scratch/cheap/<run>/` with its output.
- **Tries** are counted from the ledger. A run that was cut off counts. A session that could not start does not.
- **An acceptance run that changes files in the workspace** is not green.

## Limits
- **A test that asks git about its own workspace stays red there.** The sandbox hides the main checkout, and a workspace's git data lives in it. Pick a first task whose tests do not call git.
- **Follow-up, by the conductor's ruling:** `kgme crew` starts some reviews without `kgme review`, in `kgme/crew_io.py`, which this work leaves alone. An open-weight model configured there could still review, but `kgme land` would not count its PASS.
- **A name that joins a family to other letters is not caught,** such as `codellama` or `deephermes`. That is the price of whole words. `nous_reviewers` still has to list a Nous model before its PASS counts.
- **A task of the lane has no dry run;** it is refused.
- **Follow-ups from review cycle 1 (AUDIT-0468):**
  - The acceptance run in the workspace may write ignored paths such as `.venv/`, and the `.git` pointer file, unseen.
  - A file that run changes stays changed, so the next try is refused until someone cleans the workspace.
  - A session that runs past an hour reads as an ordinary red.
  - The "2 tries" refusal can name a patch that was never written.
  - `kgme/worker_lane.py` has 331 lines; its table could be its own module.

## Tests
- **Red first:** all of `tests/test_worker_lane.py`, which could not import the module, and the first 71 new cases in `tests/test_land_two.py`. The cases for the wider family list came with that list and were not seen red. The case that the trial command still takes these models was green from the start.
- **Not provable in the builder's sandbox:** `test_the_acceptance_command_runs_in_the_lanes_sandbox`, because one macOS sandbox cannot start inside another. It passed in the gate of review cycle 1.

## How to check it
`uv run --frozen pytest -q tests/test_worker_lane.py tests/test_land_two.py`

## How to remove it
Delete `kgme/worker_lane.py` and its test, the `lane` route in `kgme/session.py`, and `--table` in `kgme/commands/session.py`. Item 6 stands alone in `kgme/review.py`, `kgme/commands/review.py` and `kgme/land.py`.
