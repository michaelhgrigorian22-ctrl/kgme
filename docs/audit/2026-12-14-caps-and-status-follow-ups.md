---
id: AUDIT-0375
type: report
status: final
handoff: HANDOFF-0130
author: claude-code
source: inferred
sources: ["HANDOFF-0130", "AUDIT-0353", "AUDIT-0358", "HANDOFF-0122", "ADR-015", "ADR-016", "ADR-023", "ADR-034", "kgme/lint.py", "kgme/caps.py", "kgme/vault.py", "kgme/status.py", "kgme/status_io.py", "kgme/cli.py", "kgme/cli_parser.py", "kgme/land.py", "kgme/land_io.py", "tests/test_caps.py", "tests/test_status.py"]
tier: 2
created: 2026-12-14T19:54:31-08:00
period: 2026-12-14
---

# HANDOFF-0130: the follow-ups to caps and the generated STATUS

Built on `crew/HANDOFF-0130/build`, cut from `main` at `a95e993`. Items 1 to 7 are in one diff of nine files, committed one file per commit after the review.

## What changed
1. **Caps have their own module.** `CAPS_DEFAULT`, `Caps`, `read_caps`, `cap_kind`, `check_caps` and their helpers moved unchanged from `kgme/lint.py` to `kgme/caps.py`, which imports `Finding` and `_is_instant` from lint. Lint does not import caps. Callers in `kgme/cli.py`, `tests/test_caps.py` and `tests/test_status.py` now import from `kgme.caps`. With the caps code gone, lint was 313 lines. Five multi-line `add(...)` and `Finding(...)` calls were folded into a message variable plus one call. The signature of `lint_note` was joined onto one line, and the retention check became a single `if`. This brings lint to 299 lines with the same findings and messages (`tests/test_lint.py`, `test_lint_tracks.py`, `test_lint_scope.py` and `test_live_config.py` are green). No docstring or comment was changed.
2. **The status reads have their own module.** `read_open_handoffs`, `read_heads`, `read_status`, `write_status` and `run_status` moved to `kgme/status_io.py`, and `kgme/status.py` is now pure: it has no I/O imports. The path of STATUS is resolved by `paths.resolve(status.STATUS_PATH, base)`. `kgme/paths.py` is not an Output and `kgme.toml` has no key for STATUS, so the file name stays a constant. An unreadable handoff prints `kgme status: skipped <file>, it cannot be read: <error>`. A failed git call prints `kgme status: git <verb> failed: <git's message>`. Each is one line on stderr.
3. **A failed dating call in a checkout stops lint.** `vault.read_skill_created` raises `CalledProcessError` when `git log` fails and `git rev-parse --verify HEAD` succeeds. `kgme lint` then prints `kgme lint: git could not date the skills: <git's message>` and exits 2. Outside a checkout, or in a repository with no commit yet, the result is still `{}`, so every skill counts as created now.
4. **A moved skill keeps its first date.** The log is now `git log --reverse -M --diff-filter=AR --name-status -- skills`. The pure parser `caps.skill_dates` takes the earliest `A` for each path, and an `R old new` line hands the date of `old` on to `new`.
5. **Fixed widths.** An open-handoff row and a landing row are cut to `ROW_CHARS` (140), and a wait row to `WAIT_CHARS` (160), each ending in `…` when cut. `WORST_CHARS` is computed from these widths: the fixed lines, plus `(OPEN_SHOWN+1)·(ROW_CHARS+1)`, plus `(WAITS_SHOWN+1)·(WAIT_CHARS+1)`, plus `LANDINGS·(ROW_CHARS+1)`. By my count from the constants that is 5,665, under the reader cap of 6,000. To fit, `OPEN_SHOWN` went from 25 to 20 (18 handoffs are open today) and `WHY_CHARS` from 80 to 50, so that a typical halt row still ends with its whole command.
6. **Hand merges are landings.** HANDOFF-0122's `run_land` writes a ledger `note` under job `land:HANDOFF-NNNN` whose summary is `proven=<head12> merged <branch>; the close follows` (`land.merged_note`). The landings list reads those notes. It also reads, through `status_io.read_merges`, the merge commits on `main` whose message names a handoff (`git log refs/heads/main --merges -E --grep=HANDOFF-[0-9]+`, at most 50), parsed by the pure `status.parse_merges`. A merge commit is dropped when its second parent matches a `proven=` note, which is a `kgme land` that the note already lists, or when its own sha matches a `merged as` outcome. Every landing is sorted newest first by instant, and the first five are shown. `land.py` and `land_io.py` were read and not edited.
7. **Help.** The epilog of `kgme --help` now lists `kgme status [--write] [--base DIR]` beside `kgme commit`. In `kgme/cli.py` only item 3's `except` and the `status_io` dispatch changed. Splitting cli is HANDOFF-0123.

## Red first, then green
Each case was run with `uv run --frozen pytest -q FILE` before the code changed, then after.

| case | red | green |
|---|---|---|
| a skill committed before `since`, moved after it, over its cap | `assert datetime(2026, 12, 11, 9, 0, …) == datetime(2026, 11, 21, 9, 0, …)`: the moved path was dated by the move | advisory |
| the dating call patched to fail inside a checkout | `assert 1 == 2`, stdout `skills/a/SKILL.md: cap [blocking] 4001 characters…`, no message | exit 2, git's `fatal: bad object refs/heads/main` on stderr |
| one hundred open handoffs whose unit names are 100 characters long | `assert 7788 < 6000` | under 6,000 and at most `WORST_CHARS` |
| a hand merge appears in the landings, and a `kgme land` is listed once | `assert 1 == 2`, the landings were `['- none recorded']` | two rows: the land note, then the hand merge with its sha |
| the help lists `status` and `commit` | `assert 'kgme status' in 'usage: kgme [-h] … kgme commit --check\|-m MESSAGE PATH... (HANDOFF-0102)'` | green |
| eleven waits print ten and a count line | **green at first run**: this pins behaviour that HANDOFF-0121 already built (F15 was the missing test) | green |
| a STATUS without frontmatter is refused with exit 2 | not added: `test_write_refuses_a_status_without_frontmatter` already exists in `tests/test_status.py` and covers it | green |
| an unreadable handoff and a failed git call each say one line | written after the code, **not red first** | green |

Every new test carries `@pytest.mark.blocking` and builds its tree, ledger, settings and any git repository under `tmp_path`. `tests/test_caps.py` has 13 tests and `tests/test_status.py` has 15.

## Correction to AUDIT-0353
AUDIT-0353 (`docs/audit/2026-12-14-caps-and-status.md`) says `tests/test_status.py` has 8 tests. At its commit there were ten, as AUDIT-0358 F17 counts. That file is left as it is (ADR-003), and this line is the correction.

## Acceptance
1. `make check`: run by the review gate. Only the pytest files listed above were run here; ruff cannot run in this session.
2. Red first, then green: the table above.
3. **Pending, for the conductor after the landing:** `kgme status` on `main` prints the last three hand merges. It was not run here, because no test reads the real repository.

## Decisions (ADR-023)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| `OPEN_SHOWN` from 25 to 20 and `WHY_CHARS` from 80 to 50 to keep the worst case under 6,000 | 1 | 0.3 | 0.3 | no |
| STATUS path through `paths.resolve` with a constant, since `paths.py` and `kgme.toml` are not Outputs | 1 | 0.2 | 0.2 | no |
| A checkout with no commits is treated as outside one, so its skills count as created now | 1 | 0.2 | 0.2 | no |
| Lint brought under 300 by folding calls rather than moving the track rules to a module the handoff does not name | 2 | 0.2 | 0.4 | no |

## Process
The guard rule says an import goes in the same edit as the first use of its name. One edit of `kgme/status.py` broke it: it added `datetime`/`UTC` constants, and the import came one edit later. Between those two edits the module could not be imported. The final tree is consistent.
