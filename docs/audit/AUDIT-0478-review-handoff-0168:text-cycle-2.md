---
id: AUDIT-0478
type: report
status: final
handoff: HANDOFF-0168:text
author: codex
source: inferred
sources: ["HANDOFF-0168:text", "staged diff sha256 a8d7d95a7240c2e42bad7ed7affff5ea09acfe840e260eaa30da8c0c2f8fee18"]
tier: 2
created: 2026-12-26T00:34:35-08:00
period: 2026-12-26
review_cycle: 2
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0168:text, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `a8d7d95a7240c2e42bad7ed7affff5ea09acfe840e260eaa30da8c0c2f8fee18`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 1, advisory 3 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_worker.py:167-181, 184-202; tests/test_nous_worker.py:158-192; docs/audit/2026-12-25-nous-writes-code.md:38 | The symbolic-link half is closed: `open_folder` and `open_plain` walk by descriptor with `O_NOFOLLOW`, and reads, writes and unlinks go through those descriptors. The hard-link half of the same root cause stands. `open_plain` opens the name, then calls `fstat` and accepts `st_nlink == 1`. A process left running by the acceptance run can `link()` an outside file to an Output path and `unlink()` that name between the open and the `fstat`. The descriptor then holds the outside inode with one link, so `read_file` sends its content, or `write_file` truncates it and writes model text into it, unsandboxed. The swap test covers only a symbolic link, at the open and at the `fstat`. This is reasoned from the code, not run, and it depends on the Seatbelt profile letting `link()` take a file outside the export as its source; no rule in `build_red_profile` denies that. The report's line "neither read nor written, even one put there between two steps" does not hold for this case. | After the `fstat`, call `os.stat(name, dir_fd=folder, follow_symlinks=False)` and require the same `st_dev` and `st_ino` as the descriptor, with `st_nlink == 1` in that one result. Do it before any read or `ftruncate`. Add a test that links an outside file to the path and unlinks it at the `fstat`. |
| F2 | advisory | kgme/nous_worker.py:1-386; kgme/worker_lane.py:1-404; docs/audit/2026-12-25-nous-writes-code.md:46 | Both files are still over the ADR-015 limit of about 300 lines. The report now names both counts and the seam for a split. The builder did not split them, because a new module is outside the task's Outputs. | The conductor records both in `docs/DEBT.md` and splits the edit form into its own module in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The report now states that the command output is cut, with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:369-371; docs/audit/2026-12-25-nous-writes-code.md:45 | Declined, and now stated as a limit. The builder's reason holds: `parse_stream` in `kgme/nous_send.py:68-69` raises the same `ValueError` for a result line with a failing exit code as for an unreadable stream, so the two cannot be told apart here. A first answer that cannot be read is still not a try, so the two-try cap does not bound it. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:259, 279 | `find_place` is gone. `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) still touch disk without a `read_*` name. `check_model` matches the committed `nous_review.check_model`. | Rename both when `nous_review.check_model` is renamed. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:41-42, 47 | The two standing gaps are still only in the report, which now asks the conductor to add them to `docs/DEBT.md`. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:55 | "How to check it" now gives the task's acceptance command with its three files. | None. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_worker.py:167-181, 184-202; tests/test_nous_worker.py:158-192; docs/audit/2026-12-25-nous-writes-code.md:38 | The symbolic-link half is closed: `open_folder` and `open_plain` walk by descriptor with `O_NOFOLLOW`, and reads, writes and unlinks go through those descriptors. The hard-link half of the same root cause stands. `open_plain` opens the name, then calls `fstat` and accepts `st_nlink == 1`. A process left running by the acceptance run can `link()` an outside file to an Output path and `unlink()` that name between the open and the `fstat`. The descriptor then holds the outside inode with one link, so `read_file` sends its content, or `write_file` truncates it and writes model text into it, unsandboxed. The swap test covers only a symbolic link, at the open and at the `fstat`. This is reasoned from the code, not run, and it depends on the Seatbelt profile letting `link()` take a file outside the export as its source; no rule in `build_red_profile` denies that. The report's line "neither read nor written, even one put there between two steps" does not hold for this case. | After the `fstat`, call `os.stat(name, dir_fd=folder, follow_symlinks=False)` and require the same `st_dev` and `st_ino` as the descriptor, with `st_nlink == 1` in that one result. Do it before any read or `ftruncate`. Add a test that links an outside file to the path and unlinks it at the `fstat`. |
| F2 | advisory | kgme/nous_worker.py:1-386; kgme/worker_lane.py:1-404; docs/audit/2026-12-25-nous-writes-code.md:46 | Both files are still over the ADR-015 limit of about 300 lines. The report now names both counts and the seam for a split. The builder did not split them, because a new module is outside the task's Outputs. | The conductor records both in `docs/DEBT.md` and splits the edit form into its own module in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The report now states that the command output is cut, with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:369-371; docs/audit/2026-12-25-nous-writes-code.md:45 | Declined, and now stated as a limit. The builder's reason holds: `parse_stream` in `kgme/nous_send.py:68-69` raises the same `ValueError` for a result line with a failing exit code as for an unreadable stream, so the two cannot be told apart here. A first answer that cannot be read is still not a try, so the two-try cap does not bound it. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:259, 279 | `find_place` is gone. `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) still touch disk without a `read_*` name. `check_model` matches the committed `nous_review.check_model`. | Rename both when `nous_review.check_model` is renamed. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:41-42, 47 | The two standing gaps are still only in the report, which now asks the conductor to add them to `docs/DEBT.md`. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:55 | "How to check it" now gives the task's acceptance command with its three files. | None. |

## Verdict

BLOCK, 1 blocking finding open (F1, narrowed to the hard-link case).

## Notes

- **Reviewed:** sha256 prefix `a8d7d95a7240c2e4`, which matches the `.sha` file. I ran nothing; every judgement is from reading the patch and the committed `kgme/worker_lane.py`, `kgme/cheap.py`, `kgme/nous_send.py` and `kgme/nous_review.py`.
- **F1 keeps its id** because the root cause is the same as in cycle 1: a link check that is separate from the access. Cycle 1's own fix text asked for exactly the `fstat` check the builder wrote, so the gap is in that prescription, not in how it was followed.
- **Why the new check closes it:** an outside file keeps its outside name, so while an export name points at it the link count is at least two. One `stat` by name that shows the descriptor's inode with one link proves that its only name is in the export.
- **The premise to check first:** whether the sandbox lets `link()` take a write-denied file as its source. The "a hard link" case in `test_the_sandbox_denies_a_write_to_git` is a `link` followed by a write, so it does not show which of the two the sandbox refuses. If the conductor shows that `link()` itself is denied for a source outside the export, F1 falls to advisory.
- **What I checked and found sound:**
  - Folders cannot be swapped: each component is opened with `O_NOFOLLOW` and `O_DIRECTORY`.
  - The export folder cannot be renamed, and `.git` is closed in the export and the workspace on both routes.
  - All edits are validated before any is written, and a failed write is taken back.
  - Path refusal folds case through `land.fold`, so `.GIT` and a closed test under another case are refused.
  - The filter runs on every round.
  - A Nous run with zero tokens reports `tokens=-` and counts as a try, so four red rounds stay bounded.
- **Acceptance coverage:** every item under "Tests, red first" has a test in the patch. No real Nous model has run; the report says so, and handoff acceptance item 2 is the conductor's. The sandbox cases could not run in the builder's sandbox; the report says they passed in the cycle 1 gate.
- **ADR-015 and ADR-034:** no comment or docstring in new code, no TODO, no `shell=True`, subprocesses as argument lists, no new dependency.
