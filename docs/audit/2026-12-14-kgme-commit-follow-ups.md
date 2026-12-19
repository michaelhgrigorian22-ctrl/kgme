---
id: AUDIT-0382
type: report
status: final
handoff: HANDOFF-0128
author: claude-code
source: inferred
sources: ["HANDOFF-0128", "HANDOFF-0102", "AUDIT-0338", "AUDIT-0340", "ADR-015", "ADR-016", "ADR-023", "ADR-030", "ADR-034", "kgme/commit.py", "kgme/commit_io.py", "tests/test_commit.py", "tests/test_commit_pure.py", "tests/committools.py"]
tier: 2
created: 2026-12-14T22:28:44-08:00
period: 2026-12-14
---

# HANDOFF-0128: the follow-ups the review of `kgme commit` left open

Built on `crew/HANDOFF-0128/build`, cut from `main` at `71f5f7c`, on the code as it is now (the handoff was reasoned at `1fd0a37`). Items 1 to 5 are in one diff of five files. After the review, each file is committed separately, as the conductor's ruling four sets.

## What changed
1. **(e) for an ADR is the rule for a proposal.** `commit.check_adr` replaces the two `accepted` tests in `check_approved`. Two cases refuse an ADR. First, a committed side whose status is not `proposed`: it is Michou's, and the message names the status, or `no readable status` when the committed frontmatter does not parse. Second, a working side whose status is not `proposed`. `check_handoff` and `check_adr` now share `commit.sides_of`, which yields the sides that exist. Deleting a committed proposed ADR still passes: this is how a draft is withdrawn.
2. **A landed commit is always on the record.** `write_commit` now runs `add` and `commit` and returns nothing. After it returns, `commit_io.read_landed` reads the head and waits for the push, catching each failure separately. If the head cannot be read, the payload has `commit: null` and `commit_error`. If the push wait fails, it has `pushed: null` and `push_error`. In both cases the outcome stays `ok` and the exit is 0. The summary and the printed line read `with its sha unread` or `pushed unknown` (`commit.landing`, `commit.committed_line`).
3. **The outcome writer has a fallback.** `write_outcome` returns whether an outcome was written. If writing the payload or appending the full event raises `OSError` or `ValueError`, it appends a second outcome with the same status, class and parent. That outcome has no payload, and its summary is `commit.short_summary`: `kgme commit <mode>: the full outcome was refused; landed <short sha>`. If that append fails too, `run_commit` prints `kgme commit: the outcome could not be written; landed <sha>` on stderr and exits 2. The error path uses the same fallback.
4. **(d) holds the committed text to the line-boundary rule.** `Entry` gains `committed_breaks`, computed by `commit.line_breaks` over the committed text. `commit_io.read_committed_text` reads that text with `git cat-file blob` in bytes, because `run_git` reads in text mode and its universal newlines turn a lone `\r` into a line end. `check_breaks` reports each boundary as `… as committed holds the line boundary U+000D; git would split its removed lines`. As the handoff's third decision says, a file committed with such a character is Michou's to repair: no edit to it passes.
5. **The tests are split in three files.** `tests/committools.py` holds the constants, the git and file helpers, `make_repo` (the old fixture body), `run`, `snapshot`, `commit_events`, `payload_of` and the arrange helpers, and adds `committed_then`. `tests/test_commit_pure.py` holds the five pure tests, moved unchanged, plus the new pure cases. `tests/test_commit.py` keeps the fixture tests, with a `repo` fixture that calls `make_repo`. The fixture stays in the test file, because importing a fixture from a module makes ruff flag every parameter that uses it (F811). Line counts: `test_commit.py` 275, `test_commit_pure.py` 99, `committools.py` 153, `commit.py` 271, `commit_io.py` 276.

## Red first, then green
The new tests were written before any code changed. Each file was run with `uv run --frozen pytest -q FILE`: red at first, `6 failed, 38 passed` and `11 failed, 10 passed`; after the code, `44 passed` and `21 passed`.

| case (handoff) | test | red | green |
|---|---|---|---|
| an ADR committed as `superseded`, edited | `test_each_block_…[superseded]` | `AssertionError: PASS / committed ba58f4c; pushed: yes`, `assert 0 == 1` | `BLOCK` on (e), tree unchanged |
| an ADR whose committed frontmatter does not parse, edited | `test_each_block_…[unparsed]` | exit 0, `PASS` | `BLOCK` on (e), tree unchanged |
| a proposed ADR still commits | `test_a_proposed_adr_still_commits` | **green at first run**: today's code already lets it through; the test pins it | green |
| the push wait patched to raise after the commit | `test_a_failed_push_wait_after_the_commit_is_ok_with_the_sha` | `AssertionError: kgme commit: could not run: the push wait broke`, `assert 2 == 0` | exit 0, outcome `ok`, payload `commit` = HEAD's short sha, `pushed` null, `push_error` names the reason |
| the ledger refusing the first outcome | `test_a_refused_outcome_falls_back_to_one_naming_the_sha` | `ValueError: summary is too long after redaction`, raised out of `run_commit` | exit 0, one intent and one outcome, whose summary names the sha and which has no payload |
| the ledger refusing both outcomes | `test_a_refused_fallback_puts_the_sha_on_stderr_and_exits_2` | the same `ValueError` | exit 2, the sha on stderr, the intent alone in the ledger |
| a lone `\r` before `diff --git ` committed by plain git, then dropped with a zero-width character added in the same hunk | `test_each_block_…[split]` | `AssertionError: PASS / committed 89592ba; pushed: yes`, `assert 0 == 1` | `BLOCK` on (d), tree unchanged |
| each side of an ADR that does not read `proposed` (seven pairs) | `test_an_adr_side_that_does_not_read_proposed_blocks_on_e` | five of the seven red: only the two pairs where a side reads `accepted` already blocked | green |
| a committed boundary, a landing line, the short summary | `test_the_committed_text_holds_…`, `test_a_landing_…`, `test_the_short_outcome_…` | `AttributeError` / `TypeError`: no such field or function | green |

Every new test carries `@pytest.mark.blocking`, the class of the files it lives in (`pytestmark`), and builds its repository, ledger and payloads under `tmp_path`. `tests/test_handoff_open.py`, which imports `commit_io`, passes 32 of 32.

## Acceptance
1. `make check` is run by the review gate. Here only the pytest files above were run, because ruff is not on this session's allow list.
2. Red first, then green: the table above.
3. **Pending, for the conductor after the landing (ruling two):** `kgme commit --check docs/STATUS.md` on `main` prints `PASS`.

## Rulings of the conductor
- The report's id was reserved as AUDIT-0382, and the allocator was not called.
- Acceptance 3 is the conductor's, on `main`, after the landing.
- The reader `docs/readers/commit.md` is not an Output here. The conductor adds item 1's line after the landing.
- There is one commit per Output path, not one per item: the handoff's "Reversibility" line is met by the item map above, not by the commits.

## Decisions (ADR-023)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A committed ADR that does not read `proposed` gets the "Michou's" message, naming its status. A working side gets the "would give" message. Only one message per ADR | 1 | 0.1 | 0.1 | no |
| The committed text is read in bytes with a direct `subprocess.run` of `git cat-file blob`, because `sync_git.run_git` is not an Output and reads in text mode | 2 | 0.2 | 0.4 | no |
| The fallback also covers `OSError` when the payload is written, not only the ledger's `ValueError` | 1 | 0.1 | 0.1 | no |
| The printed line keeps its old shape, `committed <sha>; pushed: <yes\|not yet\|unknown>` | 1 | 0.1 | 0.1 | no |
| The `repo` fixture stays in `test_commit.py`, and its body moves to `committools.make_repo` | 1 | 0.1 | 0.1 | no |
