---
id: AUDIT-0342
type: report
status: final
handoff: HANDOFF-0104
author: claude-code
source: inferred
sources: ["HANDOFF-0104", "kgme/merge.py", "tests/test_merge_vendor.py", "AUDIT-0204", "AUDIT-0205", "AUDIT-0206", "logs/ledger/2026-11.jsonl", "docs/STATUS.md"]
tier: 2
created: 2026-12-13T19:45:00-08:00
period: 2026-12-13
---

# HANDOFF-0104: the design merge trial borrows main's vendor folder

The code landed on `main` on 2026-11-30 (merge 1e9c397). This report was never written then (AUDIT-0206) and is written now, from the record, by review unit HANDOFF-0104:reports. No code or test was changed for it.

## What was built
`read_vendor_link(main, where)` in `kgme/merge.py` returns the folder the trial clone at `where` should link as its logs/scratch/vendor (main's gitignored three.js copy), or None:
- The boundary is main, resolved, joined with logs/scratch, fixed lexically: only `main` is resolved, so a symlinked logs or scratch cannot move the boundary along with the candidate.
- The candidate is the boundary's vendor. It returns None when the candidate is a symlink or not a directory, when it resolves outside the boundary or to the boundary itself, or when the trial already has a logs/scratch/vendor (checked with os.path.lexists, so a dangling link counts).
- Otherwise it returns the resolved folder.

`run_trial` links that folder before the check, and every result of a trial that linked it starts with `vendor linked; `; its `seen` argument records the link the moment it exists, so a later raise keeps the marker.

## What each test holds
`tests/test_merge_vendor.py`, eleven tests, all marked `blocking`:

| test | holds |
|---|---|
| `test_vendor_present_lands` | with a real vendor folder, `read_vendor_link` returns it; a check that needs the vendored file merges (exit 0), stdout and the closing event both say `vendor linked; `, and the design commit is an ancestor of `main` |
| `test_vendor_absent_red` | with no vendor folder, `read_vendor_link` is None; the same check is red (exit 1), stderr says `trial red` without the marker, `main` does not move, the closing event is `error` without the marker |
| `test_vendor_symlink_refused` | main's vendor is a symlink into tracked docs: None, no marker on a dry run, every tracked file and `git status` byte for byte unchanged |
| `test_vendor_ancestor_symlink_refused` | main's logs/scratch is a symlink to tracked docs: the boundary does not follow it, None, no marker, nothing tracked changes |
| `test_vendor_long_failure_clipped` | a linked trial whose check prints a 1200-character failure keeps the marker in stderr and in the summary, and the summary stays within the ledger's summary limit (MAX_SUMMARY_CHARS in kgme/events.py) |
| `test_vendor_isolation` | `run_trial` called directly is green with a result starting `vendor linked; `; afterwards main's status is unchanged and main's vendor is still a real folder with its file intact |
| `test_vendor_waiting_marked` | a green trial that waits on a staged file keeps the marker in its `transient` waiting outcome (F4) |
| `test_vendor_outside_marked` | a design commit touching a path outside the track is `refused` and keeps the marker |
| `test_vendor_not_landed_marked` | a green trial whose landing fails (`write_landing` patched) says `not landed: why` and keeps the marker |
| `test_vendor_failed_marked` | an `OSError` from `read_checkout` gives an `error`, `transient` outcome that reads `vendor linked; failed: OSError: no checkout` |
| `test_vendor_trial_raises_marked` | a check command that cannot start raises after the link: `error`, `transient`, `failed: FileNotFoundError`, the marker present exactly when a vendor folder existed, and main's HEAD and status unchanged (F4, F5) |

## The run today
`uv run --frozen pytest -q tests/test_merge_vendor.py`, 2026-12-13, in this workspace:

```
11 passed in 8.50s
```

## Red first
As the two task reviews record it:
- `docs/audit/AUDIT-0204-review-handoff-0104:vendor-link-cycle-1.md` (vendor-link, PASS): "Recorded evidence confirms 6 failures before implementation and 6 passes afterward." The review gate was green with 0 failures.
- `docs/audit/AUDIT-0205-review-handoff-0104:vendor-marker-cycle-1.md` (vendor-marker, PASS): "the exact acceptance command produced 5 failures before implementation and 5 passes afterward." The `make check` gate was green with 0 failures.

Neither reviewer ran tests; both read the builder's recorded runs.

## The live steps
The four live acceptance steps are Michou's, not this builder's. A dry run writes no ledger event, so `logs/ledger/2026-11.jsonl` cannot confirm or refute steps 2 and 3; the only record of them is Michou's line in `docs/STATUS.md` (line 57), a stated source, not a ledger one.

- **Step 1, `make check` passes on `main`: not on record** as a separate run. No ledger event or document records it.
- **Step 2, a red dry run with 47 setup errors and no vendor linked marker: not on record in the ledger.** The ledger does hold red design merge outcomes that read "47 failing". Four of them are from 2026-11-30, closing at 10:42:11, 10:46:32, 12:39:01 and 13:28:58. All four are real merges, not dry runs, and all came before the HANDOFF-0104 crew started its first task at 13:38:47. None of them is step 2. `docs/STATUS.md` line 57 states: "Step 2 (vendor moved away) was red with the 47 setup errors and no marker."
- **Step 3: interrupted, and it cannot be repeated now that design has landed** (`kgme merge design` has nothing left to merge). This report claims nothing for it.
- **Step 4**, the `kgme.merge` outcome at 2026-11-30T23:02:42-08:00, status `ok`:
  > merge design 30754692c0d3 (8 commits) into main 3b068f975246: merged as 047e8f03ff2a; vendor linked; make check green on the trial merge
