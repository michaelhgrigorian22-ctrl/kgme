---
id: AUDIT-0484
type: report
status: final
handoff: HANDOFF-0169:fence
author: codex
source: inferred
sources: ["HANDOFF-0169:fence", "staged diff sha256 f45444c65129b112712248fb8e19be727e6bc690ebce2163ff544ccfc060731c"]
tier: 2
created: 2026-12-26T02:00:53-08:00
period: 2026-12-26
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0169:fence, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `f45444c65129b112712248fb8e19be727e6bc690ebce2163ff544ccfc060731c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-26-fence-other-programs.md:25 | Still open. "No service is allowed, because no run has needed one" claims more than the builder's runs showed. Line 30 says the real-sandbox tests did not run there, so those runs do not show that the interpreter, uv or git work under `(deny mach-lookup)`. What 1 asks that the allow list be settled by runs. | Reword to say the empty allow list is settled by the gate's run of the acceptance check. If that run fails on a service lookup, add the named service as the handoff describes. |
| F2 | advisory | tests/test_nous_fence.py:97 | Still open. The `osascript` to Finder test has no counter-test. Where the launching terminal has no Automation grant it can pass on the old code, so it is not red-first evidence. A probe timeout would also count as a failure of `ask`, not as a refusal. | Keep it as a live check. Record in the report that `test_only_the_fenced_profile_closes_other_programs` is what proves the rule is present. |
| F3 | advisory | docs/audit/2026-12-26-fence-other-programs.md:37 | Still open. The known gaps (`/private/tmp` readable, `ps` arguments, `launchctl`) are listed only in the report. The constitution puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The integration step or the conductor carries them into `docs/DEBT.md`. Test the `launchctl` one before a model runs through the route. |
| F4 | advisory | tests/test_nous_fence.py:36 | Still open. The fixture pins `UV_CACHE_DIR` to uv's default cache. A gate that runs with its own cache may need the network for `uv sync --frozen` in `write_export`. | None needed now. Read a network failure there as transient. |
| F5 | advisory | tests/test_nous_fence.py:102 | The real-form test closes only a stand-in home. `run_red` builds the fence from `Path.home()`, which follows the fixture's `HOME`, so the real home stays readable during the run. uv and its Python folder then sit outside the closed tree, and the test never shows that the re-allow from `read_run_places` is enough for `uv run --frozen pytest` when the real home is closed. A gap there would turn a real task red (it fails closed, with no leak), which is the failure AUDIT-0480 F9 wanted a test to catch. | For this test only, leave the real `HOME` in place for the `run_red` calls and keep the export under `tmp_path`. Otherwise the conductor's HANDOFF-0167 run (Acceptance test 2) is the first evidence with the real home closed. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | docs/audit/2026-12-26-fence-other-programs.md:25 | Still open. "No service is allowed, because no run has needed one" claims more than the builder's runs showed. Line 30 says the real-sandbox tests did not run there, so those runs do not show that the interpreter, uv or git work under `(deny mach-lookup)`. What 1 asks that the allow list be settled by runs. | Reword to say the empty allow list is settled by the gate's run of the acceptance check. If that run fails on a service lookup, add the named service as the handoff describes. |
| F2 | advisory | tests/test_nous_fence.py:97 | Still open. The `osascript` to Finder test has no counter-test. Where the launching terminal has no Automation grant it can pass on the old code, so it is not red-first evidence. A probe timeout would also count as a failure of `ask`, not as a refusal. | Keep it as a live check. Record in the report that `test_only_the_fenced_profile_closes_other_programs` is what proves the rule is present. |
| F3 | advisory | docs/audit/2026-12-26-fence-other-programs.md:37 | Still open. The known gaps (`/private/tmp` readable, `ps` arguments, `launchctl`) are listed only in the report. The constitution puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The integration step or the conductor carries them into `docs/DEBT.md`. Test the `launchctl` one before a model runs through the route. |
| F4 | advisory | tests/test_nous_fence.py:36 | Still open. The fixture pins `UV_CACHE_DIR` to uv's default cache. A gate that runs with its own cache may need the network for `uv sync --frozen` in `write_export`. | None needed now. Read a network failure there as transient. |
| F5 | advisory | tests/test_nous_fence.py:102 | The real-form test closes only a stand-in home. `run_red` builds the fence from `Path.home()`, which follows the fixture's `HOME`, so the real home stays readable during the run. uv and its Python folder then sit outside the closed tree, and the test never shows that the re-allow from `read_run_places` is enough for `uv run --frozen pytest` when the real home is closed. A gap there would turn a real task red (it fails closed, with no leak), which is the failure AUDIT-0480 F9 wanted a test to catch. | For this test only, leave the real `HOME` in place for the `run_red` calls and keep the export under `tmp_path`. Otherwise the conductor's HANDOFF-0167 run (Acceptance test 2) is the first evidence with the real home closed. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **What I reviewed:** the staged patch with sha256 prefix `f45444c65129b112`, matching the `.sha` file beside it. I did not recompute the hash, and I ran no tests.
- **Code:** the only production change is in `run_red` in `kgme/cheap.py`.
  - With `opened` empty (the Ollama route and `--red`), the environment and profile are the same as before.
  - With `opened` set, only the listed names pass. `HOMELESS` and `session.uv_env` then add the four variables KGME sets itself.
  - The three deny rules come after `(allow default)`, and no later rule re-allows them.
- **Unchanged Outputs:** `kgme/worker_lane.py`, `kgme/nous_worker.py` and `tests/test_nous_worker.py` are not in the diff. The existing wiring already passes `opened` on the Nous route only.
- **Still to be shown by the gate:** four of the six new tests need a real sandbox. The pasteboard, `open`, Finder and real-form results are therefore unproven until the acceptance check is green outside any sandbox. The same run has to show that the existing fenced tests in `tests/test_nous_worker.py` survive `(deny mach-lookup)`.
- **Outside this task's wording:** the profile still starts from allow for things like signalling other processes and POSIX shared memory. The handoff names service lookups, Apple events and opening applications, so I have not raised these as findings. They could go into the same `docs/DEBT.md` entry as F3.
- **File size:** `kgme/cheap.py` was already well over ADR-015's limit of about 300 lines, and this diff adds only a few lines.
