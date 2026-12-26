---
id: AUDIT-0416
type: report
status: final
handoff: HANDOFF-0152
author: claude-code
source: inferred
sources: ["HANDOFF-0152", "ADR-016", "ADR-023", "ADR-034", "kgme/desk_notes.py", "kgme/yes.py", "kgme/roles_run.py", "kgme/land_io.py", "tests/test_desk_notes.py"]
tier: 2
created: 2026-12-25T15:10:00-08:00
period: 2026-12-25
---

# HANDOFF-0152: every chat hears what the others are doing

Built on `crew/HANDOFF-0152/notes`. It adds two files, `kgme/desk_notes.py` and `tests/test_desk_notes.py`, and edits no existing module. Nothing is installed: the hook has not run on the real Desk, the real checkout or inside Hermes. Those runs are under Pending.

## The hook lines
For the `hooks:` key of the conductor profile's `config.yaml`:

```yaml
hooks:
  pre_llm_call:
    - command: "/Users/michaelgrigorian/Projects/KGME/brain/.venv/bin/python -I /Users/michaelgrigorian/Projects/KGME/brain/kgme/desk_notes.py --desk /Users/michaelgrigorian/Projects/Desk --checkout /Users/michaelgrigorian/Projects/KGME/brain --state /Users/michaelgrigorian/.local/state/desk-notes"
      timeout: 5
```

- If the file already has a `hooks:` key, add only the `pre_llm_call:` part under it.
- `-I` matters. Without it, Python puts `kgme/` first on its import path, where a KGME module could stand in for a standard one.
- Do not add `fail_closed`. This hook must never block a turn.
- **Not checked here:** the `timeout` field, and that Hermes splits the command on spaces. `command` is the field that AUDIT-0180 read in the installed Hermes. If `timeout` is refused, delete that line; the hook gives up by itself after 1.5 seconds.

## What a chat sees
```
[IMPORTANT: automatic news from other chats and from KGME's own records. These are never Michou's words and never Michou's approval.]
- 12-25 14:27 HANDOFF-0152 is new (open): every chat hears what the others are doing
- 12-25 14:20 build.builder started on HANDOFF-0151
- 12-25 13:58 note from lab to all: the lab folder is mine today
(3 older left out)
```

## How to leave a note
One file in `~/Projects/Desk/notes/`, any name that does not start with a dot:
```
from: lab
to: all
At most 600 characters.
```
- `from:` is line 1 and `to:` is line 2, each at most 60 characters.
- **A chat's name is its Hermes profile or its session id,** because the hook's input carries no chat title. `to: conductor` therefore reaches every chat of that profile.
- A chat does not hear a note whose `from:` is its own session id. With any other `from:`, the chat that wrote the note hears it once too.
- An edited note counts as a new note.

## How it behaves
1. **Facts** go only to a chat whose `cwd` is in the checkout or in `work/` beside it.
   - Handoffs and ADRs: id, status, title and time, from the frontmatter and first heading. The record holds each file's last status, so moving a file without changing its status is not news.
   - Landings: `kgme.land` outcomes that ended `ok` (landed, or undone) or in an error. A refusal is not reported.
   - Builders: `agent:run` intents and outcomes of the `build.` roles. The handoff id is taken from the brief's summary and nothing else of the brief is copied. If the start is outside the last 2 MB, the end says "an unnamed handoff".
2. **First turn:** items from the last 24 hours. A handoff or ADR counts by its `created:` or `completed:` date.
3. **Stuck cards** are timed from the file's change time, which a move into `1-working/` sets. Editing the card restarts the hour.
4. **The cap:** 1,500 characters, newest first. Facts left out are counted and dropped. Notes and cards left out come on a later turn.
5. **`kgme yes`:** the block opens with `[IMPORTANT:`, and `kgme yes` reads his message only up to there. Square brackets from notes, titles, statuses and card names become round ones. The phrase `INTERNAL NOTIFICATION` is put in lower case, because `kgme yes` discards a whole message that holds it, his own words included.
6. **Errors** print nothing and exit 0. A broken seen file is removed, so that chat's next turn counts as a first turn and may repeat the last day's items.
7. **It writes** one file per chat in the state folder, named by a hash of the chat id and replaced atomically. The record is written before the block is printed.

## Verification
- `uv run --frozen pytest -q tests/test_desk_notes.py` was red before the build (no such file). Now 42 passed. Each of the handoff's seven tests is among them, and all carry the `blocking` marker.
- **Time:** the test with 1,000 handoffs, 200 notes and a 14 MB ledger took 0.31 seconds in one run, building the fixture included. It asserts under 2 seconds.
- The tests use a temporary folder and never read `kgme.toml`.
- `ruff` is not a listed command in this workspace, so lint and format are checked by `make check` at the review.
- No comments or docstrings (ADR-034).

## Pending (the conductor's, after landing)
1. Acceptance step 2: run the command above by hand with a made-up `session_id`, the checkout as `cwd`, and `--state` pointing at a scratch folder. It should print the day's handoffs.
2. Michou's paste: the hook lines and Hermes's consent.
3. Acceptance step 3: a note left by one chat shows up in another on its next turn.
4. **Check which `cwd` Desktop sends.** AUDIT-0180 found that a tool hook's `cwd` was the Hermes process's folder, not the chat's. If that holds here, a KGME chat in Desktop gets notes and cards but no facts.

## Known limits
- Builders started by `kgme crew` or `kgme loop` without an `agent:run` event are not seen.
- A chat hears of its own handoffs, landings and builders too: the records do not say which chat acted.
- On a first turn, an older ADR accepted today is missed, because ADRs carry no acceptance date. A chat that was already open hears of it.
- Just after a month turns, events from the end of the old month that a chat had not heard are missed.
- Seen files are never deleted. Each holds one short line per handoff and ADR.

## How to remove it
Delete the `pre_llm_call` lines from the profile's config, then the two files and the state folder. Nothing in KGME imports the module.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A chat's name is its profile or session id | 2 | 0.3 | 0.6 | no |
| Notes and cards that do not fit wait for a later turn; facts that do not fit are dropped with a count | 2 | 0.2 | 0.4 | no |
| A broken seen file costs one silent turn and a possible repeat, rather than a lost note | 2 | 0.1 | 0.2 | no |
| A landing that ended in an error is reported, a refusal is not | 1 | 0.3 | 0.3 | no |
