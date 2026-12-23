---
id: AUDIT-0402
type: report
status: final
handoff: HANDOFF-0142:build
author: codex
source: inferred
sources: ["HANDOFF-0142:build", "staged diff sha256 079f2da6df1d4a64a50847cc589e7994e08e1cc19bf0e3991f9eaf427b038cd5"]
tier: 2
created: 2026-12-23T01:47:46-08:00
period: 2026-12-23
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1, F2]
---

# Review of HANDOFF-0142:build, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `079f2da6df1d4a64a50847cc589e7994e08e1cc19bf0e3991f9eaf427b038cd5`. Verdict **BLOCK**: blocking 2, transient 0, cosmetic 1, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/picker.py:1, kgme/picker_io.py:1, kgme/cli.py:543 | Neither new module opens with a docstring, and none of their 38 functions has one. ADR-015 requires each file to open with purpose, inputs, outputs and side effects. The effect functions (`read_db_rows`, `run_claude`, `write_event`, `read_folder`) do not say what they touch, so a cold reader cannot tell that `rows.jsonl` holds prompt text and lands in the main checkout. | Add the four-part module docstring to both files and a one-line docstring per function, marked `Pure:` or `Effect:` as `review_run.py` does. `picker.py` is at exactly 300 lines, so keep them terse. |
| F2 | blocking | kgme/picker.py:8 | `GRADER_MODEL = "claude-opus-5-6"` is attested nowhere in the repository; `kgme.toml:105,110,112,149` all name `claude-opus-5-5`. ADR-015 puts all configuration in the one TOML file, and `run_picker` already passes `settings` in. If the id is not served, every grade call returns `""` (picker_io.py:105), the run spends one cheap call per prompt, writes no rows, and records it as `transient`. The audit's own live call is still pending. | Default the grader to `settings["models"]["arbiter"]` and the answer model to `settings["canary"]["claude_model"]`, keeping the flags as overrides. This needs no `kgme.toml` edit. If 5-6 is intended, cite the evidence in the audit. |
| F3 | advisory | kgme/picker_io.py:92-106 | `run_claude` turns a timeout, a missing `claude` binary and a nonzero exit into `""` and drops stderr. `run_replay` then counts all of them as `failed` under class `transient`. A permanent cause (bad flag, bad model id, no binary) looks like a rate limit and repeats once per prompt. ADR-015 says errors fail loudly; `run_arbiter` sets the same precedent, so this is not blocking. | Print the first failing call's return code and the first line of stderr to stderr. Stop the run when the first two prompts both fail. |
| F4 | advisory | kgme/picker.py:251-262 | `cheap_share` picks the best cut-off after seeing the held-out labels and prints no interval. With no signal, 200 rows and a 90% pass rate, the top 40 pass at 95% with probability P(Bin(40, 0.9) ≥ 38) ≈ 0.22. So the handoff's "at least 20% sent cheap" rule fires on noise about one run in five. The random-label test only covers a 50% base rate, where the share is trivially 0. | Print the cut's pass count with its Wilson lower bound beside the share (`wilson` exists), or take the share where the lower bound clears a stated floor. Add a random-label test at a 90% base rate. For the integration review and the conductor's reading. |
| F5 | advisory | kgme/picker.py:127-135, kgme/picker_io.py:118-124 | `count_lines` prints only folders that returned rows. With exact `cwd` matching, a named folder with a typo or a different path form prints nothing at all, and acceptance step 2 reads counts by folder. | Seed `counts` with `blank_counts()` for every named folder so a miss prints as `user 0`. |
| F6 | advisory | kgme/picker.py:16, 180-190 | `OBJECT` matches only brace-free objects, so a grader reason containing `{` or `}` never parses. That prompt is counted `failed` on every rerun and never gets a row, which removes code-flavoured prompts from the measured pass rate. `parse_ruling` shares the pattern. | Try `json.loads` on the whole stripped reply first, then fall back to the regex. |
| F7 | advisory | kgme/picker_io.py:122-123 | `--limit` takes the first n selected turns, in database then message-id order, before skipping finished rows. A limited run therefore measures the oldest sessions of the first database, and a rerun with the same limit does nothing new. | State this in the parser help or the audit, or apply the limit to unfinished rows. |
| F8 | cosmetic | kgme/picker_io.py:113, 163, 196 | `args` carries no type hint in `run_replay`, `run_label` and `run_fit`; ADR-015 asks for hints on every public function. | Annotate as `argparse.Namespace`. |
| F9 | advisory | kgme/picker_io.py:92-106 | No test covers `run_claude` itself: the empty temporary folder, the stripped environment and stdin delivery are only stated in the audit. `ANTHROPIC_API_KEY` is not stripped, so a set key would bill the API, not the Claude plan the handoff names. | Add a test that monkeypatches `subprocess.run` and asserts `cwd` is an empty folder, the env has no `CLAUDE*` keys, and `input` is the prompt. Decide on the API key at the live call. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/picker.py:1, kgme/picker_io.py:1, kgme/cli.py:543 | Neither new module opens with a docstring, and none of their 38 functions has one. ADR-015 requires each file to open with purpose, inputs, outputs and side effects. The effect functions (`read_db_rows`, `run_claude`, `write_event`, `read_folder`) do not say what they touch, so a cold reader cannot tell that `rows.jsonl` holds prompt text and lands in the main checkout. | Add the four-part module docstring to both files and a one-line docstring per function, marked `Pure:` or `Effect:` as `review_run.py` does. `picker.py` is at exactly 300 lines, so keep them terse. |
| F2 | blocking | kgme/picker.py:8 | `GRADER_MODEL = "claude-opus-5-6"` is attested nowhere in the repository; `kgme.toml:105,110,112,149` all name `claude-opus-5-5`. ADR-015 puts all configuration in the one TOML file, and `run_picker` already passes `settings` in. If the id is not served, every grade call returns `""` (picker_io.py:105), the run spends one cheap call per prompt, writes no rows, and records it as `transient`. The audit's own live call is still pending. | Default the grader to `settings["models"]["arbiter"]` and the answer model to `settings["canary"]["claude_model"]`, keeping the flags as overrides. This needs no `kgme.toml` edit. If 5-6 is intended, cite the evidence in the audit. |
| F3 | advisory | kgme/picker_io.py:92-106 | `run_claude` turns a timeout, a missing `claude` binary and a nonzero exit into `""` and drops stderr. `run_replay` then counts all of them as `failed` under class `transient`. A permanent cause (bad flag, bad model id, no binary) looks like a rate limit and repeats once per prompt. ADR-015 says errors fail loudly; `run_arbiter` sets the same precedent, so this is not blocking. | Print the first failing call's return code and the first line of stderr to stderr. Stop the run when the first two prompts both fail. |
| F4 | advisory | kgme/picker.py:251-262 | `cheap_share` picks the best cut-off after seeing the held-out labels and prints no interval. With no signal, 200 rows and a 90% pass rate, the top 40 pass at 95% with probability P(Bin(40, 0.9) ≥ 38) ≈ 0.22. So the handoff's "at least 20% sent cheap" rule fires on noise about one run in five. The random-label test only covers a 50% base rate, where the share is trivially 0. | Print the cut's pass count with its Wilson lower bound beside the share (`wilson` exists), or take the share where the lower bound clears a stated floor. Add a random-label test at a 90% base rate. For the integration review and the conductor's reading. |
| F5 | advisory | kgme/picker.py:127-135, kgme/picker_io.py:118-124 | `count_lines` prints only folders that returned rows. With exact `cwd` matching, a named folder with a typo or a different path form prints nothing at all, and acceptance step 2 reads counts by folder. | Seed `counts` with `blank_counts()` for every named folder so a miss prints as `user 0`. |
| F6 | advisory | kgme/picker.py:16, 180-190 | `OBJECT` matches only brace-free objects, so a grader reason containing `{` or `}` never parses. That prompt is counted `failed` on every rerun and never gets a row, which removes code-flavoured prompts from the measured pass rate. `parse_ruling` shares the pattern. | Try `json.loads` on the whole stripped reply first, then fall back to the regex. |
| F7 | advisory | kgme/picker_io.py:122-123 | `--limit` takes the first n selected turns, in database then message-id order, before skipping finished rows. A limited run therefore measures the oldest sessions of the first database, and a rerun with the same limit does nothing new. | State this in the parser help or the audit, or apply the limit to unfinished rows. |
| F8 | cosmetic | kgme/picker_io.py:113, 163, 196 | `args` carries no type hint in `run_replay`, `run_label` and `run_fit`; ADR-015 asks for hints on every public function. | Annotate as `argparse.Namespace`. |
| F9 | advisory | kgme/picker_io.py:92-106 | No test covers `run_claude` itself: the empty temporary folder, the stripped environment and stdin delivery are only stated in the audit. `ANTHROPIC_API_KEY` is not stripped, so a set key would bill the API, not the Claude plan the handoff names. | Add a test that monkeypatches `subprocess.run` and asserts `cwd` is an empty folder, the env has no `CLAUDE*` keys, and `input` is the prompt. Decide on the API key at the live call. |

## Verdict

BLOCK: 2 blocking findings open (F1, F2).

## Notes

- **Reviewed patch:** sha256 prefix `079f2da6df1d4a64`, matching the `.sha` file beside it.
- **Nothing was run.** The sandbox is read-only, so the audit's "18 passed" and the red-before state are the builder's statement, not mine. I traced the tests by reading and found no assertion that should fail.
- **Handoff test list:** each of the five "Tests, red first" items has a test, and all 18 tests carry `@pytest.mark.blocking`.
  - The fixture leaves out a tool turn, a duplicate and an unnamed folder.
  - The database hash is unchanged after a run.
  - A stub gets two calls per prompt, none on a rerun, none on a dry run.
  - No prompt text reaches a ledger event.
  - `fit` separates a separable fixture and shows no gain on random labels.
- **What holds in the diff:**
  - The folder filter is in the SQL itself, so rows of an unnamed folder never leave the database.
  - The connection is `mode=ro`.
  - The grader prompt is built from the context before the turn, the message and the cheap answer; the recorded reply is not in it.
  - A row is written only after both calls succeed.
  - Ledger summaries carry counts and model ids only.
  - Logic and effects are split cleanly: `picker.py` imports no effect module.
  - There is no `shell=True`, no TODO and no new dependency.
- **Not verifiable from here:**
  - Whether `--safe-mode` exists and does what the audit says. The audit cites `claude --help` checked 2026-12-23.
  - Whether the real Hermes schema has `sessions.cwd`, `messages._compressed_summary` and `messages.display_kind` as the fixture assumes. The conductor's dry run (acceptance step 2) is the first real evidence for both.
- **Live database note:** the unchanged-database test hashes the main file only. On a live WAL database a read-only connection may still create a `-shm` file beside it, which is not a change to the data.
- **F4 is the one to carry forward.** It is advisory against this task, because the code computes what the handoff asked for. It bears directly on the handoff's "Reading the result" rule, so the integration review should weigh it before anyone reads a `fit` share.
