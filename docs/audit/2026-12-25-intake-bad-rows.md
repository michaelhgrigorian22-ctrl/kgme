---
id: AUDIT-0485
type: report
status: final
handoff: HANDOFF-0167
author: claude-code
source: inferred
sources: ["HANDOFF-0167", "HANDOFF-0154", "AUDIT-0430", "kgme/intake.py", "kgme/intake_extract.py", "kgme/intake_file.py", "tests/test_intake_rows.py"]
tier: 2
created: 2026-12-26T02:18:35-08:00
period: 2026-12-25
---

# HANDOFF-0167: intake survives a bad row and a long subject

A ledger row that does not parse no longer stops `kgme intake`: it is skipped, counted and named in the list. A mail whose subject line is over 2,000 characters is refused before it is parsed. This was the first real task of the cheap lane, and the cheap model's code needed one layout fix.

## Who wrote what

| Part | Author |
|---|---|
| `tests/test_intake_rows.py`, committed before the code | Opus |
| `kgme/intake.py`, `kgme/intake_extract.py`, `kgme/intake_file.py` | deepseek/deepseek-v4.1-flash-1214, through the Nous route |
| one layout fix, this report | Opus (`claude-opus-5-6`) |

## The run
The conductor gave these numbers; they were not measured again here, except the tests.

| Measure | Value |
|---|---|
| Tries | 1 |
| Rounds | 2 |
| Time | 105 seconds |
| Tokens | 55,382 |
| New tests | 124 of 124 green, run again after the layout fix |

The 155 earlier intake tests are green too.

## Layout lines changed
One. In `restore`, `kgme/intake_file.py`, the call to `restore_notes` was 101 characters long and the limit is 100. It is now wrapped over three lines. `ruff check` and `ruff format --check` then pass on the whole repository. No other line of the model's code was changed.

## What the first round got wrong
Not known here. The first round's code and test output were not in this workspace, and the tests alone do not show which of them it failed.

## Rulings the handoff does not state
The conductor made two, and the committed tests hold them:
- A due time needs a T and an offset. The handoff accepts anything `datetime.fromisoformat` reads.
- A bad row for an item that is unknown, settled or already restored is not counted.

## Faults seen
None in what the code does. One remark on style: `list_lines` tests `skipped` in two nested `if`s where one would do.

## How to check it
`uv run --frozen pytest -q tests/test_intake_rows.py`
