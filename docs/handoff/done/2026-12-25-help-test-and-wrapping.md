---
id: HANDOFF-0162
type: handoff
created: 2026-12-25T19:36:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T19:46:16-08:00
report: docs/audit/2026-12-25-help-test-and-wrapping.md
depends_on: []
---

# Proposal 0162: the help test does not depend on where a line wraps

## Why
On 2026-12-25 HANDOFF-0155 passed two reviews and did not land. `make check` was red on the merged tree at one test, `test_a_direct_command_without_an_epilog_still_shows_in_the_help`. `argparse` wraps the help at the terminal's width and may break a word after a hyphen. HANDOFF-0155 adds one line to the help, which moves the break into the middle of `zz-quiet`. The test joins lines with a space, so it reads `zz- quiet`. Any new command can do this again.

## What
1. **`read_help` in `tests/test_commands.py` reads help that is not wrapped,** by giving the parser a very wide terminal for that call only.
2. **A test proves it:** with command lines of several lengths before it, a hyphenated name is always found whole. It is red on the old helper.
3. **The same flaw elsewhere:** any other test that looks for a hyphenated word in wrapped help is fixed the same way, or the report says there is none.

No assertion is loosened, and no code outside `tests/` changes.

## Outputs
- `tests/test_commands.py`
- one report under `docs/audit/`

## Acceptance test
1. `uv run --frozen pytest -q tests/test_commands.py` passes.
2. `make check` passes.
3. HANDOFF-0155 lands with its branch unchanged. (judge: conductor)

## Needs from Michou
Nothing.
