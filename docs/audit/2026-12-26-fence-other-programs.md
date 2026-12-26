---
id: AUDIT-0482
type: report
status: final
handoff: HANDOFF-0169
author: claude-code
source: inferred
sources: ["HANDOFF-0169", "AUDIT-0480", "AUDIT-0481", "kgme/cheap.py", "tests/test_nous_fence.py"]
tier: 2
created: 2026-12-26T01:45:00-08:00
period: 2026-12-26
---

# HANDOFF-0169: the fence of the Nous route closes other programs

All in `run_red` of `kgme/cheap.py`, and only when it is given places to open, which only the Nous route does. The Ollama route and `--red` stay as they were. `kgme/worker_lane.py` and `kgme/nous_worker.py` needed no change.

## What changed
- **Other programs:** three rules, `(deny mach-lookup)`, `(deny appleevent-send)` and `(deny lsopen)`. No service is allowed, because no run has needed one, so there is no allow list in the code. The clipboard is a service, so it is closed with them.
- **Environment:** the run gets `PATH`, `HOME`, `USER`, `LANG`, the `LC_` names, `TMPDIR` and `TZ`, plus the four KGME sets: `GIT_CONFIG_GLOBAL`, `UV_NO_CONFIG`, `UV_NO_SYNC` and `UV_CACHE_DIR`. No `KGME_` name passes.

## Tests, in `tests/test_nous_fence.py`
- **Red first, then green, in the builder's sandbox:** the list of variables, with a made-up `FMP_KEY`, and the three rules in the fenced profile only.
- **Run only by the review's gate,** since one macOS sandbox cannot start inside another: the other four. They failed in the builder's sandbox too, but for that reason, so they are not shown red against the old code.
  - A private pasteboard with a random name gives no text behind the fence, and gives it with the three rules taken out. The general clipboard is never touched, and `pbpaste` has no test, as the conductor asked.
  - `open -Ra Calculator` finds nothing behind the fence, and finds it with the rules taken out.
  - `osascript` gets no answer from Finder. This has no counter-test, because without the fence it could raise a permission window on Michou's screen.
  - `uv run --frozen pytest -q` on a small green and a small red file, in a full export of this repository made by `write_export`, under a stand-in home that the fence closes.
- **The conductor's own run,** on this Mac at 01:20 with the same rules, also saw `security list-keychains` list nothing where it had listed two.

## What the fence still leaves open
- The system's folders and the temporary ones stay readable, and the temporary ones writable. A private file another program leaves in `/private/tmp` can be read.
- Not tested: whether `ps` shows the arguments of other processes, and whether `launchctl` can start a job outside the fence.
- An acceptance command that needs a macOS service, or a variable not in the list, cannot go green on this route.

## How to check it
`uv run --frozen pytest -q tests/test_nous_fence.py tests/test_nous_worker.py`, outside any sandbox.

## How to remove it
Delete `OTHER_PROGRAMS` and `PASSED_NAME` with their two uses in `run_red`, and the test file.
