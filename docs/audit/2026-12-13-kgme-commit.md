---
id: AUDIT-0337
type: report
status: final
handoff: HANDOFF-0102
author: claude-code
source: inferred
sources: ["HANDOFF-0102", "ADR-030", "ADR-034", "ADR-016", "ADR-023", "kgme/commit.py", "kgme/commit_io.py", "kgme/cli.py", "kgme/cli_parser.py", "tests/test_commit.py", "tests/test_hermes_fence.py"]
tier: 2
created: 2026-12-13T20:36:00-08:00
period: 2026-12-13
---

# HANDOFF-0102: `kgme commit`, a binary-checked commit for the conductor's own documents

Built on branch `crew/HANDOFF-0102/build`, cut from merged main at `abd46d8`. The id AUDIT-0337 came from one call to `uv run --frozen --project ~/Projects/KGME/brain kgme review audit-id`. **That call was not refused.**

## Plan
1. Take the report id.
2. Write the tests red first.
3. Write the pure checks (`kgme/commit.py`), then the facts, git and ledger effects (`kgme/commit_io.py`), then the dispatch (`kgme/cli.py`, `kgme/cli_parser.py`), then the reader.
4. Review with `--reviewer claude-fable-5-2`, and commit by pathspec on PASS.

## What was built
- **`kgme/commit.py`**, pure:
  - `Entry` and `Facts`, the facts read once;
  - one function per ADR-030 check, (a) to (g), and `check`, which joins them;
  - `verdict`, `render`, `payload` and `error_payload`.
  - It reuses `crew.hidden_characters` and `crew.scan_secrets` over the diff's added lines only, so a hidden character that is already committed and shows as a removed or context line does not block.
- **`kgme/commit_io.py`**, effects:
  - `read_entry` reads the facts for each path: in HEAD, exists, folder, changed (blob hash against `HEAD:<path>`), committed and working frontmatter, sha256;
  - a path outside the allowlist is never read, only named;
  - `read_diff` uses `git diff HEAD --unified=0` for tracked paths and the whole text for new ones;
  - `read_lint` runs the lint entry point, `kgme.cli.main(["lint", "--all", "--base", repo])`, in-process;
  - `read_operation` checks for a merge, rebase, cherry-pick or revert in progress;
  - the branch and the behind/ahead counts come from `sync_git.read_branch` and `read_counts`;
  - `write_commit` uses `git --literal-pathspecs add -- <paths>`, then `git --literal-pathspecs commit --quiet --message … -- <paths>`, through `sync_git.run_git`, the way `commit_ledger` does;
  - `read_pushed` polls until HEAD reaches its upstream, bounded by `sync_git.GIT_TIMEOUT`;
  - `run_commit` writes one intent, then one outcome with `key: commit:<run>`, and a payload at `logs/scratch/payloads/commit-<run>.json`. Summaries carry the conductor mark (`conductor.tag`), and payloads carry `conductor.record()`.
- **`kgme/cli_parser.py`:** `build_commit_parser` (`--check` | `-m`, required and mutually exclusive; `--base`; one or more paths), and `COMMIT_EPILOG` beside `FENCE_EPILOG` in `kgme --help`.
- **`kgme/cli.py`:** dispatch only. `commit` is dispatched before the main parser, as `fence` is, so the main parser's subcommand set that `tests/test_smoke.py` pins is unchanged. `run_commit` is a short function of 8 lines.
- **`kgme/hermes_fence_policy.py`:** unchanged.

### Decisions beyond the handoff's text
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| (e) also blocks an ADR whose *working* status becomes `accepted` (self-acceptance), not only an edit to a committed accepted ADR | 2 | 0.2 | 0.4 | no |
| (f) blocks a branch with no upstream (the hook could not push) | 1 | 0.1 | 0.1 | no |
| (b) with `-m` blocks when no named path differs from HEAD. `--check` on an unchanged path stays PASS, as ADR-030's How to check it expects | 1 | 0.1 | 0.1 | no |
| `kgme commit` does not fetch. "Behind" is as last fetched | 2 | 0.3 | 0.6 | no; listed |
| Paths are resolved (symlinks, `..`) before (a) judges them | 1 | 0.1 | 0.1 | no |
| Lint is called in-process through `cli.main`, not as a subprocess | 1 | 0.1 | 0.1 | no |
| `commit` is dispatched before the main parser, like `fence` | 1 | 0.1 | 0.1 | no |
| The reader is carried in this report and applied by Michou after the merge, because the guard refuses `docs/readers/commit.md` to every builder (the conductor's ruling as arbiter) | 1 | 0.1 | 0.1 | no; ruled |

## Tests
- **`tests/test_commit.py`** has 42 cases (32 from the build, 6 from review cycle 1, 4 from cycle 2), under one module-level `blocking` marker. Each case runs in a fixture repository under `tmp_path`, with its own bare upstream and a post-commit hook that pushes. The fixture creates every lint root `kgme.toml` names, so it holds for any value. No test pins a value of `kgme.toml` or reads the real repository.
  - Red first: collection failed on `cannot import name 'commit' from 'kgme'`.
  - Green: 32 passed.
  - It covers:
    - the PASS case, where only the proposal is in the commit while `other.txt` stays staged, and HEAD equals `@{u}`;
    - a deletion;
    - `--check` on an unchanged path;
    - every BLOCK case in the handoff, each with an unchanged tree (HEAD, staged and unstaged name-status): `kgme/`, `logs/ledger/2026-11.jsonl`, a new `docs/plans/` file, the top of `docs/handoff/`, adoption as a move, an edit to an accepted ADR, `from: michou`, a lint-blocking note, a zero-width character, a planted secret built by concatenation, HEAD behind, a merge in progress, and messages without `<area>: `;
    - other BLOCK cases: a `..` escape, a folder, self-acceptance, a branch that is not `main`, and nothing to commit;
    - the ledger pair for `--check`, for a commit (with the short sha and `pushed: true`) and for a BLOCK (`refused`/`blocking`, with `sha256: null` for a refused path);
    - exit 2 outside a checkout;
    - the payload path.
- **`tests/test_hermes_fence.py`** has one new case, `blocking`. `kgme commit --check <proposal>` and `kgme commit -m 'handoff: propose x' <proposal>` pass the fence and run the trusted binary's `commit`. `git commit`, `git add <path>`, `git add -A` and `git commit --only` are still refused. **It was green from the start:** the fence policy does not change, so this test pins today's behaviour rather than turning red first.
- **Neighbouring suites** (`test_smoke`, `test_atlas`, `test_atlas_slice`, `test_lint`, `test_roles_agent`, `test_agent_score`): 138 passed and 1 failed. The failure is `test_atlas.py::test_c1_f6_a_relative_project_resolves_against_the_checkout`, a `PermissionError` from the builder sandbox when it makes a folder under `~/Projects/KGME/work/`. My diff does not reach it, and it is expected green outside the sandbox at the review's `make check`.
- I could not run `ruff check` or `ruff format --check`: neither is on the loose level's allow list. Line length was checked by hand (no line over 100). The review's `make check` runs both.

## Acceptance
1. `make check`: at the review gate.
2. to 5. **Pending.** They need the merged code in the main checkout: the conductor's scratch proposal and `--check` PASS; `-m` landing one commit that the hook pushes; `--check logs/ledger/2026-11.jsonl` blocking on (a); and Michou's `git revert`.

## Michou's part: the CLAUDE.md diff (ADR-030 Consequences)
```diff
-- **Conductor** (Opus through Hermes Agent, from HANDOFF-0073's close): architect, reviewer and arbiter, and the one agent Michou talks to. Writes docs, handoffs and ADRs (under `docs/` only), rules on findings, and dispatches only through `kgme` (`loop`, `crew`, `session`, `agent run`). Never edits code, `control/`, `memory/` or `logs/`, and never runs git writes; its `pre_tool_call` hook enforces that.
+- **Conductor** (Opus through Hermes Agent, from HANDOFF-0073's close): architect, reviewer and arbiter, and the one agent Michou talks to. Writes docs, handoffs and ADRs (under `docs/` only), rules on findings, and dispatches only through `kgme` (`loop`, `crew`, `session`, `agent run`). Never edits code, `control/`, `memory/` or `logs/`; commits only through `kgme commit` (ADR-030), and runs no other git write; its `pre_tool_call` hook enforces that.
```

## Known gaps
- `kgme commit` does not fetch, so (f) sees "behind" only as of the last fetch. A push the hook makes on a stale view fails, and the outcome then records `pushed: false` (`not yet`) after the wait.
- If `git commit` fails after `git add` succeeded, the named paths stay staged. The outcome is `error`, and the exit code is 2.
- A `ValueError` from `ledger.append` in `write_outcome` leaves an intent with no outcome (AUDIT-0338 F6, advisory). Since cycle 2, a `ValueError` while reading the facts (a `UnicodeDecodeError` from git output, say) becomes an `error` outcome; the post-commit `write_outcome` path is still uncaught.
- (e) keys on a committed `status` of `accepted` only, so an ADR now `superseded` is editable through the gate (AUDIT-0338 F7, advisory, for the weekly review).

## Review cycle 1 (AUDIT-0338, BLOCK)
- **F1, fixed.** `added_text` is hunk-aware: `+++` is a header only between `diff --git` and the first `@@`; after `@@`, every `+` line is content. `untracked_diff` emits a real header and hunk line, so new files go through the same reader. Red first: two unit cases and two fixture cases (tracked and new) with a zero-width character on a line beginning `++`.
- **F2, fixed.** `read_entry` reads one more fact, `respelled`: the tracked name (`git ls-files`, `git ls-tree HEAD`) or on-disk name that the named path matches only after case-folding and NFC. (b) refuses it. Red first: a pure case, and a fixture case naming the accepted ADR in lower case (skipped on a case-sensitive filesystem; it ran here and was red with exit 2).
- **F3, fixed.** `git diff` runs with `--text --no-ext-diff --no-textconv`.
- **F4, fixed.** `check_handoff` drops a side only when the file is absent from HEAD or the tree; an existing proposal whose frontmatter no longer parses blocks on (e). Red first.
- **F5, rejected by the conductor's ruling as arbiter:** the reader is a human path the guard refuses to every builder; its text is below, for Michou after the merge.
- **F6 and F7, advisory, deferred** to the known gaps above.
- `tests/test_commit.py` and `tests/test_hermes_fence.py`: 65 passed.

## Review cycle 2 (AUDIT-0339, BLOCK)
- **F1 to F4:** resolved, as the reviewer confirmed.
- **F8, fixed.** `added_text` and `untracked_diff` split on `\n` only (`lines_of`). Each entry carries `breaks`, the line boundaries other than `\n` and `\r\n` in its working text (a lone `\r`, U+000B, U+000C, U+001C to U+001E, U+0085, U+2028, U+2029), and (d) refuses a named file that holds one, so no added line can be split after git prints it. Red first: a unit case for the U+2028 split and `line_breaks`, and fixture cases on a tracked file for a zero-width character after a lone `\r`, U+2028 and U+0085.
- **F6, partly fixed:** `ValueError` joins the caught errors while reading the facts; the rest stays in Known gaps.
- **F5:** rejected by the conductor's ruling, as in cycle 1. **F7:** deferred. **F9:** rejected under ADR-034 (no comments and no docstrings in new code).
- `tests/test_commit.py` and `tests/test_hermes_fence.py`: 69 passed.

## The reader, to apply after the merge
The Edit that wrote `docs/readers/commit.md` was refused, because the guard treats `docs/readers/` as a human path for every builder; per the conductor's ruling as arbiter, Michou applies the text below as `docs/readers/commit.md` after the merge.

````markdown
---
id: READER-COMMIT
type: note
status: active
created: 2026-12-13T20:36:00-08:00
author: claude-code
source: inferred
sources: ["ADR-030", "HANDOFF-0102", "kgme/commit.py", "kgme/commit_io.py"]
tier: 2
---

# `kgme commit`: a binary-checked commit of the conductor's own documents

*ADR-030 decided it and HANDOFF-0102 built it. The conductor may commit, but only this way. Raw `git add`, `commit` and `push` stay refused by its fence. `kgme/hermes_fence_policy.py` did not change to allow this: `commit` is simply not in `KGME_REFUSED`.*

## What it is
Two forms, one check:

- `kgme commit --check <paths…>` prints `PASS`, or `BLOCK` followed by one line per failed check. It commits nothing.
- `kgme commit -m "<area>: <what>" <paths…>` runs the same check. On `PASS` it stages and commits the named paths by literal pathspec, then waits for the post-commit hook to push. On `BLOCK` it changes nothing.

Exit codes: 0 for `PASS`, 1 for `BLOCK`, 2 when it cannot run (not the top of a git checkout, or a git command failed).

The model chooses the paths and the message. The code decides whether the commit may happen. `--base DIR` names the checkout; the default is this one.

## The checks (ADR-030 §2)
Each failed check prints one line, and the line starts with the check's letter.

- **(a) Allowlist.** Every path is under `docs/handoff/proposed/`, `docs/adr/` or `docs/readers/`, or is `docs/STATUS.md`. A path is resolved before it is judged, so `..` or a symlink that leaves the allowlist is refused. A move is two paths, and both must be allowed, so adoption (from `proposed/` to the top of `docs/handoff/`) is always `BLOCK`. A deletion under the allowlist is allowed.
- **(b) Pathspec only.** `logs/ledger/` is never named. A folder is refused: name each file. A path that is neither in the tree nor in `HEAD` is refused. With `-m`, at least one named path must differ from `HEAD`. Whatever else is staged stays staged and stays out of the commit.
- **(c) Lint.** `kgme lint --all` on the checkout reports 0 blocking. Lint that cannot run is a `BLOCK`.
- **(d) Scans.** The added lines of the named paths' diff have no hidden characters and no secret shapes. These are `crew.hidden_characters` and `crew.scan_secrets`, the same scans the crew's merge gate runs.
- **(e) Nothing approved is touched.** No path is an ADR whose committed `status` is `accepted`, and no ADR is set to `accepted` by the commit: acceptance is Michou's. No handoff in the commit has `from: michou` or a `status` other than `proposed`, before or after.
- **(f) The repository is quiet.** The branch is `main`. No merge, rebase, cherry-pick or revert is in progress. The branch has an upstream, and `HEAD` is not behind it as last fetched. `kgme commit` does not fetch.
- **(g) The message** is one line, `<area>: <what>`, with a lower-case area. `--check` takes no message, so (g) never fails there.

## What it records
Every attempt appends one intent and one outcome to the ledger, `job: commit`, `key: commit:<run>`. The outcome is `ok` on `PASS`, `refused`/`blocking` on `BLOCK`, and `error` when it could not run. Its payload, `logs/scratch/payloads/commit-<run>.json`, holds:

- the paths, with each file's sha256 (`null` for a deletion, and for a refused path, whose content is never read);
- the verdict and each failed check;
- the lint output's last lines;
- on `PASS` with `-m`, the commit's short sha and whether `HEAD` reached its upstream within the wait.

`--check` writes these two events and the payload, and nothing else.

## What it never does
It never pushes by itself: the post-commit hook pushes, as for any commit on `main`. It never names a path the caller did not name, never reads a file outside the allowlist, and never adopts, accepts or merges. A wrong commit is undone by `git revert`, which Michou runs.

## How to check it
`uv run --frozen pytest -q tests/test_commit.py`. Each case runs in a fixture repository with its own fake upstream. Then, in the main checkout on a clean tree, `kgme commit --check docs/STATUS.md` prints `PASS`.

## How to remove it
Delete `kgme/commit.py`, `kgme/commit_io.py`, `tests/test_commit.py` and this reader. Then remove `run_commit` and its dispatch line from `kgme/cli.py`, and `build_commit_parser` and `COMMIT_EPILOG` from `kgme/cli_parser.py`; nothing else imports them. Remove the commit test from `tests/test_hermes_fence.py`. The fence needs no change: without the subcommand, the conductor is back to asking Michou, and CLAUDE.md's conductor line goes back to "never runs git writes".
````
