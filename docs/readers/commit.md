---
id: READER-COMMIT
type: note
status: active
created: 2026-12-13T20:36:00-08:00
modified: 2026-12-14T19:38:00-08:00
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
- **(b) Pathspec only.** `logs/ledger/` is never named. A folder is refused: name each file. A path that is neither in the tree nor in `HEAD` is refused. A path that matches a tracked or on-disk name only after case-folding or Unicode normalisation is refused: name it exactly. With `-m`, at least one named path must differ from `HEAD`. Whatever else is staged stays staged and stays out of the commit.
- **(c) Lint.** `kgme lint --all` on the checkout reports 0 blocking. Lint that cannot run is a `BLOCK`.
- **(d) Scans.** The added lines of the named paths' diff have no hidden characters and no secret shapes. These are `crew.hidden_characters` and `crew.scan_secrets`, the same scans the crew's merge gate runs. A named file that holds a line boundary other than a line feed (a lone carriage return, U+2028 and the like) is refused, because git would split its lines where the scan does not.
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
