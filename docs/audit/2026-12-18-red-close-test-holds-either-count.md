---
id: AUDIT-0398
type: report
status: final
handoff: HANDOFF-0141
author: claude-code
source: inferred
sources: ["HANDOFF-0141", "HANDOFF-0133", "HANDOFF-0134", "ADR-016", "ADR-023", "kgme/land.py", "kgme/caps.py", "kgme/lint.py", "tests/test_land.py"]
tier: 2
created: 2026-12-18T23:40:00-08:00
period: 2026-12-18
---

# HANDOFF-0141: the land test of a red close holds whichever way the cap counts

Built on `crew/HANDOFF-0141/build`, cut from `main` at `9f0648a`. Changed: `tests/test_land.py` only. No change to `kgme/caps.py`, `kgme/lint.py`, `kgme/land.py` or `kgme/land_io.py`.

## The defect
`test_a_close_that_turns_lint_red_keeps_the_merge_and_the_handoff_open` turned the close red by setting the handoff cap to `len(TOY) + 10` and adding one character to the handoff. On that budget, only the close's two added fields (`completed:` and `report:`) took the text over the cap. Once HANDOFF-0133 makes the cap count the body only, those fields stop counting. The close then succeeds and the test fails at `assert code == 1`.

## The change
- The handoff in the main checkout is rewritten with `tier: 4` in place of `tier: 2`. `close_findings` runs `lint.lint_files` over the closed text. The schema check always blocks that field with "tier must be the integer 2 or 3". The cap does not take part, so how it counts makes no difference.
- The test no longer sets `fx.settings["caps"]`. The `date` import is gone, since nothing else used it.
- The refusal assertion now reads `"lint" in out and "tier must be the integer 2 or 3" in out`.
- Every assertion after the refusal is kept unchanged: the merge on `HEAD`, the handoff text left as edited, the handoff tracked, no file in `done/`, nothing staged, a second landing that closes with `status: done`, and outcomes `["error", "ok"]`.
- Before the second landing, the handoff is written back to `TOY`, the fix a person would make. Before, the cap setting was deleted instead.
- The ADR-016 class marker (`pytestmark = pytest.mark.blocking`) is unchanged.

## Red first, then green, under the body-only count
The body-only count was patched in from inside the test file. I added a temporary autouse fixture to `tests/test_land.py`. It monkeypatched `kgme.caps.check_caps` and `kgme.land.check_caps`, the name `land.py` imports, with a wrapper. The wrapper drops any file whose body is within its cap, where the body is the text after the closing `---` of the frontmatter. It passes the rest to the original `check_caps`, so the finding's class still comes from the full text's `created:`. The command was `uv run --frozen pytest -q tests/test_land.py` each time:

1. Old test, body-only count: **1 failed, 58 passed**. The failure was the red-close test at `assert code == 1`: "landed … filed 1 audit(s), the handoff in done/". This is the merged-tree failure.
2. New test, body-only count: **59 passed**.
3. Fixture removed, so the cap counts as it does on main tonight, and the new test: **59 passed**.

The temporary fixture is not in the commit. The other ways to patch it in (a scratch plugin, `python -c`) were refused by the session's allow list. The test file was the route left inside the Outputs.

## Acceptance
- `uv run --frozen pytest -q tests/test_land.py`: 59 passed.
- `make check` is run at the review gate, outside the sandbox. Its result is in the review audit.
- The landing of HANDOFF-0133 on the merged tree is for the conductor, once this lands.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Use a schema finding (`tier`) as the red route instead of another cap budget | 1 | 0.1 | 0.1 | no |
| Restore the handoff to `TOY` before the second landing | 1 | 0.1 | 0.1 | no |
