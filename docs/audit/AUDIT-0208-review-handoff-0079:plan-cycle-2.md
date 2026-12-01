---
id: AUDIT-0208
type: report
status: final
handoff: HANDOFF-0079:plan
author: codex
source: inferred
sources: ["HANDOFF-0079:plan", "staged diff sha256 82baaf023672f0f8f0632c8fbea2412260b6f799433c327b2cb984061e707d05"]
tier: 2
created: 2026-11-30T23:19:05-08:00
period: 2026-11-30
review_cycle: 2
reviewer: gpt-6-astra
verdict: BLOCK
open_blocking: [F3]
---

# Review of HANDOFF-0079:plan, cycle 2

Reviewer `gpt-6-astra` via `codex exec --json -s read-only`, diff sha256 `82baaf023672f0f8f0632c8fbea2412260b6f799433c327b2cb984061e707d05`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 0, advisory 0 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | plan:base-facts | Hook mode preserves exit 2, while plugin mode introduces exit 3. The existing test file is now owned and included in acceptance. | Retain the compatibility checks. |
| F2 | blocking, resolved | plan:base-facts | An executable interpreter exiting 1 now maps to unavailable in plugin mode. Deterministic wrapper tests and plugin tests verify exit 3 and the unavailable message. | Retain both test layers. |
| F3 | blocking | plan:plugin | The distinct-key fixtures improve coverage, but the asserted source quotation remains unsupported. Handoff §1 specifies `get_session_cwd(<key>)` and identifies `task_id` for delegated children only. It does not establish the ordinary-call rule. The proposed live refusal check cannot verify that rule: an incorrect lookup returning `None` also produces the strict regime and refuses the bypass. | Make a verified source excerpt, supplied through an authorized reader, a prerequisite for plugin completion. Derive ordinary and delegated lookup tests from it. Include an allowed outside control and a changed-directory check so unavailable lookups cannot pass verification. |
| F4 | blocking, resolved | plan:report | The plan assigns the effective timeout and both probes to Michou, places the probes before P7 removal, and specifies conditional fallback removal with ownership of the 2 affected files. The report oracle now requires measurements or owned commands. | Retain the explicit post-landing checks and conditional follow-up. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | plan:base-facts | Hook mode preserves exit 2, while plugin mode introduces exit 3. The existing test file is now owned and included in acceptance. | Retain the compatibility checks. |
| F2 | blocking, resolved | plan:base-facts | An executable interpreter exiting 1 now maps to unavailable in plugin mode. Deterministic wrapper tests and plugin tests verify exit 3 and the unavailable message. | Retain both test layers. |
| F3 | blocking | plan:plugin | The distinct-key fixtures improve coverage, but the asserted source quotation remains unsupported. Handoff §1 specifies `get_session_cwd(<key>)` and identifies `task_id` for delegated children only. It does not establish the ordinary-call rule. The proposed live refusal check cannot verify that rule: an incorrect lookup returning `None` also produces the strict regime and refuses the bypass. | Make a verified source excerpt, supplied through an authorized reader, a prerequisite for plugin completion. Derive ordinary and delegated lookup tests from it. Include an allowed outside control and a changed-directory check so unavailable lookups cannot pass verification. |
| F4 | blocking, resolved | plan:report | The plan assigns the effective timeout and both probes to Michou, places the probes before P7 removal, and specifies conditional fallback removal with ownership of the 2 affected files. The report oracle now requires measurements or owned commands. | Retain the explicit post-landing checks and conditional follow-up. |

## Verdict

BLOCK with 1 open blocking finding.

## Notes

Reviewed SHA-256 prefix `82baaf023672f0f8`. All 8 tasks use the configured `claude` / `claude-opus-5-5` defaults. Shared policy Outputs justify the serial dependency chain.

F3 remains disputed and belongs in arbitration under ADR-023 §2. Restricted source access is a tooling limit; the blocking defect is treating an unverified lookup rule as established.

No files changed. Acceptance commands and `make check` were inspected but not executed because they write files.
