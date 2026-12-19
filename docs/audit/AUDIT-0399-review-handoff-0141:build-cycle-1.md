---
id: AUDIT-0399
type: report
status: final
handoff: HANDOFF-0141:build
author: codex
source: inferred
sources: ["HANDOFF-0141:build", "staged diff sha256 08a05458af32e1731aea87859aaec273868b81756554868464cb57beaa0e8f0c"]
tier: 2
created: 2026-12-18T23:38:26-08:00
period: 2026-12-18
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0141:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `08a05458af32e1731aea87859aaec273868b81756554868464cb57beaa0e8f0c`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 2 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | tests/test_land.py:641 | With the cap route gone, no test under `tests/` exercises the `check_caps` half of `land.close_findings` (`kgme/land.py:285`). A grep for `over the handoff cap` and `close_findings` in `tests/` returns nothing. The handoff asks for a route independent of the cap, so this is the cost of the fix and not a defect in it. | In the weekly review, consider a small unit test of `close_findings` with a body over the cap, written once HANDOFF-0133's body-only count is on main. |
| F2 | advisory | docs/audit/2026-12-18-red-close-test-holds-either-count.md:36 | The red-first evidence for What item 2 (1 failed, 58 passed under the old test; 59 passed under the new) came from a temporary autouse fixture that is not in the commit. It is stated live evidence and cannot be replayed from the diff. The handoff allows this ("says in the report how"). | None required. Acceptance item 2, the conductor's landing of HANDOFF-0133 on the merged tree, is the replayable proof. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | tests/test_land.py:641 | With the cap route gone, no test under `tests/` exercises the `check_caps` half of `land.close_findings` (`kgme/land.py:285`). A grep for `over the handoff cap` and `close_findings` in `tests/` returns nothing. The handoff asks for a route independent of the cap, so this is the cost of the fix and not a defect in it. | In the weekly review, consider a small unit test of `close_findings` with a body over the cap, written once HANDOFF-0133's body-only count is on main. |
| F2 | advisory | docs/audit/2026-12-18-red-close-test-holds-either-count.md:36 | The red-first evidence for What item 2 (1 failed, 58 passed under the old test; 59 passed under the new) came from a temporary autouse fixture that is not in the commit. It is stated live evidence and cannot be replayed from the diff. The handoff allows this ("says in the report how"). | None required. Acceptance item 2, the conductor's landing of HANDOFF-0133 on the merged tree, is the replayable proof. |

## Verdict

PASS

## Notes

I reviewed the patch with sha256 prefix `08a05458af32e173`, which matches the `.sha` file. I ran nothing: the sandbox is read-only, so the `make check` result and the builder's pytest counts are taken from the gate and the report, not confirmed here.

**What item 1 (a red route independent of the cap count) holds by reading.**
- `TOY` carries `tier: 2` (`tests/test_land.py:32`), so the replace to `tier: 4` takes effect.
- `lint_note` blocks any tier outside 2 and 3 with "tier must be the integer 2 or 3, got 4" (`kgme/lint.py:154-155`), and no cap is consulted.
- `close_findings` keeps blocking findings (`kgme/land.py:282-286`), `check_close` raises `RedClose`, and `run_land` prints "the close is not filed, lint is red: …" (`kgme/land_io.py:465`). Both substrings the test asserts are therefore present.
- Nothing in `land.py` or `land_io.py` reads `tier`, so the refusal cannot fire before the merge. `status: open` is untouched, so `closed_text` still produces the closed text that gets linted.

**What item 2 (green either way) holds by reading.**
- The test no longer sets `fx.settings["caps"]`, so the default 4,000-character handoff cap applies and the toy is far under it on either count.
- The second landing restores the file to `TOY`, which lints clean.

**Assertions after the refusal are unchanged:** the merge on `HEAD`, the handoff text as edited, the handoff tracked, no file in `done/`, nothing staged, the second landing closing with `status: done`, and outcomes `["error", "ok"]`.

**ADR-015 and ADR-016:**
- The removed `date` import had no other use in the file.
- The diff adds no dependency, no TODO, no `shell=True`, and its one subprocess call is an argument list.
- `pytestmark = pytest.mark.blocking` still gives the test its class.
- `tests/test_land.py` is well over the 300-line guide, but that predates this diff, which shortens it by one line.

**The report** (AUDIT-0398) is a handoff Output beyond this task's own; its id is unique in `docs/audit/` and its frontmatter fits the report schema. Its statement that `make check` runs at the gate is consistent with the sandbox limit.

Acceptance item 1 (`make check`) rests on the gate. Acceptance item 2 is the conductor's, after landing, as the handoff says.
