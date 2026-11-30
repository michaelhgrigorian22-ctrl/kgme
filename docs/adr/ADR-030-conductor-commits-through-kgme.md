---
id: ADR-030
type: decision
status: proposed
created: 2026-11-29T22:10:00-08:00
author: claude-code
source: stated
tier: 2
supersedes: null
---

# ADR-030: The conductor commits its own documents through `kgme commit`, never through git

## Context
Michou, 2026-11-29: "maybe we should let kgme commit", and "we can also have a committing subprocess whose only job is to review the repo and see what the staged commit entails in a simple binary way."

The facts this rests on:
- Today the conductor "never runs git writes; its `pre_tool_call` hook enforces that" (CLAUDE.md, Who does what). The fence allows bare `git status|log|diff|show` only (`kgme/hermes_fence_policy.py:60`, `:238-240`). It allows any `kgme` subcommand that is not in `KGME_REFUSED` (`:62-65`, `:217-222`).
- So every document the conductor writes reaches git only when Michou runs five or six commands by hand. On 2026-11-29 this cost a full round of lint findings, a mangled paste, and a Desktop commit button that would not click.
- KGME already commits from code in two places:
  - `kgme sync` commits the ledger by literal pathspec, so anything else that is staged stays out (`kgme/sync_git.py:133-141`);
  - crew builders commit their task's Outputs by pathspec (`kgme/crew_io.py:617`).
- The secret and hidden-character scans already exist (`kgme/crew.py:350-357`).
- Every commit on `main` is pushed by the post-commit hook, and there is no review branch. A push cannot be quietly undone, only reverted with a new commit.

## Decision
1. **The conductor may commit, but only through `kgme commit`.** Raw `git add`, `commit` and `push` stay refused by the fence. `kgme commit` is code. The model chooses which paths to commit and the message. The code decides whether that commit may happen.
2. **The check is binary, and code makes it.** `kgme commit --check <paths…>` prints `PASS`, or `BLOCK` with one reason per failed check. It writes nothing. `kgme commit -m "<message>" <paths…>` runs the same check, and commits only on `PASS`. The checks:
   - **(a) Allowlist.** Every path is under `docs/handoff/proposed/`, `docs/adr/`, `docs/readers/` or `docs/STATUS.md`. These are the conductor's own write paths, minus the top of `docs/handoff/`, because adoption is Michou's act.
   - **(b) Pathspec only.** Nothing outside the named paths enters the commit, whatever else is staged. `logs/ledger/` is never named.
   - **(c) Lint.** `kgme lint --all` reports 0 blocking.
   - **(d) Scans.** The diff of the named paths has zero hidden characters and zero secret hits.
   - **(e) Nothing approved is touched.** No path is an ADR whose committed `status` is `accepted`. No handoff in the commit has `from: michou`, or a `status` other than `proposed`. Acceptance and adoption stay Michou's.
   - **(f) The repository is quiet.** The branch is `main`, no merge or rebase is in progress, and `HEAD` is not behind its upstream.
   - **(g) The message** is `<area>: <what>`, in the repository's style, on one line.
3. **Every attempt is on the record.** Each attempt appends one ledger intent and one outcome. The payload names the paths and each file's sha256, the verdict, every failed check and, on `PASS`, the new commit.
4. **Michou's part is unchanged.** He still adopts, accepts, merges, and commits human paths and code himself. Narrowing the allowlist is any agent's proposal. Widening it is his ruling, like any boundary.

## Consequences
- Proposals, ADR drafts, readers and STATUS edits reach `main` without a courier step.
- A wrong commit is visible: it is in the ledger and pushed. It is undone by `git revert`, which Michou runs. The allowlist keeps the worst case to a document the conductor could already write.
- CLAUDE.md's conductor line changes from "never runs git writes" to "commits only through `kgme commit`, and runs no other git write". That is a human-path diff Michou applies.
- A model reviewer adds nothing to a yes or no that code can compute. If a "does this commit match its message" judgement is ever wanted, it is a later, advisory line in the outcome, never the gate.

## How to check it
`uv run --frozen pytest tests/test_commit.py -q`, then `kgme commit --check docs/STATUS.md` on a clean tree.
