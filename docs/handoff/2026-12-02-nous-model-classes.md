---
id: HANDOFF-0107
type: handoff
created: 2026-12-02T00:30:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: []
---

# Proposal 0107: A data class per Nous model, the `diff` class, and the launcher that refuses

## Why
- **ADR-031 §6:** code holds the rule, and `nous = "none"` stays until it does.
- **A class is per provider today.** `cheap.read_model` reads `[providers][<provider>]` (`kgme/cheap.py:41-52`). No other function reads a class.
- **Only `code` is enforced.** `session.read_route` compares with `cheap.CODE` twice (`kgme/session.py:109`, `:116`). A builder whose provider is `none` passes line 109.
- **No launcher builds a diff-only input.** `run_reviewer` starts the reviewer in the tree (`kgme/review_io.py:168`), and its prompt names files to read (`kgme/review_run.py:185-187`).
- This supersedes proposal 0077 for its §1 only.

## What
1. **The shape.** `kgme.toml [providers]` gains four keys (Michou's diff):
   ```toml
   nous = "diff"               # every Nous model not listed below
   nous_tier2 = []             # exact Nous model ids that may see Tier 2
   nous_privacy_mode = ""      # the day Privacy Mode went on (ADR-031 §3)
   nous_policy = "2026-11-10"  # the policy's Last Updated date, as last read
   ```
2. **One resolver.** New `kgme/classes.py`, pure: `read_class(settings, provider, model, rows)`. For any provider but `nous` it returns `[providers][provider]`, as today. For `nous` it returns `tier2` only when all four hold, else `nous`'s own class:
   - the id is in `nous_tier2`, by exact match;
   - `nous_privacy_mode` is a date;
   - `docs/toolbox.md` has a `model` row of that name whose `for` cell holds `served by <lab> (response <date>)` and `Nous policy <date>`;
   - that policy date equals `nous_policy`.

   Rows come from `toolbox.parse_rows` (`kgme/toolbox.py:72`). The header is fixed (`kgme/toolbox.py:84-87`), so the evidence goes in a cell.
3. **The entry rule** (ADR-031 §2, §7). A model enters `nous_tier2` only after a live response whose `provider` field names its own lab. Its row records the lab and both dates. When the conductor has read a new policy, Michou changes `nous_policy`. Every row with the old date then resolves to `diff` until it is dated again. `kgme lint` reports a listed id that resolves to `diff`, as advisory.
4. **The `diff` lane.** New `kgme/diff_lane.py`:
   - `build_input(instruction, handoff_text, patch_text)`, pure: the three texts in that order and nothing else.
   - `run_diff(model, provider, handoff_id, patch_text, places, send)` finds the handoff by id with `review_io.read_handoff_path` (`kgme/review_io.py:186-198`), builds the input and calls `send(model, text)`. It takes no working directory and no path. It writes one intent and one outcome, with the input's sha256 and the model's class.
   - `send` is injected. The Nous transport is HANDOFF-0108's, so `nous_tier2` lands empty.
5. **The lane refuses,** with `ValueError` and nothing sent:
   - a model whose class is `none`;
   - a `handoff_id` that names no adopted handoff, which covers any file path;
   - an empty patch;
   - a patch whose `diff --git` lines name a path under `memory/` or `logs/` (`cheap.EXCLUDED`, `kgme/cheap.py:32`) or under `[paths] tier1_paths`.
6. **Routes that hand over a tree take `tier2` only:**
   - `cheap.read_model` (`kgme/cheap.py:41-52`) resolves through `read_class`;
   - `session.read_route` (`kgme/session.py:107-119`) refuses a builder of class `none` or `diff`, and refuses a `--model` key by its class name;
   - `cli.run_review` (`kgme/cli.py:216`) refuses before `run_cycle` when `[models] reviewer_provider` resolves below `tier2`.
7. **The known limit.** A raw model id (`--reviewer`, or a crew task's model, `kgme/session.py:191-192`) has no provider. It runs only through `claude` or `codex` (`kgme/review_io.py:137-143`). A handoff that adds a Nous route resolves its model through `read_class`.

## Tests, red first, in `tests/test_model_classes.py`
- **Unlisted:** a Nous id not in `nous_tier2` resolves to `diff`.
- **Listed, full evidence:** `tier2`.
- **Listed, no row:** `diff`.
- **Listed, the row's policy date differs:** `diff`.
- **Listed, `nous_privacy_mode` empty:** `diff`.
- **Other providers:** `anthropic` gives `tier2` and `ollama-cloud` gives `code`, unchanged.
- **Input:** `build_input` returns the three texts, byte for byte.
- **Probe:** `run_diff` with `handoff_id` set to `memory/inbox/friction-log.md` raises, and `send` is never called.
- **Vault diff:** a patch touching a note under `memory/notes/` raises, and `send` is never called.
- **`none`:** a `none` model raises.
- **Routes:** `read_route` raises for `builder_provider = "nous"` and for a `--model` key on `nous`. `run_review` returns 2 with no reviewer started for `reviewer_provider = "nous"`.
- **Live file:** with the repository's own `kgme.toml` and toolbox, no Nous id resolves above `diff`.

`tests/test_cheap.py` and `tests/test_session.py` stay green, unedited.

## Outputs
- `kgme/classes.py`, `kgme/diff_lane.py`.
- `kgme/cheap.py`, `kgme/session.py`, `kgme/cli.py`, `kgme/toolbox.py` (the advisory finding).
- `tests/test_model_classes.py`.
- One report under `docs/audit/`, taking the next free AUDIT id. It quotes the red and green runs and carries the diffs below.

## Michou's part
- Turn Privacy Mode on and date it in `docs/STATUS.md` (ADR-031 §3), before any id enters `nous_tier2`.
- After `make check` is green, apply the `kgme.toml` diff: the keys of What 1 replace lines 194-196, and the comment at lines 189-190 gains `diff`. Until then `nous = "none"` stays.
- Apply the diffs for the lines that go stale on landing:
  - `docs/STATUS.md:84` ("Nous is out") and `:77` ("needs a `nous = "diff"` schema");
  - `docs/toolbox.md:59` ("Nous Portal none");
  - `docs/charter.md:97`, the diff ADR-031 names.

## Acceptance test
1. `make check` passes.
2. Before the `kgme.toml` diff, `grep -n 'nous' kgme.toml` prints `nous = "none"`.
3. After it, `uv run --frozen pytest tests/test_model_classes.py` is green.

## Reversibility
Revert the commit, and Michou restores `nous = "none"`.

## Out of scope
- Which model is picked for a task, reviewer routing and the Nous transport: HANDOFF-0108.
- Tier 1 (ADR-031 §4).
- The Hermes profile settings.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Transport left to 0108, so `nous_tier2` lands empty | 3 | 0.4 | 1.2 | no; listed |
| `nous_privacy_mode` and `nous_policy` as keys, so code checks §3 and §7 | 3 | 0.3 | 0.9 | no; listed |
| The lane refuses a patch that touches `memory/` or `logs/` | 3 | 0.3 | 0.9 | no; listed |
| Evidence in the row's `for` cell, not a new column | 2 | 0.3 | 0.6 | no; listed |
| Flat keys in `[providers]`, not a new table | 2 | 0.3 | 0.6 | no; listed |

## Needs from Michou
- Adopt: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
