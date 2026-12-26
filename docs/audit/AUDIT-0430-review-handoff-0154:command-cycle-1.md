---
id: AUDIT-0430
type: report
status: final
handoff: HANDOFF-0154:command
author: codex
source: inferred
sources: ["HANDOFF-0154:command", "staged diff sha256 46d7c9b5ba9fe779e58df96f382404e389b5912224818b1d8586ac9550831457"]
tier: 2
created: 2026-12-25T16:43:19-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0154:command, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `46d7c9b5ba9fe779e58df96f382404e389b5912224818b1d8586ac9550831457`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 8 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_io.py:209 | Every extracted item's title is now written to the tracked ledger, which is in git and pushed by the post-commit hook, before the conductor files, asks or drops it. The titles pass the code, balance and employer screens first, and the report names the choice, but gives it no stakes × edge score. | Put it on the approval screen with its score. If Michou declines, key the note by item id only and show a restored item as "title in the mail". |
| F2 | advisory | kgme/intake_extract.py:269 | A ledger note or intent of an unexpected shape stops every `kgme intake` subcommand for good, because the ledger is append-only. The spots are the five-way unpack here, `STATUSES[route]` at kgme/intake_file.py:38, and `state["last_run"]` at kgme/intake_file.py:50 on a `state.json` without that key. Only this code writes those rows today. | Skip and count a row that does not parse, and read `last_run` with a default. |
| F3 | advisory | kgme/intake.py:229 | The `Subject` header is parsed under `policy.default` before the 20,000 character check, and `check_shape` bounds only `content-` lines. A subject of up to 100 KB therefore reaches the standard library's header parser unbounded. Whether that is slow is not verified; no test covers it. | Bound the subject line in `check_shape` and add a subject row to the growth test. |
| F4 | advisory | kgme/intake.py:210 | `check_shape` counts `multipart/` and long `content-` lines over the whole message, body included. An ordinary mail that quotes `multipart/` more than 20 times is held as "could not be parsed", which a release cannot lift. | Count only in header blocks, or give the hold its own reason. |
| F5 | advisory | kgme/capture.py:232 | `origin` is added by putting a second line inside the value of `source`. A template with no `source:` line would drop both silently and write the note as the template says. ADR-015 asks for explicit over clever. | Insert `origin` as its own key after `source`, and refuse when the template has no `source:` line. |
| F6 | advisory | kgme/commands/intake.py:9 | The default model id is a third literal copy of `claude-haiku-4-5-20251001` (kgme/picker.py:7, kgme.toml:97). ADR-015 puts configuration in the one TOML file. | Reuse `picker.ANSWER_MODEL` or read the default from `kgme.toml`. |
| F7 | advisory | kgme/intake_file.py:108 | Three effect-quarantine and size points. `refuse` prints without an effect name. `intake_file.py` holds logic (`restore`, `list_lines`, `choice_problem`) beside its `run_*` effects. `intake.py` (292), `intake_extract.py` (287) and `intake_io.py` (280) sit within 20 lines of the cap, held there partly by `# fmt: skip` signatures. | Move the pure restore and list logic to a logic module at the next change, and rename `refuse`. |
| F8 | advisory | tests/test_intake_command.py:106 | Four tests assert an absolute bound of under one second of processor time, on paths that also write the ledger and state. They can fail on a slow or loaded machine inside `make check`. | Keep the growth-ratio test as the gate and loosen or drop the absolute bounds. |
| F9 | cosmetic | kgme/commands/intake.py:20 | The help for `file` says "or as a reminder", while `--as` at line 35 also accepts `prepare` and carries no help text. | Reword the help line and add help to `--as`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_io.py:209 | Every extracted item's title is now written to the tracked ledger, which is in git and pushed by the post-commit hook, before the conductor files, asks or drops it. The titles pass the code, balance and employer screens first, and the report names the choice, but gives it no stakes × edge score. | Put it on the approval screen with its score. If Michou declines, key the note by item id only and show a restored item as "title in the mail". |
| F2 | advisory | kgme/intake_extract.py:269 | A ledger note or intent of an unexpected shape stops every `kgme intake` subcommand for good, because the ledger is append-only. The spots are the five-way unpack here, `STATUSES[route]` at kgme/intake_file.py:38, and `state["last_run"]` at kgme/intake_file.py:50 on a `state.json` without that key. Only this code writes those rows today. | Skip and count a row that does not parse, and read `last_run` with a default. |
| F3 | advisory | kgme/intake.py:229 | The `Subject` header is parsed under `policy.default` before the 20,000 character check, and `check_shape` bounds only `content-` lines. A subject of up to 100 KB therefore reaches the standard library's header parser unbounded. Whether that is slow is not verified; no test covers it. | Bound the subject line in `check_shape` and add a subject row to the growth test. |
| F4 | advisory | kgme/intake.py:210 | `check_shape` counts `multipart/` and long `content-` lines over the whole message, body included. An ordinary mail that quotes `multipart/` more than 20 times is held as "could not be parsed", which a release cannot lift. | Count only in header blocks, or give the hold its own reason. |
| F5 | advisory | kgme/capture.py:232 | `origin` is added by putting a second line inside the value of `source`. A template with no `source:` line would drop both silently and write the note as the template says. ADR-015 asks for explicit over clever. | Insert `origin` as its own key after `source`, and refuse when the template has no `source:` line. |
| F6 | advisory | kgme/commands/intake.py:9 | The default model id is a third literal copy of `claude-haiku-4-5-20251001` (kgme/picker.py:7, kgme.toml:97). ADR-015 puts configuration in the one TOML file. | Reuse `picker.ANSWER_MODEL` or read the default from `kgme.toml`. |
| F7 | advisory | kgme/intake_file.py:108 | Three effect-quarantine and size points. `refuse` prints without an effect name. `intake_file.py` holds logic (`restore`, `list_lines`, `choice_problem`) beside its `run_*` effects. `intake.py` (292), `intake_extract.py` (287) and `intake_io.py` (280) sit within 20 lines of the cap, held there partly by `# fmt: skip` signatures. | Move the pure restore and list logic to a logic module at the next change, and rename `refuse`. |
| F8 | advisory | tests/test_intake_command.py:106 | Four tests assert an absolute bound of under one second of processor time, on paths that also write the ledger and state. They can fail on a slow or loaded machine inside `make check`. | Keep the growth-ratio test as the gate and loosen or drop the absolute bounds. |
| F9 | cosmetic | kgme/commands/intake.py:20 | The help for `file` says "or as a reminder", while `--as` at line 35 also accepts `prepare` and carries no help text. | Reword the help line and add help to `--as`. |

## Verdict
PASS

## Notes
- **Reviewed:** sha256 prefix `46d7c9b5ba9fe779`, matching the `.sha` file. No test or command was run; everything below is from reading the patch and committed files.
- **Docstrings:** none are asked for. ADR-034 amends ADR-015 and a reviewer no longer requests comments or docstrings; the diff adds none.
- **ADR-015 otherwise:** no TODO, no `shell=True`, no subprocess and no new dependency. Every source module is under 300 lines, and a test enforces it.
- **Handoff items 1 to 8:** each has a test in the diff.
  - Items 2 and 3 (slow text, outage): the megabyte, growth-ratio and ten-failed-runs tests.
  - Item 4 (cleared folder): the cleared-folder test with a drifted title.
  - Item 5 (provenance): `tests/test_capture.py` and the filed-item test.
  - Items 6 to 8 (cheap model, two modules, his yes): the model-default, module-split and import-form tests.
- **Acceptance 2:** covered by `test_the_real_command_line_lists_what_is_missing`, which goes through `cli.main(["intake", "list"])`. Acceptance 1 (`make check`) is the integration review's measure.
- **Red-first evidence:** the report says only the slow-text and outage tests were run against the old code. The new test file imports a module that did not exist, so the task's check was red before in any case. The report gives no pass count for the green run.
- **Regex rewrites:** I traced `has_code_token`, `without_hidden` and `without_tags` against the old patterns. They accept the same inputs on the cases I tried, including a code starting mid-run after a hyphen and unclosed comments or scripts. Each scans once.
- **Restore path:** message results and releases restore by `Message-ID` digest, items by item id, and choices from `ok`-answered intents only. An intent closed as "ended before its outcome" does not count.
- **Not wired yet:** no code opens a mailbox, so `kgme intake read` from the real CLI always exits 2 with the login line. The report says so.
- **Provenance is a parameter, not a flag:** `origin` is on `capture_io.run_capture` only. `kgme/commands/capture.py` is outside this task's Outputs, so the `kgme capture` command line has no provenance option.
- **Classifier posture changed:** a missing `model.json` now trains from the planted examples in memory instead of holding every message, and `run_train` is gone. Nothing writes `model.json` any more, so the damaged-file hold is reachable only by a file placed by hand.
