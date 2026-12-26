---
id: HANDOFF-0159
type: handoff
created: 2026-12-25T17:15:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T17:40:36-08:00
report: docs/audit/2026-12-25-file-without-suffix.md
depends_on: []
---

# Proposal 0159: a builder can commit a file whose name has no suffix

## Why
`is_folder` in `kgme/session_logic.py` calls every Outputs entry with no suffix a folder. So a builder whose handoff names `Makefile` is given `git add -- Makefile/*`, and the plain file is refused. On 2026-12-25 this stopped HANDOFF-0157, whose whole point is one line of the `Makefile`.

## What
1. **A short fixed list of file names with no suffix,** `Makefile` alone today, is read as files. The match is exact and on the last part of the path.
2. **Everything else stays as it is:** an entry that ends with `/` is a folder, and any other name with no suffix is a folder. The disk is never consulted, since an Output may not exist yet.
3. **The rule given for it names that one path,** in both forms, for `git add`, `git commit --only` and edits, like any other file.

## Tests, red first
- `Makefile` in Outputs: the exact `git add` and `git commit --only` are allowed, and `Makefile/x` is not.
- `kgme/checks` and `kgme/checks/` are still folders. `Makefile/` is a folder.
- `makefile`, `Makefile2` and `xMakefile` are not on the list.
- A handoff that does not name `Makefile`: adding it is refused as today.

## Outputs
- `kgme/session_logic.py`
- `tests/test_outputs_no_suffix.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The builder of HANDOFF-0157 stages and commits its `Makefile` with no refusal. (judge: conductor)

## Needs from Michou
Nothing. It touches a safety file, so it lands on two PASSes.
