---
id: AUDIT-0194
type: report
status: final
handoff: HANDOFF-0080:integration
author: codex
source: inferred
sources: ["HANDOFF-0080:integration", "staged diff sha256 f2de1bce933d319ec5d304cd25af96a4ed95b334c7ae153763a30cdd2c138018"]
tier: 2
created: 2026-11-30T10:11:26-08:00
period: 2026-11-30
review_cycle: 1
reviewer: gpt-6-astra
verdict: BLOCK
open_blocking: [F1, F2, F3, F4]
---

# Review of HANDOFF-0080:integration, cycle 1

Reviewer `gpt-6-astra` via `codex exec --json -s read-only`, diff sha256 `f2de1bce933d319ec5d304cd25af96a4ed95b334c7ae153763a30cdd2c138018`. Verdict **BLOCK**: blocking 4, transient 0, cosmetic 1, advisory 0 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `logs/ledger/2026-11.jsonl:1728` (old) | The patch deletes 14 ledger events, including review outcomes and quarantine records. This violates ADR-003’s append-only rule and exceeds the handoff’s Outputs. | Remove the ledger deletion from the integration diff and preserve all existing events. |
| F2 | blocking | `kgme/merge.py:91` | `is_dir()` follows symlinks. If main’s vendor directory points to main’s tracked `docs/` directory, the trial link exposes those tracked files to writes. This violates What §2’s isolation requirement; the test covers only an ordinary directory. | Validate that the linked paths cannot resolve into main’s tracked tree. Add a regression using a vendor symlink to a tracked directory and assert tracked contents and status remain unchanged. |
| F3 | blocking | `docs/handoff/2026-11-27-merge-trial-vendor.md:31` | The required audit report is absent. The supplied checkout also lacks evidence tying this implementation to acceptance §1’s green gate and §3’s 47-error vendor-absent trial, or demonstrating red-first execution. The fixture tests alone do not establish these results. | Include the required report with commands, revisions, results, and evidence for the acceptance items and red-first tests. Identify any live step still pending explicitly. |
| F4 | blocking | `kgme/merge.py:138` | The marker reaches only outcomes that retain `result`. For example, a green trial with staged changes in main creates the link, but the waiting outcome at line 370 discards `result`, so the ledger omits `vendor linked`. What §1 requires the marker when linking occurred. | Preserve the marker in outcomes following a linked trial, including waiting and lane refusal. Add coverage for a green trial that cannot land. |
| F5 | cosmetic | `kgme/merge.py:85` | `vendor_link` performs 3 filesystem queries while its docstring calls it pure. Its name also lacks ADR-015’s effect prefix. | Rename it `read_vendor_link` and describe its filesystem reads accurately, or pass filesystem facts into genuinely pure logic. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | `logs/ledger/2026-11.jsonl:1728` (old) | The patch deletes 14 ledger events, including review outcomes and quarantine records. This violates ADR-003’s append-only rule and exceeds the handoff’s Outputs. | Remove the ledger deletion from the integration diff and preserve all existing events. |
| F2 | blocking | `kgme/merge.py:91` | `is_dir()` follows symlinks. If main’s vendor directory points to main’s tracked `docs/` directory, the trial link exposes those tracked files to writes. This violates What §2’s isolation requirement; the test covers only an ordinary directory. | Validate that the linked paths cannot resolve into main’s tracked tree. Add a regression using a vendor symlink to a tracked directory and assert tracked contents and status remain unchanged. |
| F3 | blocking | `docs/handoff/2026-11-27-merge-trial-vendor.md:31` | The required audit report is absent. The supplied checkout also lacks evidence tying this implementation to acceptance §1’s green gate and §3’s 47-error vendor-absent trial, or demonstrating red-first execution. The fixture tests alone do not establish these results. | Include the required report with commands, revisions, results, and evidence for the acceptance items and red-first tests. Identify any live step still pending explicitly. |
| F4 | blocking | `kgme/merge.py:138` | The marker reaches only outcomes that retain `result`. For example, a green trial with staged changes in main creates the link, but the waiting outcome at line 370 discards `result`, so the ledger omits `vendor linked`. What §1 requires the marker when linking occurred. | Preserve the marker in outcomes following a linked trial, including waiting and lane refusal. Add coverage for a green trial that cannot land. |
| F5 | cosmetic | `kgme/merge.py:85` | `vendor_link` performs 3 filesystem queries while its docstring calls it pure. Its name also lacks ADR-015’s effect prefix. | Rename it `read_vendor_link` and describe its filesystem reads accurately, or pass filesystem facts into genuinely pure logic. |

## Verdict

BLOCK with 4 open blocking findings.

## Notes

Reviewed SHA-256 prefix **`f2de1bce933d319e`**, independently verified against the patch.

The 6 new tests cover ordinary vendor presence, absence, summary clipping, status preservation, and cleanup. The status test’s dry run does execute a trial. No tests or write commands were intentionally run; Git emitted a sandbox cache warning, which is not a finding against the diff.

No dependencies, `TODO`, or `shell=True` were added. The new test file has 132 lines; `merge.py` has 401 lines and already exceeded ADR-015’s approximate 300-line guideline before this patch.
