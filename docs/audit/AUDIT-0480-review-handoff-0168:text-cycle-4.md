---
id: AUDIT-0480
type: report
status: final
handoff: HANDOFF-0168:text
author: codex
source: inferred
sources: ["HANDOFF-0168:text", "staged diff sha256 f9730743af01c8292c65736af68b2a185c49c5170e0b1af9dff4ab0a20371435"]
tier: 2
created: 2026-12-26T01:14:54-08:00
period: 2026-12-26
review_cycle: 4
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0168:text, cycle 4

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `f9730743af01c8292c65736af68b2a185c49c5170e0b1af9dff4ab0a20371435`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222 | Unchanged since cycle 3 and still closed. `open_plain` stats the name through the folder descriptor without following links, and requires `samestat`, a regular file and one link before the `yield`. The home fence does not touch this path. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-407; kgme/cheap.py:1-562; docs/audit/2026-12-25-nous-writes-code.md:51 | Both files are still over the ADR-015 limit of about 300 lines, and the fence added four lines to `kgme/worker_lane.py`. `kgme/cheap.py` was over before this task and grew by about 56 lines; the report does not name it. No new module was in the Outputs. | The conductor records all three in `docs/DEBT.md` and splits the edit form and the profile builders in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The cut of the command output is stated with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:50 | Declined and stated as a limit; the reason still holds. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285; kgme/cheap.py:193-194 | `trim_output` and `check_model` still touch disk without a `read_*` name. The new `check_places` does the same through `Path.home().resolve()`; its caller could pass the home in, as `build_home_fence` takes it. | Rename the first two when `nous_review.check_model` is renamed; pass `home` into `check_places`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:45, 47, 52 | The standing gaps are still only in the report, which asks the conductor to add them to `docs/DEBT.md`. The first is now narrower: unfenced reads of folders such as `~/Documents` remain on the Ollama route and `--red` only. The second is unchanged: `kgme land` does not know which model a lane used. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:59 | "How to check it" gives the task's acceptance command with its three files. | None. |
| F8 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:51 | The report says `kgme/worker_lane.py` has 403 lines; with the fence it has 407. | Write 407. |
| F9 | advisory | tests/test_nous_worker.py:526-544; kgme/worker_lane.py:298-302, 311-313 | Both fence tests that run uv use `uv run --no-project --python <path>`. No case runs the form real tasks use, `uv run --frozen pytest` with project discovery, from a folder under the closed home, where every sibling file of the parent folders is denied. If uv or the interpreter fails there, the exit is non-zero and does not start with `sandbox-exec:`, so the lane reads it as red, sends the error and spends rounds and a try. The report's limit at line 46 covers the cause but not that it looks like red. | Add one sandbox case with a small `pyproject.toml` and `uv run --frozen` under the fenced home. Until then the conductor's first real run is the proof: check that the first output is a test failure, not a permission error. |
| F10 | advisory | kgme/cheap.py:219-224; docs/audit/2026-12-25-nous-writes-code.md:38, 44 | The profile opens with `(allow default)`, and the fence adds file rules only. Code a model wrote can still reach a process outside the sandbox (`pbpaste`, `osascript` to another application, `open`), and what that returns would be in the output that is sent. This predates the task and holds for the denied roots too, but "The home is closed" reads wider than what is enforced. | State it under Limits. In a follow-up, deny `mach-lookup` and `appleevent-send` outside what uv and pytest need. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222 | Unchanged since cycle 3 and still closed. `open_plain` stats the name through the folder descriptor without following links, and requires `samestat`, a regular file and one link before the `yield`. The home fence does not touch this path. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-407; kgme/cheap.py:1-562; docs/audit/2026-12-25-nous-writes-code.md:51 | Both files are still over the ADR-015 limit of about 300 lines, and the fence added four lines to `kgme/worker_lane.py`. `kgme/cheap.py` was over before this task and grew by about 56 lines; the report does not name it. No new module was in the Outputs. | The conductor records all three in `docs/DEBT.md` and splits the edit form and the profile builders in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:30 | The cut of the command output is stated with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:50 | Declined and stated as a limit; the reason still holds. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give `kgme/nous_send.py` a separate error for a failed call. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285; kgme/cheap.py:193-194 | `trim_output` and `check_model` still touch disk without a `read_*` name. The new `check_places` does the same through `Path.home().resolve()`; its caller could pass the home in, as `build_home_fence` takes it. | Rename the first two when `nous_review.check_model` is renamed; pass `home` into `check_places`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:45, 47, 52 | The standing gaps are still only in the report, which asks the conductor to add them to `docs/DEBT.md`. The first is now narrower: unfenced reads of folders such as `~/Documents` remain on the Ollama route and `--red` only. The second is unchanged: `kgme land` does not know which model a lane used. | The conductor adds both at integration. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:59 | "How to check it" gives the task's acceptance command with its three files. | None. |
| F8 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:51 | The report says `kgme/worker_lane.py` has 403 lines; with the fence it has 407. | Write 407. |
| F9 | advisory | tests/test_nous_worker.py:526-544; kgme/worker_lane.py:298-302, 311-313 | Both fence tests that run uv use `uv run --no-project --python <path>`. No case runs the form real tasks use, `uv run --frozen pytest` with project discovery, from a folder under the closed home, where every sibling file of the parent folders is denied. If uv or the interpreter fails there, the exit is non-zero and does not start with `sandbox-exec:`, so the lane reads it as red, sends the error and spends rounds and a try. The report's limit at line 46 covers the cause but not that it looks like red. | Add one sandbox case with a small `pyproject.toml` and `uv run --frozen` under the fenced home. Until then the conductor's first real run is the proof: check that the first output is a test failure, not a permission error. |
| F10 | advisory | kgme/cheap.py:219-224; docs/audit/2026-12-25-nous-writes-code.md:38, 44 | The profile opens with `(allow default)`, and the fence adds file rules only. Code a model wrote can still reach a process outside the sandbox (`pbpaste`, `osascript` to another application, `open`), and what that returns would be in the output that is sent. This predates the task and holds for the denied roots too, but "The home is closed" reads wider than what is enforced. | State it under Limits. In a follow-up, deny `mach-lookup` and `appleevent-send` outside what uv and pytest need. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `f9730743af01c829`, matching the `.sha` file. I ran nothing; every judgement is from reading the patch and the committed files.
- **Fence order:** the rule order in `build_red_profile` is right for Seatbelt's last-match-wins.
  - The home and `/Volumes` are denied first.
  - The parent folders then get metadata only, and the places get reads.
  - The denied roots and name patterns come last, so they still win over an opened place.
  - The write rules are untouched, so `.git` stays closed.
- **Start checks:** `check_places` runs before `write_export` and before any send, and covers the workspace, the coming export and the three uv places. Its five refused cases follow from the code as read.
- **Coverage of the route:** `run_red` gets `opened` in all five runs of the Nous route and in none on the Ollama route; `test_every_run_of_the_nous_route_has_the_home_fence_and_the_other_route_none` pins 5 and 3.
- **Uv cache disposition:** verified. `session_read.uv_env` sets `UV_CACHE_DIR` under the run's own folder, which is an opened place.
- **Not proven by reading:** the hard-link and clone cases depend on Seatbelt checking `file-link` and `file-clone` against the source path. If it checks the new name, the allow on the places would let a home file be linked into the export and read. The cases `a hard link` and `a clone` in `LOOKS` test exactly this, but only the gate can run them; the builder's sandbox could not. A red there is blocking.
- **A case worth adding:** no test reads the hidden file by its `/System/Volumes/Data/...` spelling. The denied roots since HANDOFF-0053 rest on the same assumption that Seatbelt sees the canonical path.
- **Report counts:** the 19 sandbox cases, 11 of them for the home, match the test file.
- **Acceptance cover:** each of the handoff's six What items and seven test lines has a test in the three files. Acceptance item 2 (HANDOFF-0167 built by a Nous model) is the conductor's, and the report says no real model has run.
