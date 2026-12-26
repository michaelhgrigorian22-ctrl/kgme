---
id: AUDIT-0483
type: report
status: final
handoff: HANDOFF-0169:fence
author: codex
source: inferred
sources: ["HANDOFF-0169:fence", "staged diff sha256 f45444c65129b112712248fb8e19be727e6bc690ebce2163ff544ccfc060731c"]
tier: 2
created: 2026-12-26T01:50:50-08:00
period: 2026-12-26
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0169:fence, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `f45444c65129b112712248fb8e19be727e6bc690ebce2163ff544ccfc060731c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-26-fence-other-programs.md:25 | "No service is allowed, because no run has needed one" claims more than the builder saw. By the report's own line 30, no real-sandbox test ran in the builder's sandbox, so nothing yet shows that `uv run --frozen pytest`, the interpreter, or `git status` inside `tests/test_nous_worker.py:535` work under `(deny mach-lookup)`. The handoff's What 1 asks that the allow list be settled by runs. | Reword to say the empty allow list is settled by the gate's run of the acceptance check. If that run is red on a service lookup, add the named service as the handoff describes. |
| F2 | advisory | tests/test_nous_fence.py:97 | The `osascript` to Finder test has no counter-test, which the report admits. On a Mac where the launching terminal has no Automation grant, it passes on the old code too, so it is not red-first evidence. A hang past the probe's 60 s would also score as a failure of `ask`, not as a refusal. | Keep it as a live check. Record in the report that the rule's presence is carried by `test_only_the_fenced_profile_closes_other_programs`. |
| F3 | advisory | docs/audit/2026-12-26-fence-other-programs.md:37 | The open gaps (`/private/tmp` readable, `ps` arguments, `launchctl` starting a job outside the fence) are listed only in the report. The constitution puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The integration step or the conductor carries the three lines into `docs/DEBT.md`. The `launchctl` one deserves a test before a model runs through the route. |
| F4 | advisory | tests/test_nous_fence.py:36 | The `home` fixture deletes `UV_CACHE_DIR` and then pins it to uv's default cache. Under a gate that runs with its own cache, `write_export`'s `uv sync --frozen` may need the network, and a failure there is a transient, not a defect of the fence. | None needed now. If the gate shows a network failure in `test_the_real_form_runs_in_an_export_under_the_closed_home`, read it as transient. |

## Verdict

PASS

## Reviewer text

Still reviewing: the handoff, both ADRs, the patch, and the surrounding `cheap.py`, `worker_lane.py` and `test_nous_worker.py` are read; writing the findings now.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-26-fence-other-programs.md:25 | "No service is allowed, because no run has needed one" claims more than the builder saw. By the report's own line 30, no real-sandbox test ran in the builder's sandbox, so nothing yet shows that `uv run --frozen pytest`, the interpreter, or `git status` inside `tests/test_nous_worker.py:535` work under `(deny mach-lookup)`. The handoff's What 1 asks that the allow list be settled by runs. | Reword to say the empty allow list is settled by the gate's run of the acceptance check. If that run is red on a service lookup, add the named service as the handoff describes. |
| F2 | advisory | tests/test_nous_fence.py:97 | The `osascript` to Finder test has no counter-test, which the report admits. On a Mac where the launching terminal has no Automation grant, it passes on the old code too, so it is not red-first evidence. A hang past the probe's 60 s would also score as a failure of `ask`, not as a refusal. | Keep it as a live check. Record in the report that the rule's presence is carried by `test_only_the_fenced_profile_closes_other_programs`. |
| F3 | advisory | docs/audit/2026-12-26-fence-other-programs.md:37 | The open gaps (`/private/tmp` readable, `ps` arguments, `launchctl` starting a job outside the fence) are listed only in the report. The constitution puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The integration step or the conductor carries the three lines into `docs/DEBT.md`. The `launchctl` one deserves a test before a model runs through the route. |
| F4 | advisory | tests/test_nous_fence.py:36 | The `home` fixture deletes `UV_CACHE_DIR` and then pins it to uv's default cache. Under a gate that runs with its own cache, `write_export`'s `uv sync --frozen` may need the network, and a failure there is a transient, not a defect of the fence. | None needed now. If the gate shows a network failure in `test_the_real_form_runs_in_an_export_under_the_closed_home`, read it as transient. |

## Verdict

PASS

## Notes

- **Reviewed:** the patch with sha256 prefix `f45444c65129b112`, matching the `.sha` file. I ran nothing, so the red-before and green-after of the acceptance check rest on the gate's run. This PASS is on reading only.
- **Scope:** the diff touches three files, all inside the task's Outputs. `worker_lane.py` and `nous_worker.py` are unchanged, and that holds up: `worker_lane.py:290` passes `opened` only when the route is Nous, and `run_cheap` calls `write_fix` without it. The Ollama route and `--red` therefore keep the old environment and profile (What 5), and the last assertions of the two mocked tests check exactly that.
- **What 1 and 2:** the three rules sit after `(allow default)` and nothing later re-allows them. The pasteboard test uses a private, randomly named board, never touches or prints the general one, and has a counter-test with the rules removed. So does `open -Ra Calculator`.
- **What 3:** the real form runs green and red in an export made by `write_export` under a stand-in home. The red case asserts pytest's own output (`1 failed`, `assert (1 + 1) == 3`).
- **What 4:** the fenced run now gets an allow list matched with `fullmatch`, so `MY_PATH` and `PATH_KEY` do not pass. The only additions are `HOMELESS` and `session.uv_env`. The test asserts set equality, with `FMP_KEY` and `KGME_SESSION` left out.
- **Existing tests at risk:** the real-sandbox tests in `tests/test_nous_worker.py` that pass `opened` (lines 505 to 558) now run under the new rules and the narrowed environment. The most exposed is the `git status` inside the fenced pytest at line 535, if `git` resolves to the `/usr/bin` shim.
- **ADR-015:** new code has no comment, docstring, TODO or `shell=True`. Subprocesses are argument lists and there is no new dependency. `kgme/cheap.py` is 565 lines against the roughly 300 line rule, but that predates this diff, which adds three lines net.
- **Acceptance item 2** of the handoff (HANDOFF-0167 through the route) is the conductor's to judge at integration, not this task's.
