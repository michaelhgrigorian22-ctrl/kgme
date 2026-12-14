---
id: AUDIT-0353
type: report
status: final
handoff: HANDOFF-0121
author: claude-code
source: inferred
sources: ["HANDOFF-0121", "ADR-014", "ADR-016", "ADR-023", "ADR-034", "ADR-035", "kgme/lint.py", "kgme/vault.py", "kgme/cli.py", "kgme/cli_parser.py", "kgme/status.py", "tests/test_caps.py", "tests/test_status.py"]
tier: 2
created: 2026-12-14T01:46:00-08:00
period: 2026-12-14
---

# HANDOFF-0121: size caps in lint, and a generated STATUS

Built on `crew/HANDOFF-0102/build`, stacked on seven commits of HANDOFF-0102 (`aad98f2` to `1fd0a37`). This report covers both parts.

## Part A: caps, skills, `--quiet` (What 1, 2, 5)
Five commits, `77a9d90` to `d36bbce`, PASS at cycle 3 in AUDIT-0356.
- `kgme/lint.py`: `CAPS_DEFAULT` (ADR 3,000, handoff 4,000, skill 4,000, reader 6,000), `read_caps` (keys override the defaults; an unknown key, a non-positive or non-integer cap, or an unreadable `since` is a `ValueError`), `cap_kind` by folder, `check_caps`. A file over its cap is blocking when it was created after `since` (a day includes itself; an instant is strict), otherwise advisory. With no `since`, every cap finding is advisory.
- `kgme/vault.py`: `read_skills` reads every `.md` under `skills/` (only the indexed ones unless `--all`). Lint did not read that folder before.
- **The skill rule.** A skill file has no `created` field, so its date is the committer date of the earliest commit that added the path (`git log --no-renames --diff-filter=A`). Renames are not followed. A skill that has not been committed, or any failed git call, counts as created now, so it blocks once `since` has passed.
- `kgme lint --quiet` prints the blocking lines and the summary line only.

## Part B: `kgme status` (What 3, 4)
- `kgme/status.py`. The handoffs are the top-level `docs/handoff/*.md` files with `status: open`. For each one it prints one line: the last gate (`gate green` or `gate red failing=N`), the latest review verdict with its cycle, audit id and unit, and the branch head. The head is the `crew/<id>/integration` branch if it exists, otherwise the crew branch with the newest commit, otherwise `-`.
- **Waits on Michou**:
  - each review unit whose loop is halted with no override after the halt (the test is `review.loop_state(...).active_halt`), with `kgme review override --handoff <unit> --reason "<why>"`;
  - each open handoff whose last crew outcome is `awaiting approval` and has no later `approve:code:<sha>`, with the `kgme approve` command that outcome names.
- **Last landings**: the five newest landings, newest first. A landing is either a `merge` outcome with status `ok` that says `merged as` (design and other tracks), or an `approve:code:<sha>` approval (code, which `kgme approve` fast-forwards onto `main`). An approval line names the handoff whose crew outcome asked for that commit. Cycle 4's F11 added code landings: before that, the newest line on today's ledger was from November.
- At most 25 handoff lines and 10 wait lines, each list ending in a line that says how many more there are, so the output stays under `MAX_LINES` (60). No clock is read: the same tree, ledger and refs give the same bytes.
- `kgme status --write` keeps the current frontmatter of `docs/STATUS.md` byte for byte and replaces the body, staging it in a temporary file and swapping it in with `os.replace`. A STATUS without frontmatter is refused with exit code 2. `modified:` is not changed, because doing so would put clock time in the output; git records the change.
- Dispatch: `kgme status` is dispatched in `main` before the parser, as `commit` is, and its parser `build_status_parser` sits beside `build_commit_parser`. So the subcommand set pinned in `tests/test_smoke.py` stays as it is, and no existing test was edited.
- `tests/test_status.py` has 8 tests, every one blocking, all built under `tmp_path` (tree, ledger, git repository). None reads the tracked ledger, the real handoff folders or the real `kgme.toml`. The reader cap comes from `lint.read_caps`. They were red first, failing to collect for want of the module.

## Acceptance
1. `make check`: run by the review gate.
2. Pending the merge: `kgme status` on main shows HANDOFF-0107 with the verdict and audit id the ledger holds. This was not run here, because no test or trial reads the real ledger.
3. Pending the merge: `kgme status --write` on main, then `docs/STATUS.md` under 6,000 characters. It was never run on a real checkout. The estimate below is from today's 18 open handoffs and is not a measurement. A handoff line runs to about 110 characters, a wait line is capped at about 190 (the halt reason is cut to 80) and a landing line at about 115, so the body comes to roughly 4,500 characters. A test checks the fixture against the reader cap.

## Michou's part
`kgme.toml`: a `[caps]` table with `since` set to the day the caps should start to block. Individual caps can be overridden there as well (`adr`, `handoff`, `skill`, `reader`). Until that table exists, every cap finding is advisory.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The first `--write` drops STATUS's history from the file (handoff's row) | 3 | 0.4 | 1.2 | no; listed |
| `--write` leaves `modified:` alone so the output never holds clock time | 2 | 0.3 | 0.6 | no; listed |
| A code landing is read from the `approve:code` approval, because the fast-forward writes no event of its own. An approval whose fast-forward failed would still be listed. | 2 | 0.3 | 0.6 | no; listed |
| `--write` keeps `author: cowork` and `source: stated` above a machine-written body (cycle 4 F14). Michou can edit them once by hand, and `--write` keeps his edit. | 2 | 0.3 | 0.6 | no; listed |
| Halts and approvals are listed for open handoffs only | 2 | 0.2 | 0.4 | no |
