---
id: AUDIT-0475
type: report
status: final
handoff: HANDOFF-0168
author: claude-code
source: inferred
sources: ["HANDOFF-0168", "ADR-034", "kgme/nous_worker.py", "kgme/worker_lane.py", "kgme/cheap.py", "tests/test_nous_worker.py", "tests/test_worker_lane.py"]
tier: 2
created: 2026-12-26T00:05:00-08:00
period: 2026-12-26
---

# HANDOFF-0168: a Nous model writes the code, as text

All six items are built, rounds included. **No real Nous model has run yet; every test uses a stub.** The first real run is the conductor's.

## The first real run
1. **`kgme.toml` needs one changed line,** under `[providers]`: `nous = "code"`. It says `"none"` today, and with that the command refuses and sends nothing. The file is Michou's, so this work leaves it alone.
2. A strong model commits the red tests in the task's workspace.
3. From the main checkout, with the model's id as Nous lists it:

`uv run --frozen kgme session work --model nous:<id> --handoff HANDOFF-0167 --task rows`

## How it behaves
- **An edit** is `FILE: path`, then the old lines and the new lines between three marker lines. Prose and code fences around it are ignored. The old lines are compared as whole lines.
- **One bad edit** and none is applied; the next round says why.
- **Each round** sends the whole text again, and the filter runs on it each time: class, kept names, Tier 1 paths, and a limit of 300,000 characters.
- **A folder in the Outputs** is sent whole, except the old reports in `docs/audit/`, which would make every text too large.
- **The output of the command** is the one part that is cut: its first 4,000 and last 12,000 characters are sent, with a line that says how many were left out. Everything else is whole or refused.
- **Each send** has an intent and an outcome in the ledger, with no text of the reply. The texts and replies are in `logs/scratch/cheap/<run>/`.
- **Not a try:** a model that fails before its first answer, and a run with `tokens=0`. The red run of 2026-12-25 no longer counts. An error after the first answer does count.
- **`.git` is closed** in the export and the workspace during every acceptance run, on the Ollama route too.

## Added beyond the handoff, for safety
- The acceptance run no longer gets environment variables whose names look like secrets, since its output is sent out.
- On the Nous route that run cannot read the other workspaces, which hold `memory/`.
- **The home is closed on the Nous route** (the conductor's ruling of 2026-12-26, which closes a limit of the first version). Every acceptance run there, in the workspace too, is denied the whole home folder and `/Volumes`, by reading, listing, hard link or clone. Then only these are opened: the folder it runs in, the folder `uv python dir` names, and the uv binary. The uv cache of the run is already inside that folder, so the shared one stays closed. The parent folders give their metadata, not their lists. The closed names and `.git` are denied after that, so they still win.
- The lane refuses to start when an opened place is, holds or sits inside a denied folder, or is or holds the home. Since the home is closed, git and uv run there without the user's own settings.
- **What a text holds:** the rules, the task and its handoff, the Outputs and closed tests as they stand in the export, the output within its bound, and why the last answer was refused, within the same bound. Nothing else is added.
- A link in the export is neither read nor written, even one put there between two steps: every folder and file is opened without following links, and the open file must be the one its name still points to, with no second link (F1 of AUDIT-0477 and AUDIT-0478).

## Limits
- The acceptance run can still read what lies outside the home and `/Volumes`: the system's folders and the temporary ones, which tests need. A private file another program leaves in `/private/tmp` is readable there.
- On the Ollama route, and with `--red`, the acceptance run can still read folders such as `~/Documents`. That output is not sent by this code; those routes were left as they were.
- An acceptance command that needs a file of the home, or the user's git settings, cannot go green on the Nous route.
- `kgme land` does not know which model a lane used, so it would not stop a Nous model from reviewing code it wrote.
- A file that holds one of the three marker lines cannot be edited there.
- An Ollama session that runs past an hour still counts as a try: its result does not say whether a token was used.
- A first answer that `kgme/nous_send.py` cannot read counts as not started, because that file raises the same error for a failed call. The two-try cap does not bound such runs.
- Two files are over the 300 lines of ADR-015: `kgme/worker_lane.py` has 403 and `kgme/nous_worker.py` 392. The edit form could be its own module; no new file was in the Outputs.
- `docs/DEBT.md` is outside the Outputs. The conductor adds the first two limits and the file sizes there.

## Tests
- **Red first:** all of `tests/test_nous_worker.py`, which could not import the module; in `tests/test_worker_lane.py`, the eight cases with no token and the run of 2026-12-25; and the two-PASS list in `tests/test_land_two.py`.
- **The case of a file swapped for a link** was seen red with the no-link flag taken out: it read and wrote the file outside. The four cases of a hard link taken away before the check were red before their fix.
- **Not provable in the builder's sandbox,** because one macOS sandbox cannot start inside another: the 19 sandbox cases in `tests/test_nous_worker.py`, 11 of them for the closed home, and one in `tests/test_worker_lane.py`. The gate of the review runs them.

## How to check it
`uv run --frozen pytest -q tests/test_nous_worker.py tests/test_worker_lane.py tests/test_land_two.py`

## How to remove it
Delete `kgme/nous_worker.py` and its test, the `remote` branches in `kgme/worker_lane.py`, and the `nous:` branch in `kgme/session.py`. Items 5 and 6 stand alone.
