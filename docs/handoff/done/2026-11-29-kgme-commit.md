---
id: HANDOFF-0102
type: handoff
created: 2026-11-29T22:10:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T19:56:25-08:00
report: docs/audit/2026-12-13-kgme-commit.md
depends_on: []
---

# Proposal 0102: `kgme commit`, a binary-checked commit for the conductor's own documents

## Why
- Michou, 2026-11-29: "maybe we should let kgme commit", and he asked for "a committing subprocess whose only job is to review the repo and see what the staged commit entails in a simple binary way."
- Today every conductor document reaches `main` only through Michou's hands. The fence refuses git writes from the conductor (`kgme/hermes_fence_policy.py:238-240`), but allows any `kgme` subcommand that is not in `KGME_REFUSED` (`:217-222`). So a `kgme commit` whose code holds the boundary is the narrow way in.
- The decision and its limits are ADR-030 (proposed alongside this file). It must be accepted before this handoff is adopted.

## What
1. **`kgme commit --check <paths…>`** runs ADR-030 §2's checks (a) to (g) and prints `PASS`, or `BLOCK` with one line per failed check. It writes nothing and exits 0 on `PASS`, 1 on `BLOCK` and 2 when it cannot run. The checks are pure functions over facts read once:
   - the named paths, with each one's tracked and working state;
   - the lint result;
   - the diff text of the named paths;
   - each file's committed and working frontmatter;
   - the branch, any in-progress operation, and how far `HEAD` is ahead of or behind its upstream.
2. **`kgme commit -m "<message>" <paths…>`** runs the same check. On `PASS` it does two things:
   - it stages and commits by literal pathspec, the same way `commit_ledger` does (`kgme/sync_git.py:133-141`), so nothing else that is staged enters the commit;
   - it lets the post-commit hook push, as for any commit on `main`.
   On `BLOCK` it changes nothing.
3. **The ledger.** One intent before the check and one outcome after it, with `key: commit:<run>`. The outcome payload goes under `logs/scratch/payloads/` and lists:
   - the paths, with each file's sha256;
   - the verdict and each failed check;
   - on `PASS`, the commit's short sha and whether the push succeeded.
4. **Deletions and moves.** A deletion is allowed under the same allowlist. A move is two paths, and both must be allowed. So `proposed/` to the top of `docs/handoff/` (adoption) is always `BLOCK`.
5. **Reuse, don't copy:** `crew.hidden_characters` and `crew.scan_secrets` (`kgme/crew.py:350-357`), the lint entry point, and `sync_git.run_git`.

## Tests, red first, in `tests/test_commit.py`
Each case runs in a fixture repository with its own fake upstream.
- **`PASS` cases:**
  - A new file under `docs/handoff/proposed/` with valid frontmatter commits. Only that path is in the commit, even when another file is staged.
- **`BLOCK` cases, each with its reason and an unchanged tree:**
  - a path under `kgme/`;
  - `logs/ledger/2026-11.jsonl`;
  - a new file under `docs/plans/`;
  - a file at the top of `docs/handoff/`;
  - an edit to an ADR whose committed status is `accepted`;
  - a proposal with `from: michou`;
  - a lint-blocking file;
  - a zero-width character in the diff;
  - a planted secret in the fixtures' own format;
  - `HEAD` behind its upstream;
  - a merge in progress;
  - a message with no `<area>: ` prefix.
- **Ledger:** `--check` writes one intent and one outcome, and the commit path writes the same pair with the commit sha.
- **Fence:** `kgme commit …` passes the conductor's fence, while `git commit …` and `git add …` are still refused. This adds tests to `tests/test_hermes_fence.py`; `kgme/hermes_fence_policy.py` does not change.

## Outputs
- `kgme/commit.py` (the pure checks) and `kgme/commit_io.py` (reading facts, git, the ledger).
- `kgme/cli.py` and `kgme/cli_parser.py`.
- `tests/test_commit.py` and `tests/test_hermes_fence.py`.
- `docs/readers/commit.md`, ending with How to check it and How to remove it.
- One report under `docs/audit/`, taking the next free AUDIT id when the task starts.

## Michou's part
- Accept ADR-030 and adopt this handoff.
- After it lands, apply the CLAUDE.md diff the report carries. It changes the conductor line from "never runs git writes" to "commits only through `kgme commit` (ADR-030), and runs no other git write".

## Acceptance test
1. `make check` passes.
2. The conductor writes a scratch proposal, and `kgme commit --check` on it prints `PASS`.
3. `kgme commit -m "handoff: propose …"` on that proposal lands one commit on `main` that names only that path, and the hook pushes it. `git show` confirms both.
4. `kgme commit --check logs/ledger/2026-11.jsonl` prints `BLOCK` and names check (a).
5. Michou reverts the scratch commit with `git revert`.

## Reversibility
Revert the commit. No configuration changes, and the fence is untouched. Without the subcommand, the conductor is back to asking Michou.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Let the conductor commit at all (a boundary change) | 4 | 0.8 | 3.2 | yes; Michou proposed it on 2026-11-29, and ADR-030 is his to accept |
| A code gate, not a model reviewer, makes the binary verdict | 2 | 0.4 | 0.8 | no; listed (ADR-030 Consequences) |
| Allowlist equals the conductor's write paths minus the top of `docs/handoff/` | 3 | 0.4 | 1.2 | no; listed |
| Push through the existing post-commit hook rather than a push inside `kgme commit` | 1 | 0.1 | 0.1 | no |
| Ids ADR-030 and HANDOFF-0102, after the phase 2 plan's reserved ADR-027 to 029 and HANDOFF-0081 to 0101 | 1 | 0.2 | 0.2 | no |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- Accept ADR-030: set `status: accepted`.
- Adopt this proposal: move it to `docs/handoff/`, and set `from: michou` and `status: open`.
