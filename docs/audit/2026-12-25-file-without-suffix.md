---
id: AUDIT-0433
type: report
status: final
handoff: HANDOFF-0159
author: claude-code
source: inferred
sources: ["HANDOFF-0159", "HANDOFF-0157", "ADR-016", "ADR-034", "kgme/session_logic.py", "kgme/adapters/claude.py", "kgme/loop_outputs.py", "kgme/checks/outputs.py", "kgme/checks/plan.py"]
tier: 2
created: 2026-12-25T17:30:00-08:00
period: 2026-12-25
---

# HANDOFF-0159: a builder can commit a file whose name has no suffix

A builder whose Outputs name `Makefile` is now allowed to stage, commit and edit that one file. Only `kgme/session_logic.py` changed, and no other file needs to. HANDOFF-0157's own builder has not been run again; that check is the conductor's.

## What changed
`FILES_WITHOUT_SUFFIX` in `kgme/session_logic.py` holds `Makefile` alone, and `is_folder` answers "file" when the text after the entry's last `/` is on it.

| Entry | Read as |
|---|---|
| `Makefile`, `kgme/Makefile` | a file |
| `Makefile/`, `Makefile/.`, `Makefile/x` | a folder, as before |
| `makefile`, `Makefile2`, `xMakefile`, `LICENSE`, `kgme/checks` | a folder, as before |

The disk is never read.

## What a builder gains
For an Outputs list that names `Makefile`, these five rules replace the five folder ones. `<ws>` is the workspace's absolute path.

- `Edit(/<ws>/Makefile)`
- `Bash(git add -- Makefile)` and `Bash(git add -- <ws>/Makefile)`
- `Bash(git commit --only Makefile -m *)` and `Bash(git commit --only <ws>/Makefile -m *)`

The edit rule has only the absolute form, as for every other file. The sandbox's writable path was already `<ws>/Makefile` and is the same. A list without `Makefile` renders no rule that names it.

## Every caller of `is_folder`

| Where | Same answer needed? |
|---|---|
| `render`, `kgme/session_logic.py` | Yes. It writes the rules, and has the new answer. |
| `request`, `kgme/adapters/claude.py` | Yes. It tells the builder its commands, and calls the same function, so the two agree. |

`kgme/session.py` and `kgme/cheap.py` reach it only through `render`. The cheap lane passes no Outputs.

## Every other place that tells a file from a folder

| Where | How it decides | Same answer needed? |
|---|---|---|
| `BARE_NAMES`, `kgme/loop_outputs.py` | a fixed list, `Makefile` alone | Yes, and it agrees. It keeps `Makefile` when Outputs are read. A test fails if a name is added there and not here. |
| `is_inside`, `kgme/loop_outputs.py` (the guard and the merge gate) | no decision: the entry itself or anything under it | No. `Makefile` is already inside. |
| `is_folder`, `kgme/checks/outputs.py` | a trailing `/`, or files found under it in the tree | No. It checks finished work, where the tree is known, and reads `Makefile` as a file. |
| `located`, `kgme/checks/plan.py` | a known suffix, or a trailing `/` | No. It picks paths out of a command or description. It skips `Makefile`, so a plan that names a missing one is not warned about. No permission depends on it. |
| `_overlap` and `is_forbidden_path`, `kgme/crew.py` | no decision: compares whole paths | No. |
| `read_seeds`, `kgme/atlas_slice.py` | a trailing `/` | No. `Makefile` is matched as an exact path. |
| `read_slice`'s `--around` paths, `kgme/atlas_read.py` | the disk | No. They exist already and grant nothing. |
| `read_entry`, `kgme/commit_io.py` | the disk | No. It is the conductor's commit of files that exist. |
| `lane_paths`, `kgme/merge_rules.py`; `kgme/toolbox_read.py`; `repository_path`, `kgme/coherence.py` | a trailing `/`; the last also has its own list of root files, with `Makefile` on it | No. None reads Outputs. |
| the Codex builder, `kgme/adapters/codex.py` and `kgme/crew_io.py` | no decision: git is given the Outputs as written | No. It never had this fault. |
| `edit_rule` in `tests/policy/test_settings_rules.py` and `tests/test_live_config.py` | a suffix | Not today. It reads `human_paths`, which holds no `Makefile`. If one is added, both copies would expect a folder rule for it. |

The remaining uses of a suffix in `kgme/` and `cockpit/` ask what type a known file is, such as `.md` or `.py`, not whether it is a folder.

## Known limits
- **`is_folder`'s docstring still says "or has no suffix"** and does not mention the list. It was left as it is, under ADR-034 and the build's instruction to leave existing ones.
- **Another name with no suffix needs a line of code,** by design. At the top level it needs one in `BARE_NAMES` too, or the Outputs parser drops it.

## How it was tested
`tests/test_outputs_no_suffix.py` renders the committed `loose.json` and matches real commands against the rules, in the relative and absolute forms, with `Makefile` in the Outputs and without it. Six of its 18 cases failed on the old code. The other 12 hold what must not change, and passed before and after.

In the builder's sandbox one existing test fails, `test_start_runs_the_builder_as_its_own_group_with_the_request_on_stdin` in `tests/test_adapters.py`, because the sandbox refuses `ps`. The full gate runs outside the sandbox, in the review.

## How to check it
`uv run --frozen pytest -q tests/test_outputs_no_suffix.py`

## How to remove it
Delete `FILES_WITHOUT_SUFFIX`, the two lines of `is_folder` that use it, and `tests/test_outputs_no_suffix.py`. A builder is then refused `Makefile` again.
