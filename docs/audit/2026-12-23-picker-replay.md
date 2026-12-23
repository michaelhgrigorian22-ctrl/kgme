---
id: AUDIT-0401
type: report
status: final
handoff: HANDOFF-0142
author: claude-code
source: inferred
sources: ["HANDOFF-0142", "ADR-016", "ADR-023", "ADR-038", "kgme/picker.py", "kgme/picker_io.py", "kgme/cli.py", "kgme/review_run.py", "tests/test_picker.py"]
tier: 2
created: 2026-12-23T01:32:25-08:00
period: 2026-12-23
---

# HANDOFF-0142: replay past prompts through a cheap model

Built on `crew/HANDOFF-0142/build`, cut from `main` at `d440d83`. Nothing live changes. The commands write only to the scratch folder and the ledger. The real replay and the conductor's dry run (acceptance step 2) have not run yet and are listed under Pending.

## What changed
1. **`kgme picker` is dispatched at the top of `main`** in `kgme/cli.py`, as `status` and `land` are. Its own argparse parser lives in `kgme/picker.py`, so `kgme/cli_parser.py` (not an Output) is unchanged.
2. **`kgme picker replay --db PATH --cwd FOLDER [--limit N] [--dry-run] [--model ID] [--grader ID] [--context CHARS]`**. `--db` and `--cwd` can be repeated.
   - Each database is opened read-only (`file:…?mode=ro`).
   - The query takes only sessions whose `source` is `local`, `gui` or `telegram` and whose `cwd` is exactly one of the named folders. A folder that is not named is never read.
   - A user row counts when `_compressed_summary` is 0, `display_kind` is null and its content is not empty. The turn is kept when the rows after it, up to the next user row, include no `tool` row, no assistant row with non-empty `tool_calls`, and at least one assistant reply with text.
   - Each distinct text is kept once, across all the databases. Distinct means the SHA-256 of the stripped text.
   - The context is the earlier user and assistant rows as `role: text`, cut to the last `--context` characters (default 2000).
   - `--dry-run` prints counts for each named folder (user, tool, unanswered, duplicate, kept) and calls no model. A named folder with no rows prints as `user 0`, so a path that matches nothing shows up.
   - `--limit N` takes the first N prompts not yet finished, in database order and then message order. A rerun with the same limit therefore moves on to the next N.
3. **Two calls per prompt.** One `claude -p` answers with `claude-haiku-4-5-20251001`; a second grades with `claude-opus-5-6`. Both models can be changed by flag; no config was edited.
   - These two defaults come from the build instruction of 2026-12-23 ("claude-haiku-4-5-20251001 answers, claude-opus-5-6 grades, both overridable by flag, no config edit"). The defaults are not read from `kgme.toml`.
   - If a model id is not served, the run says so: each failed call prints its exit code and the first line of stderr, and the run stops when its first two prompts both fail. The live call under Pending checks the grader id.
   - `ANTHROPIC_API_KEY` is removed from the child's environment, so the calls bill the Claude plan, not the API.
   - The arguments are `--safe-mode --strict-mcp-config --no-session-persistence --max-turns 1 --output-format json --system-prompt TEXT --model ID --tools ""`.
   - The prompt goes in on stdin, as `arbiter_argv` does. Each call runs in a fresh empty temporary folder, with the `CLAUDE*` and `KGME_LOOP*` variables removed.
   - The grader sees the context, the message and the cheap answer, never the recorded reply. It returns `{"verdict": "pass"|"fail", "reason": …}`.
4. **Rows go to `<scratch_dir>/picker/rows.jsonl`** in the main checkout, which is untracked.
   - A row is written only after both calls succeed, so a failed call leaves the prompt for the next run. A rerun skips keys that are already there.
   - The ledger gets one `outcome` per command (`job: picker`, key `picker:replay`, `picker:label` or `picker:fit`). It carries counts and model ids, and no prompt text, answer, reason or folder.
5. **`kgme picker label [--count 30]`** prints the context, message and answer of unlabelled rows, without the verdict or reason, until 30 are labelled in all. Each pass or fail goes to `labels.jsonl`. `s` skips a row and `q` stops.
6. **`kgme picker fit`** trains an L2-regularised logistic regression by batch gradient descent, in plain Python.
   - Features: 512 hashed word buckets (SHA-256, not Python's `hash`, so results are the same on every run), the log length of the prompt and of the context, and the log turn position.
   - It holds out one session at a time, or one row at a time when there is only one session.
   - It prints the pass rate with a Wilson 95% interval, agreement with Michou's labels, the held-out AUC and its gain over chance. It also prints the share of prompts that can be sent cheap at 95% passing: the largest top-scored group, of at least 20 prompts, that passes at 95% or more. Beside the share it prints that group's pass count and Wilson lower bound.
   - The cut-off is chosen after the held-out labels are seen. With no real signal and a 90% base rate, it can still clear 95% by chance, about one run in five at 200 rows (review cycle 1, F4). So read the share together with its lower bound.

## Verification
- `uv run --frozen pytest -q tests/test_picker.py`: 23 passed.
- A stubbed `subprocess.run` shows that `run_claude` runs in an empty folder, with no `CLAUDE*` variables and no API key, the prompt on stdin, and the argv from `call_argv`.
- New code carries no docstrings or comments (ADR-034, decisions 1 and 2), so review cycle 1's F1 was not applied. Each test is marked `blocking` and runs against its own settings dict and a temporary root, so none reads `kgme.toml`.
- The handoff's tests:
  - The fixture database has a tool turn, a duplicate, an unnamed folder, a `cron` source, a compressed summary and a `display_kind` row. All are left out.
  - The database's SHA-256 is the same after a run.
  - With a stubbed model: four calls for two prompts, none on a rerun, none on a dry run.
  - No prompt text, answer, reason or folder appears in the ledger events.
  - `fit` gives AUC > 0.9 on a separable fixture. On random labels it gives AUC within 0.2 of 0.5 and a cheap share of 0.
- `claude --help` (checked 2026-12-23) lists every flag used. `--safe-mode` turns off CLAUDE.md, skills, plugins, hooks and MCP servers. The live call with the prompt on stdin has not been tried from this sandbox.
- `make check` runs at the review, outside the sandbox.

## Pending (the conductor's, after landing)
1. Acceptance step 2: `uv run kgme picker replay --db <each Hermes database> --cwd <each folder> --dry-run` on the real databases prints counts for each folder.
2. The replay itself, then `kgme picker label` (Michou's 30 labels) and `kgme picker fit`, read as the handoff's "Reading the result" says.
3. One live call to confirm that the prompt on stdin works with these flags, and that the input token count is close to the 529 measured with no home files.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Folder match is exact `cwd` equality, not a prefix, so naming the home folder does not pull in every project under it | 2 | 0.2 | 0.4 | no |
| The cheap share counts only groups of 20 or more, so a lucky handful does not read as a gain | 2 | 0.2 | 0.4 | no |
| A dry run writes no ledger event | 1 | 0.1 | 0.1 | no |
