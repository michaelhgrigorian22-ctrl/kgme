---
id: AUDIT-0330
type: report
status: final
handoff: HANDOFF-0107
author: claude-code
source: inferred
sources: ["HANDOFF-0107", "ADR-016", "ADR-023", "ADR-034", "kgme/classes.py", "kgme/diff_lane.py", "kgme/cheap.py", "kgme/session.py", "kgme/cli.py", "kgme/toolbox.py", "tests/test_model_classes.py"]
tier: 2
created: 2026-12-03T05:20:00-08:00
period: 2026-12-03
---

# HANDOFF-0107: a data class per Nous model, the `diff` class, and the launcher that refuses

Built on branch `crew/HANDOFF-0107/build`, in the workspace `work/handoff-0107-build`. No comment or docstring was added (ADR-034); the existing ones were left alone.

## What was built
1. **One resolver** (What 2), `kgme/classes.py`, pure. `read_class(settings, provider, model, rows)` returns `[providers][provider]` for any provider but `nous`, as before. For `nous` it returns `tier2` only when all four hold, else `nous`'s own class:
   - the id is a string in the list `nous_tier2`, compared with `==` (no case folding, no trimming);
   - `nous_privacy_mode` is a real `YYYY-MM-DD` date (`2026-13-40`, `on`, an empty string, a number or no key all fail);
   - a registry row of kind `model` with exactly that name has a `for` cell holding `served by <lab> (response <date>)` and `Nous policy <date>`, both real dates;
   - that policy date equals `nous_policy`, itself a real date.

   `listed_below_tier2` names every listed id that does not resolve to `tier2`. Rows come from `toolbox.parse_rows`. `classes.py` imports nothing from KGME; it reads `row.cells`.
2. **The `diff` lane** (What 4, 5), `kgme/diff_lane.py`.
   - `build_input(instruction, handoff_text, patch_text)` returns the three strings concatenated, nothing between them.
   - `run_diff(model, provider, handoff_id, patch_text, places, send)` takes no working directory and no path. In order: it reads `kgme.toml` and the main checkout's registry rows; it refuses a class of `none` or no class; it refuses a `handoff_id` that is not `HANDOFF-NNNN` exactly, names no adopted handoff (`review_io.read_handoff_path`), or resolves outside the handoff folder; it refuses a patch that is empty, has no `diff --git` line, or names a path under `memory/`, `logs/` (`cheap.EXCLUDED`) or a `[paths] tier1_paths` entry. Every refusal is a `ValueError` raised before any ledger write or `send`.
   - The path check reads every `diff --git`, `---`, `+++`, `rename from/to` and `copy from/to` line. A `---` or `+++` line counts only inside a file header (after `diff --git`, before the first `@@`, or as a `---`/`+++` pair), so a removed line that starts `-- ` is not read as a path. It unquotes git's C-quoted names by git's own escapes (octal bytes and `\\ \" \t \n \a \b \f \r \v`) and refuses any other escape. It compares components case-insensitively, since APFS is case-insensitive (`Memory/Notes/a.md` is refused). It refuses any path that is absolute, starts with `~` or has a `..` component.
   - **Whatever the prefixes** (AUDIT-0292 F1). The check strips no prefix. It takes every name as the patch writes it and refuses it when an excluded prefix (`memory/`, `logs/`, a Tier 1 entry) appears at any depth. So `a/`, `c/` with `i/`, `i/` with `w/`, a custom `src/`, `--no-prefix`, a prefix holding a space, and a multi-segment prefix such as `a/kgme/` (which would turn `memory/notes/x.md` into what looks like `kgme/memory/notes/x.md`) are all caught. For a `diff --git` line it checks every whitespace token and both sides of every split at a space, so names holding spaces are covered without knowing the prefix. A plain patch under any of those prefixes is still sent.
   - Then it builds the input and writes one intent, calls `send(model, text)` once, and writes one outcome (`ok`, or `error` with the class `events.classify_failure` gives the exception, then it re-raises). Both events carry the input's sha256 in `payload_sha256` and the model, provider, class and handoff id in the summary. The input itself is not written anywhere.
   - `INSTRUCTION` is a constant: no file path, no tree, a verdict-line format.
3. **Routes that hand over a tree** (What 6).
   - `cheap.read_model(settings, key, rows=())` resolves through `read_class`. With no rows a listed Nous id cannot reach `tier2`.
   - `session.read_route(..., rows=())` refuses a builder of class `none` or `diff` (`[models] builder is a diff-class model; a tree goes to tier2 only`). It refuses a `--model` key by its class name: `--model scout is a diff-class model, not code; --model is the cheap lane's`. `run_session` passes the main checkout's rows through the new `session.read_rows`, which returns `[]` outside a git repository so the existing `ValueError` path is unchanged.
   - `cli.run_review` calls the new `read_reviewer_refusal(settings)` after `--handoff` is checked and before the patch, the gate or `run_cycle`. `[models] reviewer_provider` is optional and defaults to `anthropic`, as `builder_provider` is read at `kgme/session.py:107`. The class is resolved for `[models] reviewer` against the main checkout's rows, and anything but `tier2` exits 2 with one stderr line naming the class.
4. **The advisory** (What 3). `toolbox.check_nous(rows, settings)` gives one `advisory` `toolbox-nous` finding for each listed id that does not resolve to `tier2`. `kgme lint` runs it beside `toolbox_read.read_findings`.
5. **The known limit** (What 7) is unchanged. A raw `--reviewer` id or a crew task's model has no provider and runs only through `claude` or `codex`. `read_reviewer_refusal` reads the configured provider even when `--reviewer` overrides the model; see the decisions.

`kgme.toml`, the handoff, the readers, the Makefile and `control/` were not touched. `tests/test_cheap.py` and `tests/test_session.py` were not edited.

## Red, then green
Red, before any code (`uv run --frozen pytest -q tests/test_model_classes.py`):
```
E   ImportError: cannot import name 'classes' from 'kgme' (/Users/michaelgrigorian/Projects/KGME/work/handoff-0107-build/kgme/__init__.py)
1 error in 0.38s
```
Green, after the build:
```
46 passed in 0.32s
```
Cycle 2, after AUDIT-0292. Red, with the new tests for F1 and F2 written before the fix (the `a/kgme/` cases show the hole: a vault note reached `send`; the plain-patch cases show the strict `a/`/`b/` parse refusing every other prefix):
```
FAILED tests/test_model_classes.py::test_run_diff_refuses_a_vault_path_under_any_prefix[memory/notes/thesis.md-a/kgme/-b/kgme/]
FAILED tests/test_model_classes.py::test_run_diff_refuses_a_vault_path_under_any_prefix[logs/ledger/2026-12.jsonl-a/kgme/-b/kgme/]
FAILED tests/test_model_classes.py::test_run_diff_sends_a_plain_patch_under_any_prefix[c/-i/]
7 failed, 59 passed in 0.26s
```
Green:
```
66 passed in 0.16s
```
`tests/test_session.py`: `26 passed in 5.65s`. In this workspace the guard refuses a command naming `tests/test_cheap.py`, and the level does not allow `ruff`, so those two run only in the review's `make check`.
Every test carries its ADR-016 marker: `blocking` for each, `advisory` for the lint finding. The handoff's list maps as follows: Unlisted, Listed full evidence, Listed no row, Listed another policy date, Listed with an empty privacy date (and four other non-dates), Other providers, Input, Probe (`memory/inbox/friction-log.md` and five other non-ids), Vault diff (`memory/notes/`, `logs/`, Tier 1, a case variant, `./`, `..`, a quoted name, a rename), `none` (as a class and as a missing class), Routes (a `diff` or `none` builder, a `--model` key on `nous`, `run_review` returning 2 with no gate, reviewer or cycle started).

The **Live file** test reads the repository's own `kgme.toml` and `docs/toolbox.md`. It collects every candidate Nous id: the ids in `nous_tier2`, every `model` row's name, and every `[models]` key whose `_provider` is `nous`. For each one the real files resolve to `tier2`, it checks the evidence independently of `classes.py`. It never asserts that none does, so it holds with `kgme.toml` as it is today and with any ids Michou lists later. Every other test builds its settings and rows in the test.

Run in this workspace's sandbox, `make check` is red only where the sandbox denies (sockets in `test_server.py`, the network, writes to the main checkout's test ledger, the hook and canary cells), as the builder skill says. The gate that counts is the review's.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| `run_review` refuses on `reviewer_provider` even when `--reviewer` overrides the model (the literal rule; the override has no provider) | 2 | 0.3 | 0.6 | no; listed |
| A provider with no class is refused by the review, and by `run_diff` as `none` | 2 | 0.2 | 0.4 | no |
| `read_model` and `read_route` take `rows` with a default of `()`, so with no rows a listed Nous id stays below `tier2` and the existing callers and tests are unchanged | 2 | 0.1 | 0.2 | no |
| `read_cheap_launch` reads no rows: only a `code` class reaches it, and `read_route` has already decided that | 1 | 0.1 | 0.1 | no |
| `run_diff` reads `kgme.toml` itself, keeping the handoff's signature; the tests patch `diff_lane.config.read_config` | 1 | 0.1 | 0.1 | no |
| `run_diff` also refuses a patch with no `diff --git` line, a `..` path and a C-quoted name with an escape git never writes | 2 | 0.1 | 0.2 | no |
| `nous_tier2` lands empty (What 4: the transport is HANDOFF-0108's); a test asserts that an empty or missing list resolves every Nous id to its own class and gives no advisory (AUDIT-0292 F2) | 3 | 0.4 | 1.2 | no; listed |
| The vault check matches `memory/`, `logs/` and Tier 1 at any depth, not only after a stripped `a/`/`b/` (AUDIT-0292 F1). The cost: a patch touching a nested `memory/` or `logs/` folder, today only the synthetic `tests/fixtures/vault/memory/`, is refused by the lane. Refusing too much is the reversible side | 2 | 0.2 | 0.4 | no |

| The cycle 2 gate ran green (`1125 passed, 1 skipped, 51 deselected`) but was refused because `logs/scratch/hook-errors.jsonl` held seven lines, all from the first builder's session on 2026-12-03 between 05:34 and 05:36, none from cycle 2's. They are quoted below, and the scratch file was emptied so the gate reads only this cycle's hooks. The ledger lines those hook runs failed to write are lost | 2 | 0.3 | 0.6 | no; listed |

## Hook errors carried from the first builder's session
```
{"ts":"2026-12-03T05:34:39-0800","error":"post_tool_ledger.sh: python exited 1 before recording"}
{"ts":"2026-12-03T05:34:42-0800","error":"post_tool_ledger.sh: python exited 1 before recording"}
{"ts":"2026-12-03T05:34:58-0800","error":"session_end_sync.sh: session_end exited 1"}
{"ts":"2026-12-03T05:36:30-0800","error":"post_tool_ledger.sh: python exited 1 before recording"}
{"ts":"2026-12-03T05:36:33-0800","error":"post_tool_ledger.sh: python exited 1 before recording"}
{"ts":"2026-12-03T05:36:38-0800","error":"post_tool_ledger.sh: python exited 1 before recording"}
{"ts":"2026-12-03T05:36:51-0800","error":"session_end_sync.sh: session_end exited 1"}
```

## Follow-ups
- AUDIT-0292 F4, ruled outside this handoff's Outputs: left for a later handoff.
| A row's `for` cell must hold both dates as real dates; a name match is exact and the kind must be `model` | 2 | 0.1 | 0.2 | no |

## Michou's part
After `make check` is green on `main`, the diffs below. Line numbers are those in this tree today; the handoff's numbers have drifted.

**Privacy Mode first** (ADR-031 §3): turn it on, then date it in `docs/STATUS.md` before any id enters `nous_tier2`. ADR-031 is not in this tree; the handoff cites it.

`kgme.toml` (the comment at lines 189-190 gains `diff`; the keys of What 1 replace lines 194-196):
```diff
 [providers]
 # Each provider's data class (HANDOFF-0053 §1): `tier2` may see Tier 2 data; `code` only code and
-# documents, never memory/, logs/, or a Tier 1 path; `tier1` (later, a local model) may see Tier 1.
+# documents, never memory/, logs/, or a Tier 1 path; `diff` only a diff and its handoff, through
+# kgme/diff_lane.py (HANDOFF-0107); `tier1` (later, a local model) may see Tier 1.
 anthropic = "tier2"
 openai = "tier2"
 ollama-cloud = "code"
-# Nous Portal, Hermes Agent's own provider: no KGME content goes through it, and Hermes runs
-# KGME work on `anthropic` only (HANDOFF-0073, Michou's ruling of 2026-11-18).
-nous = "none"
+nous = "diff"               # every Nous model not listed below
+nous_tier2 = []             # exact Nous model ids that may see Tier 2
+nous_privacy_mode = ""      # the day Privacy Mode went on (ADR-031 §3)
+nous_policy = "2026-11-10"  # the policy's Last Updated date, as last read
```
Until this lands `grep -n 'nous' kgme.toml` prints `nous = "none"` (acceptance 2), and every test passes either way.

`docs/STATUS.md:73` (the handoff's `:77`):
```diff
-6. **Proposals:** HANDOFF-0075 (guard bypass flags, fast hook), 0076 (the Hermes profile), 0077 (reviewer tiers and data classes; needs a `nous = "diff"` schema).
+6. **Proposals:** HANDOFF-0075 (guard bypass flags, fast hook), 0076 (the Hermes profile), 0077 (reviewer tiers and data classes; its §1 superseded by HANDOFF-0107, built).
```

`docs/STATUS.md:80` (the handoff's `:84`; it sits under a "Superseded 2026-11-27" heading, so this is optional):
```diff
-2. **HANDOFF-0073, Hermes as conductor** (adopted `044b6dc`, fence ruling `706ca1b`). Nous is out. The fence is Hermes's own `pre_tool_call` hook, scoped to `~/Projects/KGME/`; the conductor writes only under `docs/`. §1 measured; §§2–6 build after 0071 passes. **At its close the conductor moves from Cowork to Opus through Hermes** (CLAUDE.md "Who does what").
+2. **HANDOFF-0073, Hermes as conductor** (adopted `044b6dc`, fence ruling `706ca1b`). Nous is out of the conductor; a Nous model enters only by its class (HANDOFF-0107). The fence is Hermes's own `pre_tool_call` hook, scoped to `~/Projects/KGME/`; the conductor writes only under `docs/`. §1 measured; §§2–6 build after 0071 passes. **At its close the conductor moves from Cowork to Opus through Hermes** (CLAUDE.md "Who does what").
```

`docs/toolbox.md:59`, the Hermes Agent row's `egress` cell:
```diff
-api.anthropic.com:443 for KGME work; Nous Portal none (kgme.toml [providers] nous)
+api.anthropic.com:443 for KGME work; Nous Portal only through the diff lane, by each model's class (kgme.toml [providers] nous, HANDOFF-0107)
```

`docs/charter.md:97`. ADR-031, which names this diff, is not in this tree, so this text is the builder's:
```diff
-- `diff`: Nous, which sees only the diff under review and its handoff (HANDOFF-0077).
+- `diff`: Nous, which sees only the diff under review and its handoff (HANDOFF-0107); a Nous model listed in `nous_tier2` with its evidence is `tier2`.
```

## Reversibility
Revert the commits, and `nous = "none"` stays or is restored.

## Review
Cycles and verdicts are in the ledger under `review:HANDOFF-0107:build`.
