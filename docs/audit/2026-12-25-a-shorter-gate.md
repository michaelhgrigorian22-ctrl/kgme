---
id: AUDIT-0410
type: report
status: final
handoff: HANDOFF-0145
author: claude-code
source: inferred
sources: ["HANDOFF-0145", "AUDIT-0384", "ADR-015", "ADR-016", "ADR-034", "kgme/gate.py", "kgme/gate_run.py", "kgme/review_io.py", "kgme/review_run.py", "kgme/crew.py", "kgme/crew_io.py", "tests/test_gate_run.py", "tests/test_width.py"]
tier: 2
created: 2026-12-25T14:50:00-08:00
period: 2026-12-25
---

# HANDOFF-0145, items 2 to 6: a shorter gate and a width with limits

Built on `crew/HANDOFF-0145/gate`. Item 1 is another builder's and is not here.

**The same tests ran in 291 to 442 seconds instead of 1,057 to 1,315,** on a machine three other builders were using. Three runs in a row had the same number of failures in each test file as the serial line. Nothing changes for `make check` until the conductor puts in the check line below. The final timings on a quiet machine are pending.

## Where the time goes
- **AUDIT-0384 measured 9.6 minutes a check,** over 34 full gates.
- **No single slow test explains it.** Outside the sandbox waits named below, the longest test took 25 seconds of 1,057. The rest is spread over 1,799 tests, and the longest of them build git repositories and start commands: the landing, undo, crew-resume, merge and commit tests, at 2 to 9 seconds each.
- **They mostly wait on their own processes,** which is why running them side by side helps.
- The other steps of `make check` (ruff, lint, mods, hook errors) were not timed apart.

## Timings so far
12 processors. Load is the one-minute average at the start and end of the run, except where a range is given.

| Run | Tests | Result | Seconds | Load |
|---|---|---|---|---|
| Serial 1 | 1,799 | 88 failed, 40 errors, 1,671 passed | 1,057 | about 8 to 12 |
| Serial 2 | 1,844 | 88 failed, 40 errors, 1,716 passed | 1,315 | 9 to 21 during the run |
| Parallel 1, 6 workers | 1,847 | 88 failed, 40 errors, 1,719 passed | 442 | 12.0 to 12.8, up to 21 |
| Parallel 2, 6 workers | 1,847 | 88 failed, 40 errors, 1,719 passed | 334 | 9.2 to 16.4, up to 18 |
| Parallel 3, 6 workers | 1,847 | 88 failed, 40 errors, 1,719 passed | 347 | 9.4 to 9.8, up to 18 |
| Parallel 4, 6 workers, after the first review | 1,852 | 90 failed, 40 errors, 1,722 passed | 291 | 4.8 to 8.8, up to 13 |

- **The totals differ only by tests this build added** while measuring: 45, 48, then 53. No test was dropped.
- **The two extra failures of parallel 4 were a real fault in this build,** an import the toolbox does not allow. They failed the same way one at a time, and are fixed.
- **The 88 failures and 40 errors are this builder's sandbox,** which refuses the main checkout's test ledger, local ports, `ps` and new `uv` environments. They were there before any change. Outside it the check is expected to be green; the review's gate shows that for the serial line.
- **So nobody has yet seen those 128 tests pass side by side.** The conductor's first run of the new line outside the sandbox is that proof, and it should be green three times before the line replaces the old one.
- **About 165 seconds of each run are three tests waiting out a deadline** that the sandbox makes them miss: one in `test_merge.py` (121 s), one each in `test_sync.py` and `test_sync_guards.py` (22 s). That cause is read from the code, not proved.
- Serial 2 shared the machine with parallel 1 and an earlier traced run, so all are slower than they would be alone. Between parallel 1 and 2 six sync tests left the alone list.
- The builder's level allows no direct `python` command, so these runs called `gate_run.main` from a scratch pytest file, with the default arguments. `python -m kgme.gate_run` itself was not started as a command here.

**Four minutes is not shown yet.** In the table the parallel line is 2.4 to 4.5 times faster. Applied to AUDIT-0384's 9.6 minutes, that puts a full check at about 2.1 to 4.0 minutes. The slow end sits on the target, so item 3 depends on the quiet timings.

## What works now
1. **`python -m kgme.gate_run`** collects the tests once, deals them to six separate pytest processes in small batches, slow files first, then runs the alone list in one process. Standard library only.
2. **A test is never lost.** A worker that dies or hangs fails the test it was in, and the tests after it go to a new worker. A test no worker reported counts as failed.
3. **A documents-only diff** (`.md` files under `docs/` or `memory/`, except `memory/templates/`) runs lint and the document tests. One other file beside it runs everything. So does a document test that no longer exists. Only a review asks for this; `kgme land` and the crew's trial always run the whole suite. The gate note then says `scope=documents`: a PASS after it can land, and the crew's trial never reuses it as a full gate.
4. **The gate note carries `seconds=`** for the whole `make check`.
5. **`[crew] parallel` is a ceiling.** Before each start the crew checks free memory and the length of the last green full gate. With no room it prints the reason once, waits up to an hour, then stops with "run it again to continue", recorded as blocking (ADR-016, an exhausted wait). The wait is as long as a gate stays recent, so one long gate alone never stops a crew.
6. **Tasks now build at the same time.** Before this, `parallel` above 1 still built one task after another. Merge gates and integration still run one at a time, in plan order.

## For the conductor to put in
The check line, in place of the pytest line of `check` in the `Makefile`:

```
	uv run python -P -m kgme.gate_run $(if $(GATE_SCOPE),--scope $(GATE_SCOPE)) -- pytest -q tests -m "not agents" --ignore-glob="tests/test_design_*.py"
```

The keys for `kgme.toml`. All are optional; the values shown are the defaults:

```
[gate]
workers = 6              # default: half the processors, 2 to 6
timeout_seconds = 1500   # for one batch
# alone, slow, document_tests: lists of folders, files or file::test; defaults in kgme/gate.py

[crew]
min_free_gb = 0          # free memory needed per task starting now; 0 is no limit
max_gate_seconds = 0     # no start while the last full gate took longer; 0 is no limit
gate_window_minutes = 60 # an older gate is ignored
room_wait_minutes = 60   # how long to wait for room; keep it at least gate_window_minutes
```

**Both limits are off until they are set,** so `parallel` should stay at 1 until then.

## Pending, by the conductor's ruling
- **The quiet timings:** three runs with the old line and three with the new one, outside the sandbox. If the new line takes over four minutes, item 3 is to be built.
- **One to four gates side by side,** and the ceiling that follows. Proposed rule: `parallel` is the most gates that each still finish under four minutes, `max_gate_seconds` is 1.5 times the time at that width, and `min_free_gb` is the memory one gate used. No number is proposed, because none was measured.

## Choices to know about
- **Item 3 is not built.** It is for a missed target, and the target is not yet measured.
- **Six workers, not twelve,** because other builders share the machine. Other counts were not tried.
- **The scope travels in an environment variable, `GATE_SCOPE`,** because a test pins the exact arguments of `make check`. It is removed before any test starts.
- **Some tests take a new name every time they are collected.** The first full run failed 32 tests for that reason, so workers now pick a test by its place among its variants. The `alone`, `slow` and `document_tests` lists therefore name a test, not one variant of it.
- **The alone list holds the tests that share a folder or port, or time something:** the policy canaries, the hook and guard tests, the server tests and a few sync tests. It was built from a trace of files, commands and ports, so a test that shares something the trace did not see could still clash.
- **Free memory is what `vm_stat` calls free, inactive and speculative.** If a limit is set and memory cannot be read, no task starts.

## Gaps
- **Files over ADR-015's 300 lines:** `kgme/gate_run.py` (330), `kgme/crew.py` (461) and `kgme/crew_io.py` (1,298); the last two were over before. `gate_run.py` holds both the pytest plugin and the runner, with one recorder object shared by the plugin's hooks. The Outputs name no file to split it into. A follow-up should move the plugin to its own module and list the sizes in `docs/DEBT.md`.
- **Building two real tasks at once has only been tested with stand-in builders.**
- **Stopping a crew while two tasks build** leaves those tasks' loops closed as ended or halted, class blocking, where a single task's stop is recorded as transient. From the code, the next run decides by the workspace record, which stays open, so it picks the tasks up again. That has not been tried with a real loop.

## How to check it
`uv run pytest -q tests/test_gate_run.py tests/test_width.py`
