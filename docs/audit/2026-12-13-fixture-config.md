---
id: AUDIT-0349
type: report
status: final
handoff: HANDOFF-0125
author: claude-code
source: inferred
sources: ["HANDOFF-0125", "AUDIT-0351", "tests/conftest.py", "tests/fixtures/config.toml", "tests/test_live_config.py", "tests/test_config_scan.py", "kgme/review_run.py", "kgme/review_io.py", "tests/test_review_parallel.py"]
tier: 2
created: 2026-12-13T23:45:53-08:00
period: 2026-12-13
---

# HANDOFF-0125 Part A: tests read a fixture, one module reads his file

## What was built
- **The fixture.** `tests/fixtures/config.toml` is a byte-for-byte copy of the committed `kgme.toml` at `b612c9b`, copied once.
- **The swap.** `tests/conftest.py` has a `pytest_configure` hook that replaces `kgme.config.config_path` with a function returning the fixture, before collection. Every no-path `read_config()` and `config_path()` inside the pytest process returns the fixture. `kgme/config.py` is unchanged: it has no switch a session could use.
- **The live module.** `tests/test_live_config.py` is the only test file that reads the real `kgme.toml`. It checks:
  - every table and key of the fixture is present in his file, each value with the fixture's type, and a failure names the key;
  - the reader's Models table names `[models] reviewer_alternate` and `arbiter`;
  - every live human path has its `Edit` deny in the project settings;
  - the design lanes equal the codex-builder profile's read and write paths;
  - the real vault and docs lint clean under his `[lint]` and tracks;
  - every tier-2 Nous id has its full evidence in the toolbox registry;
  - his file holds no secret-shaped value.
- **The scan.** `tests/test_config_scan.py` parses every `tests/**/*.py` outside the live module and itself.
  - **What fails it:** any join of the repository root with `"kgme.toml"`, through the `/` operator, `Path(...)`, `os.path.join` or `joinpath`. `paths.resolve("kgme.toml")` fails it too.
  - **What counts as the name:** the string itself, or a name bound to a tuple or list that holds it, including a loop or comprehension variable over one.
  - **What counts as the root:** `paths.root()`; a `__file__`-based `parent` or `parents[n]` chain; any name assigned from one of these; and a name imported from a sibling or `tests/` module where it is a root, followed through chains of imports.
  - **Planted tests:** it catches eleven forms, plus an imported root at two depths, and passes a copy written under `tmp_path`.
  - **Review cycle 1 F1:** the loop form caught the `COPIED` copy in `tests/synctools.py`, which now copies the fixture separately.
- **Numbers** (cycle 1 F5): an int and a float count as one kind, so a budget written `12.5` passes. A bool is its own kind.
- **The guard's own files** (cycle 1 F6): the live module also requires `control`, `.claude` and `kgme.toml` to stay in his `human_paths`.

## The class table (step 1)
Today a search finds 41 `read_config()` lines in 37 files, 7 `config_path()` lines in 2 files, 4 explicit joins of the root with `kgme.toml` in 3 files, and 1 copy.

| class | where | treatment |
|---|---|---|
| relation with another live file | `tests/policy/test_settings_rules.py:131` (human paths and settings deny), `tests/policy/test_manifest.py:214` (lanes and codex-builder profile), `tests/test_lint.py:163` (lint config and real docs), `tests/test_model_classes.py:416` (Nous ids and toolbox registry), `tests/test_smoke.py` reader Models table | moved into `tests/test_live_config.py`; the non-config halves stay where they were (`test_no_write_rule_remains`, `test_the_codex_builder_profile_reaches_only_openai_through_the_shell`) |
| his file itself | `tests/test_smoke.py:22` (exists), `tests/test_smoke.py:118` (no secret-shaped value) | moved into the live module; smoke now asserts the configured file exists |
| module constant, read at import (23) | `brieftools`, `cleantools`, `hooktools`, `roletools`, `sessiontools`, `synctools`, `policy/test_agents`, `policy/test_agents_adapters`, `policy/test_agents_cheap`, `policy/test_agents_codex_builder`, `policy/test_agents_guard`, `policy/test_agents_sessions`, `test_agent_score`, `test_approve`, `test_atlas`, `test_atlas_slice`, `test_crew_plan`, `test_guard_decisions` (`HUMAN`), `test_guard_loop`, `test_loose_route`, `test_merge_gate`, `test_skills`, `test_smoke` | unchanged; they read the fixture through the swap |
| read inside a test or fixture (15 left) | `policy/conftest.py` x3, `policy/test_settings_rules.py:141`, `test_audit_ids`, `test_brief`, `test_coherence` x2, `test_crew_run`, `test_ledger`, `test_loop`, `test_loop_codex`, `test_paths_worktree`, `test_review_run` (Part B's file, untouched), `test_workspace` | unchanged; fixture |
| `config_path()` text | `tests/test_merge.py` x6, `tests/policy/planted.py:47` | unchanged; fixture. `tests/test_merge.py:84` (`ROOT / "kgme.toml"`) now reads `config.config_path()` |
| copy into a seeded repository | `tests/synctools.py` `COPIED` | the seed now copies the fixture as its `kgme.toml` |

The handoff counted 40 calls in 36 files. One import-time read has been added since, for 23 at import.

## Not verified, answered (item 4)
- **The mentions of the name.** Today there are 65 lines in 32 files under `tests/`. Five reach his file and are dealt with above: four joins and the `synctools` copy.
  - **Copies written into temporary repositories:** `tests/test_merge.py` (twelve lines), `tests/test_workspace.py:41` and `tests/policy/planted.py:49`. `tests/policy/test_agents_cheap.py:100` edits a clone of `HEAD`, so it reads the committed file, never his working copy.
  - **The rest are not reads:** docstrings and comments; path strings given to the guard or the plan gate as data (`test_merge_gate:43`, `test_crew_plan:88`, `test_server:110`, `policy/test_agents_guard:39`, `policy/test_loop_profile:28`, `policy/test_settings_rules:53,144`); and the fingerprint `deny Edit(/kgme.toml)`.
- **Tests that start `kgme` as a child in the real checkout.** These child interpreters read his real file, because the swap holds only inside the pytest process:
  - `tests/test_paths_worktree.py:91,103,224`: `python -m kgme.hooks.pre_tool_guard` and `post_tool_ledger --test-streams`;
  - `tests/test_guard_loop.py:144`: the guard;
  - `tests/cheaptools.py:100`: the guard.
  
  They depend on `[paths]` and `[hooks]`, not on `[models]` or `[tracks.design] closed`. The agents tier (`make canary-agents`, not `make check`) starts `claude` and `codex` sessions whose hooks read it too. Children started in a temporary repository read that repository's copy: the merge hook, the sync hook and `hermes_fence --root`. Closing the gap would take a switch in `kgme/config.py`, which the handoff rules out. The child tests stay as they are.

## Checks run
- Red first:
  - `uv run --frozen pytest -q tests/test_config_scan.py` failed on four reaches: `test_merge.py:84`, `test_model_classes.py:416` and `test_smoke.py:22,118`.
  - The fixture test failed with no swap.
  - `tests/test_live_config.py` failed with no fixture.
- Green: `tests/test_config_scan.py`, `tests/test_live_config.py`, `tests/test_smoke.py`, `tests/test_model_classes.py`, `tests/test_lint.py`, and the rest of `tests/test_merge.py` (140 passed).
- Red in the sandbox only, for the reason the builder skill gives: `test_merge.py::test_c3_f12_the_design_worktree_runs_the_main_checkouts_merge` and `test_sync.py::test_commit_with_the_hook_enabled_reaches_origin_by_itself`. Both fail where the hook child sets up a fresh `uv` environment offline ("Failed to spawn: kgme").
- The guard refuses `tests/policy/` files as Bash arguments, because their planted `.env` names are on the blocklist. Those files run at the review's `make check`.

## Part B: two reviews at once (items 5 and 6)

### What was built
- **Scratch files named by unit (item 5).** `review_io.unit_file(scratch, unit, suffix)` names a cycle's scratch file `review-<unit>` plus its suffix. It replaces the unit's colon with `-` and lowercases it, so `HANDOFF-0125:build` becomes `review-handoff-0125-build`. `kgme/review_run.py` uses it for all seven names a cycle wrote:

  | before | now |
  |---|---|
  | `review.patch`, `review.sha`, `review.dispositions` | `review-<unit>.patch`, `.sha`, `.dispositions` |
  | `review-out.md`, `review-out.jsonl` (the stream the payload copies) | `review-<unit>-out.md`, `-out.jsonl` |
  | `review-retry.md`, `review-retry.jsonl` (the reclassification) | `review-<unit>-retry.md`, `-retry.jsonl` |

  The copies a workspace review writes under the workspace's own `logs/scratch/` carry the same names.
- **Readers of the old names.** A search of `kgme/` and `skills/` finds no reader outside `kgme/review_run.py`. In `tests/`, `tests/test_review_run.py:97` and `tests/test_loop.py:659` now use the new name; the second is the F14 test, which overwrites the scratch patch. The toy reviewer `tests/fixtures/loop/fake_codex.py:75` found the patch in its prompt by `review\.patch` and now matches `review-\S*\.patch`. The first gate of this cycle was red on its 9 tests in `tests/test_loop.py`, `tests/test_crew_run.py` and `tests/test_loop_codex.py`. The other mentions of `review.patch` in `tests/` (`cleantools`, `test_clean`, `test_clean_evidence`, `test_coherence`) are sample paths given to `kgme clean` and the coherence check, not reads of a cycle's file.
- **Nothing else is shared (item 6).** A cycle's other files were already per unit or per call: the evidence bundle (`evidence/<unit>/<intent id>/`), the audit id under the HANDOFF-0110 lock, the payloads named by audit id or ULID, the arbiter briefs (`arbiter/<unit>-<finding>-brief.md`) and replies (`arbiter-<model>-<ulid>.txt`), and the ledger's locked appends. The test below is the proof.

### Human paths that name the old files (by the conductor's ruling, a diff for Michou after the merge)
- `control/review/prompt.md:3`: `... its sha256 prefix is $SHA, also in logs/scratch/review.sha).` becomes `... its sha256 prefix is $SHA, also in the .sha file beside it).`
- `docs/readers/review-loop.md:43`: `writes git diff --staged to logs/scratch/review.patch` becomes `writes git diff --staged to logs/scratch/review-<unit>.patch (the unit's colon replaced by -, lowercased)`.
- `docs/readers/review-loop.md:71`: `logs/scratch/review.patch, logs/scratch/review.dispositions` becomes `logs/scratch/review-<unit>.patch, logs/scratch/review-<unit>.dispositions`.

Until that diff lands, the prompt names a `review.sha` that a cycle no longer writes. The reviewer still gets the hash as `$SHA` in the same sentence.

### Follow-ups of AUDIT-0351, by the conductor's ruling
- **F8.** The three assertions that judged the real tree under the fixture now run in `tests/test_live_config.py` under the live settings. A `live_settings` fixture points `config_path` at his file for that test only. The moved assertions:
  - `cli.main(["lint"]) == 0` from `tests/test_smoke.py:104` and `tests/test_lint.py:173`, now one test, `test_kgme_lint_passes_on_the_real_tree_under_the_live_file`;
  - `test_the_whole_tree_is_coherent` from `tests/test_coherence.py:109`, moved whole with its docstring and comment.

  The smoke test is renamed `test_cli_lists_eighteen_subcommands`.
- **F9.** Read from `tests/test_config_scan.py`, the scan still passes these forms that reach his file:
  - **The name built rather than written:** `"kgme" + ".toml"`, an f-string, `str(ROOT) + "/kgme.toml"`, or a name bound from a call (`Path("kgme.toml").name`).
  - **The name held where the scan does not look:** a dict value, an attribute, a function parameter or default, or a target bound by `AnnAssign` (`NAME: str = "kgme.toml"`), a walrus or tuple unpacking. Only plain `Assign`, `for` and comprehension targets are followed.
  - **A root the scan does not know:** `Path.cwd()`, `os.getcwd()`, `Path.home()`-relative paths, `git rev-parse --show-toplevel`, `ledger.read_main_checkout()`, a local helper that returns `paths.root()`, `str(ROOT)` or `os.fspath(ROOT)` given to `os.path.join`, or a module attribute (`import roottools; roottools.ROOT`). Relative imports (`from .x import ROOT`) are skipped too.
  - **Walks and aliases:** `glob("*.toml")`, `rglob` or `iterdir` over the root; `from kgme.paths import resolve` and then `resolve("kgme.toml")`.
  - **Undoing the swap:** `importlib.reload(kgme.config)`, which restores the real `config_path`.
  - **Reads inside `kgme/`:** a library call given the root that reads the file itself. `vault.read_coherence_inputs(base)` reads `base / "kgme.toml"` through `read_regenerable`, which is why the coherence test moved (F8).
  - **Child processes** in the real checkout, as listed under item 4 above.
- **F10** is rejected: moved docstrings stay.

### Checks run
- **Red first.** `uv run --frozen pytest -q tests/test_review_parallel.py` was red with `unit_file` in place but the cycle not yet using it. Run together, unit `:two`'s audit carried unit `:one`'s finding (`Still open in HANDOFF-T6260W:one.`), because the shared `review-out.md` was overwritten.
- **The test** (`tests/test_review_parallel.py`, blocking). A fake `codex` writes a reply naming the unit from its prompt, waits, then exits. Each of two units of one handoff runs one cycle alone in one set of places, then both start together on a barrier in a second set. Each unit's findings table, audit frontmatter (`sources`, `verdict`, `open_blocking`), stream payload, scratch patch and scratch hash must be equal in the two runs. Each set of places has its own ledger under `tmp_path`, so the test holds whatever his `kgme.toml` says.
- **Green here:** `tests/test_review_parallel.py`, `tests/test_live_config.py`, `tests/test_smoke.py`, `tests/test_lint.py`, `tests/test_coherence.py`, `tests/test_config_scan.py`.
- **Red in the sandbox only:** `tests/test_review_run.py` (7 tests) and `tests/test_loop.py` (21), each with `PermissionError` on the main checkout's `logs/ledger-test/`, which the sandbox does not let this workspace write. The review's `make check` runs them outside the sandbox.

## Pending
- **Acceptance 2** (a scratch clone with the reviewer id changed and `closed` set, then with one key deleted) is not run. `tests/test_live_config.py` proves the same relations on in-memory copies.
- **Acceptance 3** (two builders in two workspaces reviewing in the same minute) is not run live. `tests/test_review_parallel.py` proves it on a fixture with a fake reviewer.
- **The human-path diff** above (`control/review/prompt.md:3`, `docs/readers/review-loop.md:43,71`) is Michou's, after the merge.
- **F9's forms** stay open. A test written in one of them reaches his file unnoticed: the scan catches the common forms, not every form. Closing them is a follow-up if he wants the scan stricter.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The fixture is named `tests/fixtures/config.toml`, not `kgme.toml`, because the session's permissions refuse any write to a path of that name | 1 | 0.2 | 0.2 | no |
| "Same tables and keys" means every key of the fixture is in his file. An extra key passes (`closed`, a new provider); a missing one fails and is named | 2 | 0.3 | 0.6 | no; listed |
| The reader relation keeps today's keys (`reviewer_alternate`, `arbiter`), so a changed reviewer id passes | 2 | 0.3 | 0.6 | no; listed |
| Four relations beyond the two the handoff names moved into the live module, in `tests/` files outside the first Outputs line (always inside the fence) | 2 | 0.2 | 0.4 | no |
| `tests/synctools.py` seeds the fixture, not his file | 1 | 0.1 | 0.1 | no |
| Part B: the unit in a scratch name is lowercased, its colon replaced by `-` (`review-handoff-0125-build.patch`), as the audit file names lowercase the handoff | 1 | 0.2 | 0.2 | no |
| Part B: the workspace's own copies of the patch and hash carry the unit's name too, though a workspace holds one unit | 1 | 0.1 | 0.1 | no |
| Part B: the scratch write in `tests/test_loop.py:659`, outside the Outputs, follows the new name, so the F14 test still overwrites the file a cycle writes | 1 | 0.1 | 0.1 | no |
