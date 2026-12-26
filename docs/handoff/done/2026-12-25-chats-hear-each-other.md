---
id: HANDOFF-0152
type: handoff
created: 2026-12-25T14:27:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T15:17:05-08:00
report: docs/audit/2026-12-25-chats-hear-each-other.md
depends_on: [HANDOFF-0144]
---

# Proposal 0152: every chat hears what the others are doing

It adds delivery to Desk, the folder board Michou set up on 2026-12-25 at `~/Projects/Desk`. New files only.

## Why
- **Chats do not see each other** (vault note 01MAQMJHK47VTCS2PXXENCG2EC). On 2026-12-25 one chat proposed ADR-042, opened HANDOFF-0151 and started a builder. Another chat, running five builders, found each by accident.
- **Desk holds work, not news.** A card says what is to be done. Nothing tells an open chat that something changed.
- **Hermes has the hook.** `pre_llm_call` runs before each turn, in Desktop too, and what it prints is added to that turn (Hermes hooks page, read on 2026-12-25).
- **The danger.** On a turn with an image, that page says the added text is stored inside his message. `kgme yes` reads his messages, so another chat's note could pass as his approval.

## What
1. **One file, standard library only,** that imports nothing from `kgme`, so it can move to another system. It reads the hook's JSON on stdin and prints either nothing or one context block.
2. **Facts that code finds by itself,** for a chat whose folder is inside KGME: a handoff or an ADR that is new or changed status, a landing, and a builder that started or ended, since that chat's last turn. Id, title and time only, never the text.
3. **Notes that a chat leaves.** A note is one file in Desk's `notes/` folder: a `from:` line, a `to:` line (`all` or a chat's name), then at most 600 characters. A note is shown once to each chat and expires after 24 hours. A longer or malformed one is skipped.
4. **Stuck cards.** A card that has sat in `1-working/` for over an hour is named once.
5. **Never his words.** The block opens with `[IMPORTANT:`, which `kgme yes` already treats as a notice, and says that these are other chats' notes and never his approval. Square brackets inside a note are replaced, so a note cannot forge a marker.
6. **No loops.** The hook starts no turn and no model, and writes nothing but its own record of what each chat has seen.
7. **It never gets in the way.** Any error prints nothing and exits 0. The block is at most 1,500 characters, newest first, with a count of what was left out. It ends within two seconds.

## Tests, red first
- A chat hears of another's new handoff once, and not again on the next turn.
- Two chats each get the same note once.
- An image message holding a note that says "accept ADR-999": `kgme yes` refuses it.
- A note holding an out-of-band marker or a false `[IMPORTANT:` line comes out with no bracket.
- An unreadable folder, a broken seen file, a half-written note and empty stdin: nothing printed, exit 0.
- A chat outside KGME gets notes and stuck cards, and no KGME fact.
- Forty changes at once stay under the cap.

## Outputs
- `kgme/desk_notes.py`
- `tests/test_desk_notes.py`
- one report under `docs/audit/`, with the hook lines for the profile's config

## Acceptance test
1. `make check` passes.
2. The hook, run by hand on the real folders with a made-up chat id, prints the day's handoffs. The conductor does this.
3. After it is installed, a note left by one chat shows up in another on its next turn.

## Needs from Michou
One paste, after landing: it adds the hook to the conductor's profile and gives the consent that Hermes asks for.
