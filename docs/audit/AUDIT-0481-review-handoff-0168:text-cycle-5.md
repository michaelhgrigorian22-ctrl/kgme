---
id: AUDIT-0481
type: report
status: final
handoff: HANDOFF-0168:text
author: codex
source: inferred
sources: ["HANDOFF-0168:text", "staged diff sha256 f9730743af01c8292c65736af68b2a185c49c5170e0b1af9dff4ab0a20371435"]
tier: 2
created: 2026-12-26T01:25:55-08:00
period: 2026-12-26
review_cycle: 5
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0168:text, cycle 5

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `f9730743af01c8292c65736af68b2a185c49c5170e0b1af9dff4ab0a20371435`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222 | Still closed. `open_plain` stats the name through the folder descriptor without following links, and requires the same file, a regular file and one link before the `yield`. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-407; kgme/cheap.py; docs/audit/2026-12-25-nous-writes-code.md:57 | Files are still over the ADR-015 limit of about 300 lines. `kgme/cheap.py` is also over and grew in this task, but the report names only two files. The conductor ruled the split a follow-up. | Record all three in `docs/DEBT.md` and split them in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:36 | The cut of the command output is stated with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:56 | Declined and stated as a limit. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give a failed call its own error in `kgme/nous_send.py`. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285, 211; kgme/cheap.py:193-194 | `trim_output`, `check_model` and `check_places` touch disk without a `read_*` name. `unlink_file` is an effect outside the naming convention too. | Rename them with `nous_review.check_model`, and pass `home` into `check_places`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:51, 53, 58 | The standing gaps are still only in the report. Line 58 asks the conductor to add "the first two limits and the file sizes" to `docs/DEBT.md`. That leaves out the gap that `kgme land` does not know which model built a lane task, which the conductor ruled a follow-up. | At integration, the conductor adds the unfenced-route gap and the `kgme land` gap to `docs/DEBT.md`. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:65-66 | "How to check it" gives the task's acceptance command with its three files. | None. |
| F8 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:57 | The report says `kgme/worker_lane.py` has 403 lines. It has 407. | Write 407. |
| F9 | advisory | tests/test_nous_worker.py:526-544; kgme/worker_lane.py:298-302, 311-313 | No fence test runs `uv run --frozen pytest` with project discovery from under the closed home. A uv or interpreter failure there would read as red and spend rounds and a try. | Add that sandbox case. Until then, check that the first real run's output is a test failure and not a permission error. |
| F10 | advisory | kgme/cheap.py:219-224; docs/audit/2026-12-25-nous-writes-code.md:44, 49-58 | The profile opens with `(allow default)` and the fence adds only file rules. Model-written code may still reach processes outside the sandbox (`pbpaste`, `osascript`, `open`, possibly the Keychain service through `security`), and their output would be sent. I did not test any of these, and Limits does not mention them. | State it under Limits. In a follow-up, probe these and deny the `mach-lookup` and `appleevent-send` that uv and pytest do not need. |
| F11 | advisory | kgme/cheap.py:86, 244-245 | The environment filter is a list of denied names, and the output of model-written code is sent out. Names such as `OPENAI_KEY`, `FMP_KEY`, `GH_PAT` or a `DATABASE_URL` holding a password do not match it. I did not read the environment, so I do not know whether any such variable exists. ADR-015 keeps secrets in Keychain, not in variables. | In a follow-up, pass an allowlist (`PATH`, `HOME`, locale, temporary folder, the uv variables) on the Nous route. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/nous_worker.py:168-187; tests/test_nous_worker.py:195-222 | Still closed. `open_plain` stats the name through the folder descriptor without following links, and requires the same file, a regular file and one link before the `yield`. | None. |
| F2 | advisory | kgme/nous_worker.py:1-392; kgme/worker_lane.py:1-407; kgme/cheap.py; docs/audit/2026-12-25-nous-writes-code.md:57 | Files are still over the ADR-015 limit of about 300 lines. `kgme/cheap.py` is also over and grew in this task, but the report names only two files. The conductor ruled the split a follow-up. | Record all three in `docs/DEBT.md` and split them in a follow-up. |
| F3 | advisory, resolved | docs/audit/2026-12-25-nous-writes-code.md:36 | The cut of the command output is stated with both sizes and the marker line. | None. |
| F4 | advisory | kgme/nous_worker.py:375-377; docs/audit/2026-12-25-nous-writes-code.md:56 | Declined and stated as a limit. A first answer that `kgme/nous_send.py` cannot read counts as not started, so the two-try cap does not bound such runs. | In a follow-up, give a failed call its own error in `kgme/nous_send.py`. |
| F5 | cosmetic | kgme/nous_worker.py:265, 285, 211; kgme/cheap.py:193-194 | `trim_output`, `check_model` and `check_places` touch disk without a `read_*` name. `unlink_file` is an effect outside the naming convention too. | Rename them with `nous_review.check_model`, and pass `home` into `check_places`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:51, 53, 58 | The standing gaps are still only in the report. Line 58 asks the conductor to add "the first two limits and the file sizes" to `docs/DEBT.md`. That leaves out the gap that `kgme land` does not know which model built a lane task, which the conductor ruled a follow-up. | At integration, the conductor adds the unfenced-route gap and the `kgme land` gap to `docs/DEBT.md`. |
| F7 | cosmetic, resolved | docs/audit/2026-12-25-nous-writes-code.md:65-66 | "How to check it" gives the task's acceptance command with its three files. | None. |
| F8 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:57 | The report says `kgme/worker_lane.py` has 403 lines. It has 407. | Write 407. |
| F9 | advisory | tests/test_nous_worker.py:526-544; kgme/worker_lane.py:298-302, 311-313 | No fence test runs `uv run --frozen pytest` with project discovery from under the closed home. A uv or interpreter failure there would read as red and spend rounds and a try. | Add that sandbox case. Until then, check that the first real run's output is a test failure and not a permission error. |
| F10 | advisory | kgme/cheap.py:219-224; docs/audit/2026-12-25-nous-writes-code.md:44, 49-58 | The profile opens with `(allow default)` and the fence adds only file rules. Model-written code may still reach processes outside the sandbox (`pbpaste`, `osascript`, `open`, possibly the Keychain service through `security`), and their output would be sent. I did not test any of these, and Limits does not mention them. | State it under Limits. In a follow-up, probe these and deny the `mach-lookup` and `appleevent-send` that uv and pytest do not need. |
| F11 | advisory | kgme/cheap.py:86, 244-245 | The environment filter is a list of denied names, and the output of model-written code is sent out. Names such as `OPENAI_KEY`, `FMP_KEY`, `GH_PAT` or a `DATABASE_URL` holding a password do not match it. I did not read the environment, so I do not know whether any such variable exists. ADR-015 keeps secrets in Keychain, not in variables. | In a follow-up, pass an allowlist (`PATH`, `HOME`, locale, temporary folder, the uv variables) on the Nous route. |

## Verdict
PASS

## Notes
- **Reviewed:** `logs/scratch/review-handoff-0168-text.patch`, sha256 prefix `f9730743af01c829`, which matches the `.sha` file.
- **Not run:** I ran no tests, `make check` or sandbox cases, so red-before and green-after rests on the gate and the report.
- **Acceptance item 2:** no real Nous model has run yet, and the report says so. HANDOFF-0167 through this lane is still the conductor's to judge.
- **Before the first run:** `kgme.toml` needs `nous = "code"` under `[providers]`. The report states this, and the file is Michou's to change.
- **Coverage of the handoff's tests:** each listed test has a case. The "old text stands twice" refusal is tested on `write_edits` alone, and the next-round message is covered through the other refusal cases.
