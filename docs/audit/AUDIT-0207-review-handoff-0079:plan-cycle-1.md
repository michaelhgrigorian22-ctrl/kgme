---
id: AUDIT-0207
type: report
status: final
handoff: HANDOFF-0079:plan
author: codex
source: inferred
sources: ["HANDOFF-0079:plan", "staged diff sha256 a01b0b8b6f11527231edd8c3306971c13519c914e264bbd5d511c8ce60a6b2b2"]
tier: 2
created: 2026-11-30T23:14:40-08:00
period: 2026-11-30
review_cycle: 1
reviewer: gpt-6-astra
verdict: BLOCK
open_blocking: [F1, F2, F3, F4]
---

# Review of HANDOFF-0079:plan, cycle 1

Reviewer `gpt-6-astra` via `codex exec --json -s read-only`, diff sha256 `a01b0b8b6f11527231edd8c3306971c13519c914e264bbd5d511c8ce60a6b2b2`. Verdict **BLOCK**: blocking 4, transient 0, cosmetic 0, advisory 0 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | plan:base-facts | The new unavailable exit code contradicts `tests/test_hermes_fence.py:225`, which requires exit 2 for a missing interpreter. This task does not own that file. The crew runs `make check` before integrating each task, so `base-facts` cannot land and unblock its dependents. | Add the existing test file to this task’s Outputs and update that assertion alongside the wrapper. Preserve exit 2 for policy refusals. |
| F2 | blocking | plan:base-facts | §1 requires unavailable handling for both missing and half-built environments. The plan covers only a missing or non-executable interpreter. An executable interpreter that cannot import `kgme.hermes_fence` currently has its failure collapsed to exit 2 by `wrapper()`, and the proposed acceptance cases do not detect this omission. | Specify launch/import-failure handling and a deterministic executable-interpreter failure test. Verify the distinct code and the plugin’s unavailable message. |
| F3 | blocking | plan:plugin | The session-key contract remains unspecified and is deliberately left unverified. §1 supplies a source reference and the delegated-child `task_id` rule, but requires verification of the complete lookup rule. A stub returning a directory regardless of its key can pass every described test without establishing that `live_cwd` belongs to the calling session. | Make the verified key rule an input prerequisite. Test ordinary and delegated calls with distinct identities and directories, asserting the exact lookup key. Treat unavailable source access separately as a tooling limit. |
| F4 | blocking | plan:report | The report oracle permits required evidence to remain unresolved: it substitutes the 30-second default for the callback timeout in force and leaves both cron/kanban probes unverified. No task applies §3’s conditional removal of `TERMINAL_CWD` when neither probe needs it. Section-presence checks can pass despite these omissions. | Assign concrete checks and completion ownership for the effective timeout and both probes. Place the fallback decision before plugin completion, or explicitly provide a gated follow-up that owns the affected plugin and tests. Require substantive evidence in the report oracle. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | plan:base-facts | The new unavailable exit code contradicts `tests/test_hermes_fence.py:225`, which requires exit 2 for a missing interpreter. This task does not own that file. The crew runs `make check` before integrating each task, so `base-facts` cannot land and unblock its dependents. | Add the existing test file to this task’s Outputs and update that assertion alongside the wrapper. Preserve exit 2 for policy refusals. |
| F2 | blocking | plan:base-facts | §1 requires unavailable handling for both missing and half-built environments. The plan covers only a missing or non-executable interpreter. An executable interpreter that cannot import `kgme.hermes_fence` currently has its failure collapsed to exit 2 by `wrapper()`, and the proposed acceptance cases do not detect this omission. | Specify launch/import-failure handling and a deterministic executable-interpreter failure test. Verify the distinct code and the plugin’s unavailable message. |
| F3 | blocking | plan:plugin | The session-key contract remains unspecified and is deliberately left unverified. §1 supplies a source reference and the delegated-child `task_id` rule, but requires verification of the complete lookup rule. A stub returning a directory regardless of its key can pass every described test without establishing that `live_cwd` belongs to the calling session. | Make the verified key rule an input prerequisite. Test ordinary and delegated calls with distinct identities and directories, asserting the exact lookup key. Treat unavailable source access separately as a tooling limit. |
| F4 | blocking | plan:report | The report oracle permits required evidence to remain unresolved: it substitutes the 30-second default for the callback timeout in force and leaves both cron/kanban probes unverified. No task applies §3’s conditional removal of `TERMINAL_CWD` when neither probe needs it. Section-presence checks can pass despite these omissions. | Assign concrete checks and completion ownership for the effective timeout and both probes. Place the fallback decision before plugin completion, or explicitly provide a gated follow-up that owns the affected plugin and tests. Require substantive evidence in the report oracle. |

## Verdict

BLOCK with 4 open blocking findings.

## Notes

Reviewed SHA-256 prefix `a01b0b8b6f115272`. All 8 tasks use `claude` with `claude-opus-5-5`, consistent with the configured crew defaults. Shared policy Outputs explain the serial dependency chain.

No files changed. Acceptance commands and `make check` were inspected but not executed because they write files. Desktop installation and live acceptance remain Michou’s post-landing steps.
