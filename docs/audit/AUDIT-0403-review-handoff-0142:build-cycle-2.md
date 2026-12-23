---
id: AUDIT-0403
type: report
status: final
handoff: HANDOFF-0142:build
author: codex
source: inferred
sources: ["HANDOFF-0142:build", "staged diff sha256 8886d65f84b0ff3eebc2bdd26366bd84f685fc6a91212bb6d76de78eb4ee984b"]
tier: 2
created: 2026-12-23T02:03:45-08:00
period: 2026-12-23
review_cycle: 2
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0142:build, cycle 2

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `8886d65f84b0ff3eebc2bdd26366bd84f685fc6a91212bb6d76de78eb4ee984b`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory, resolved | kgme/picker.py:1, kgme/picker_io.py:1, kgme/cli.py:543 | The decline stands. ADR-034 is accepted and amends ADR-015: decision 2 makes a docstring a comment, and decision 6 says a reviewer no longer asks for either. The diff adds no comment or docstring; the one `# fmt: skip` in the tests is bare, as decision 3 allows. The audit now says `rows.jsonl` sits in the main checkout's untracked scratch folder. | None. |
| F2 | advisory, resolved | kgme/picker.py:7-8 | The silent failure that made this blocking is closed: an unserved grader id now costs two answer calls and two failed grade calls, prints why, and writes no rows. The audit cites the conductor's build instruction for both defaults and for "no config edit". I could not find that instruction in this worktree, and `claude-opus-5-6` is still attested nowhere but this diff (`kgme.toml:105-112,149` name `claude-opus-5-5`). | Confirm the id at the Pending live call; if it is not served, pass `--grader`. |
| F3 | advisory, resolved | kgme/picker_io.py:93-121, 147-151 | `run_claude` prints the exit code and first stderr line, or the launch error. `run_replay` stops after two failures with no success. Both have tests. Two gaps remain, raised as F10 and F11. | None. |
| F4 | advisory | kgme/picker.py:253-262, 274-306 | `fit` now prints the cut's pass count and Wilson lower bound beside the share, and the audit warns about the cut-off chosen after seeing labels. The handoff's "at least 20% sent cheap" rule still reads the raw share, and no test covers a 90% base rate. | For the integration review: read the share only when the lower bound clears a stated floor. |
| F5 | advisory, resolved | kgme/picker_io.py:45-52 | Every named folder is seeded with blank counts, so a miss prints `user 0`. Tested. | None. |
| F6 | advisory, resolved | kgme/picker.py:180-192 | The whole stripped reply is tried before the regex, and a braced reason is tested. One narrow case remains: a reply inside a code fence with a brace in its reason parses neither way. | Optional: strip a leading and trailing code fence before the first `json.loads`. |
| F7 | advisory, resolved | kgme/picker_io.py:138-142 | `--limit` now applies after finished rows are dropped, the audit says so, and a test covers it. | None. |
| F8 | cosmetic, resolved | kgme/picker_io.py:127, 180, 214 | All three carry `args: argparse.Namespace`. | None. |
| F9 | advisory, resolved | kgme/picker_io.py:93-121, tests/test_picker.py:221-244 | The test asserts the empty folder, no `CLAUDE*` keys, no `ANTHROPIC_API_KEY`, the prompt on stdin, and the argv. | None. |
| F10 | advisory | kgme/picker_io.py:138-151 | The two-failure stop and the fixed order can combine into a run that never advances. Failed prompts get no row, so they stay at the head of the unfinished list. If the first two fail for a reason tied to the prompt (an unparseable grade, as in F6), every rerun retries those two and stops. | Record a failed key in a `failed.jsonl` beside the rows and put those prompts last, or stop only when the two failures are launch or exit errors. |
| F11 | advisory | kgme/picker.py:169-177, kgme/picker_io.py:121 | `reply_text` returns `""` without a word when the call exits 0 but the JSON has `is_error: true` or no `result`. If `claude -p` reports an unserved model that way, the run stops after two prompts and prints no cause. The ledger also records every failure as `transient`, including permanent ones. | Print the JSON's error text to stderr when `is_error` is true. Check which path a bad model id takes at the live call. |
| F12 | cosmetic | kgme/picker.py:1-306 | The file is 306 lines; ADR-015 asks for about 300. No gate measures it. | Move `build_parser` (18 lines) to `picker_io.py`, or leave it for the weekly review. |
| F13 | advisory | kgme/picker.py:150-167, docs/audit/2026-12-23-picker-replay.md:55 | The handoff's rule that neither call loads the home instruction files rests on `--safe-mode`, which only the audit's reading of `claude --help` attests. No other module uses the flag, and no live call has run. The child also loses every `CLAUDE*` variable and the API key, so it relies on the stored login surviving `--safe-mode`. | The Pending live call should confirm three things: the call authenticates, the input token count is near 529, and a bad model id is reported. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking, resolved | kgme/picker.py:1, kgme/picker_io.py:1, kgme/cli.py:543 | The decline stands. ADR-034 is accepted and amends ADR-015: decision 2 makes a docstring a comment, and decision 6 says a reviewer no longer asks for either. The diff adds no comment or docstring; the one `# fmt: skip` in the tests is bare, as decision 3 allows. The audit now says `rows.jsonl` sits in the main checkout's untracked scratch folder. | None. |
| F2 | blocking, resolved | kgme/picker.py:7-8 | The silent failure that made this blocking is closed: an unserved grader id now costs two answer calls and two failed grade calls, prints why, and writes no rows. The audit cites the conductor's build instruction for both defaults and for "no config edit". I could not find that instruction in this worktree, and `claude-opus-5-6` is still attested nowhere but this diff (`kgme.toml:105-112,149` name `claude-opus-5-5`). | Confirm the id at the Pending live call; if it is not served, pass `--grader`. |
| F3 | advisory, resolved | kgme/picker_io.py:93-121, 147-151 | `run_claude` prints the exit code and first stderr line, or the launch error. `run_replay` stops after two failures with no success. Both have tests. Two gaps remain, raised as F10 and F11. | None. |
| F4 | advisory | kgme/picker.py:253-262, 274-306 | `fit` now prints the cut's pass count and Wilson lower bound beside the share, and the audit warns about the cut-off chosen after seeing labels. The handoff's "at least 20% sent cheap" rule still reads the raw share, and no test covers a 90% base rate. | For the integration review: read the share only when the lower bound clears a stated floor. |
| F5 | advisory, resolved | kgme/picker_io.py:45-52 | Every named folder is seeded with blank counts, so a miss prints `user 0`. Tested. | None. |
| F6 | advisory, resolved | kgme/picker.py:180-192 | The whole stripped reply is tried before the regex, and a braced reason is tested. One narrow case remains: a reply inside a code fence with a brace in its reason parses neither way. | Optional: strip a leading and trailing code fence before the first `json.loads`. |
| F7 | advisory, resolved | kgme/picker_io.py:138-142 | `--limit` now applies after finished rows are dropped, the audit says so, and a test covers it. | None. |
| F8 | cosmetic, resolved | kgme/picker_io.py:127, 180, 214 | All three carry `args: argparse.Namespace`. | None. |
| F9 | advisory, resolved | kgme/picker_io.py:93-121, tests/test_picker.py:221-244 | The test asserts the empty folder, no `CLAUDE*` keys, no `ANTHROPIC_API_KEY`, the prompt on stdin, and the argv. | None. |
| F10 | advisory | kgme/picker_io.py:138-151 | The two-failure stop and the fixed order can combine into a run that never advances. Failed prompts get no row, so they stay at the head of the unfinished list. If the first two fail for a reason tied to the prompt (an unparseable grade, as in F6), every rerun retries those two and stops. | Record a failed key in a `failed.jsonl` beside the rows and put those prompts last, or stop only when the two failures are launch or exit errors. |
| F11 | advisory | kgme/picker.py:169-177, kgme/picker_io.py:121 | `reply_text` returns `""` without a word when the call exits 0 but the JSON has `is_error: true` or no `result`. If `claude -p` reports an unserved model that way, the run stops after two prompts and prints no cause. The ledger also records every failure as `transient`, including permanent ones. | Print the JSON's error text to stderr when `is_error` is true. Check which path a bad model id takes at the live call. |
| F12 | cosmetic | kgme/picker.py:1-306 | The file is 306 lines; ADR-015 asks for about 300. No gate measures it. | Move `build_parser` (18 lines) to `picker_io.py`, or leave it for the weekly review. |
| F13 | advisory | kgme/picker.py:150-167, docs/audit/2026-12-23-picker-replay.md:55 | The handoff's rule that neither call loads the home instruction files rests on `--safe-mode`, which only the audit's reading of `claude --help` attests. No other module uses the flag, and no live call has run. The child also loses every `CLAUDE*` variable and the API key, so it relies on the stored login surviving `--safe-mode`. | The Pending live call should confirm three things: the call authenticates, the input token count is near 529, and a bad model id is reported. |

## Verdict

PASS

## Notes

- **Reviewed:** sha256 prefix `8886d65f84b0ff3e`, matching the `.sha` file. Nothing was run; the sandbox is read-only, so "23 passed" is the builder's claim. The file does hold 23 tests.
- **Handoff tests:** each of the five "Tests, red first" items has a test.
  - Tool turn, duplicate and unnamed folder left out, plus `cron`, compressed and `display_kind` rows.
  - Database SHA-256 unchanged after a run.
  - Four calls for two prompts, none on a rerun, none on a dry run.
  - No prompt, answer, reason or folder in any ledger event.
  - `fit` separates the separable fixture and gives a share of 0 on random labels.
- **Acceptance:** step 1 (`make check`) and step 2 (the conductor's dry run) belong to the integration review and are listed under Pending in the audit.
- **ADR-015 as amended:**
  - `picker.py` imports only the standard library and has no effects.
  - Effects sit in `picker_io.py` under `read_*`, `write_*` and `run_*` names.
  - The subprocess takes an argument list, with `--tools ""` last so the variadic flag swallows nothing.
  - There is no `shell=True`, no TODO and no new dependency.
- **Unverified against real data:** the query assumes the Hermes columns `sessions.source`, `sessions.cwd`, `messages._compressed_summary` and `messages.display_kind`. A missing column raises loudly at the dry run.
- **Read-only open:** `mode=ro` is tested on a fixture that is not in WAL mode. A live WAL database with Hermes running is first exercised at the dry run.
- **Data handling:** `rows.jsonl` and `labels.jsonl` hold prompt and answer text, including home-folder chats, in the main checkout's untracked scratch folder. The handoff's decision table records Michou's approval of that.
- **Runtime:** `fit` retrains once per held-out session at 150 epochs in plain Python. At about 200 rows, expect tens of seconds.
