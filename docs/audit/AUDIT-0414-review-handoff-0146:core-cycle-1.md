---
id: AUDIT-0414
type: report
status: final
handoff: HANDOFF-0146:core
author: codex
source: inferred
sources: ["HANDOFF-0146:core", "staged diff sha256 060b860324343112651e75d525cb0a19b71821dd87459a0c54db707c4da3edab"]
tier: 2
created: 2026-12-25T14:44:37-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0146:core, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `060b860324343112651e75d525cb0a19b71821dd87459a0c54db707c4da3edab`. Verdict **PASS**: blocking 0, transient 1, cosmetic 0, advisory 8 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_io.py:297 | A filed item becomes a note under `memory/notes/` through `kgme capture`, whose templates write `source: stated` and `author: human`. The title is a model's reading of a mail, and schema-v1 lines 71 and 72 reserve `stated` for what Michou said. The handoff names capture as the route and the report discloses the choice, so this is not the builder's error. | Take it to the integration review for a ruling: either capture gains a provenance argument (`inferred` with `sources`), or the "(from mail, through Instinct)" suffix is accepted as the marker. |
| F2 | advisory | kgme/intake_io.py:153 | State lives in `logs/scratch/intake/`, which `kgme clean` deletes. After a clean only `filed` is restored from the ledger. An item the conductor dropped or asked about comes back as pending, and every mail of the last 30 days is extracted again. A filed item is matched only if the model gives the same title again, so a drifted title can be filed twice. The report's line "a filed item stays filed" holds only with a repeatable title. | Restore `asked` and `dropped` from the `intake:tell:<id>` intents that are already written. Consider recording each read message's item ids in the outcome so a re-read needs no model. |
| F3 | advisory | kgme/intake.py:37 | Two patterns are quadratic on text an outsider can shape, and they run on up to 1 MB before the 20,000 character hold at kgme/intake_extract.py:143. `HIDDEN` rescans to the end for every unclosed `<!--` or `<script`. `CODE_TOKEN` (kgme/intake.py:48) does the same on a long `a-a-a-` run once the word "code" appears. A hung run holds the lock and repeats on the next run, because the message never gets a final result. Found by reading, not by running. | Apply the length hold before `screen_problem`. A held mail stores no text, so no code can leak. |
| F4 | advisory | tests/test_intake.py:418 | The test for "mail never counts as his yes" checks only `from kgme import ...`. A `from kgme.<module> import ...` or `import kgme.<module>` would pass unseen, and the existing `from kgme.intake import Mail, Rules, plain` already goes unchecked. Today's code is clean, so the test is weaker than its name without being wrong. | Check every `ImportFrom` whose module starts with `kgme` and every `Import` of `kgme.*` against the allowed set. |
| F5 | advisory | kgme/intake_io.py:1 | Three files pass ADR-015's limit of about 300 lines: `kgme/intake_io.py` at 372, `kgme/intake.py` at 337 and `tests/test_intake.py` at 423. `intake_io.py` also holds both the mailbox reader (`run_read`) and the filer (`run_act`, which imports `capture_io`). ADR-009 wants those as separate ends. | Split along the existing seam: the fetch and read half, and the filing half. That needs one more output path, which is the conductor's call. |
| F6 | advisory | kgme/intake_io.py:196 | Three runs with no answer from the extractor hold a mail for good, and nothing in the core releases a held mail. An outage of a few runs therefore costs real mail. Separately, `list_lines` (kgme/intake.py:335) prints every dropped and held row ever recorded, on every run. | Give the command task a release for held mail. List only rows since the last run, or cap the count. |
| F7 | advisory | kgme/intake.py:101 | The code reads two `[intake]` keys the report's table omits. `classify = false` switches the classifier off. `model` defaults to `models.builder`, the strongest tier, for every mail (kgme/intake.py:121), where ADR-025 puts the cheap tier at the bottom. | Add both keys to the report's table. Consider a cheaper default for extraction. |
| F8 | advisory | kgme/intake_io.py:271 | Intake writes ledger events as job `intake`, but has no `jobs/intake/` manifest and no `--dry-run`, which ADR-015 asks of every job. The handoff's Outputs name neither, and `picker` sets the same precedent. | Decide in the command task (after HANDOFF-0145) whether intake becomes a job folder with a manifest. |
| F9 | transient | tests/test_intake.py:1 | The sandbox is read-only, so I did not run pytest, ruff or `make check`. A hand count of the parametrized cases gives 58 and 33, which matches the report's 91. | Rely on the gate's own run of the acceptance command. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/intake_io.py:297 | A filed item becomes a note under `memory/notes/` through `kgme capture`, whose templates write `source: stated` and `author: human`. The title is a model's reading of a mail, and schema-v1 lines 71 and 72 reserve `stated` for what Michou said. The handoff names capture as the route and the report discloses the choice, so this is not the builder's error. | Take it to the integration review for a ruling: either capture gains a provenance argument (`inferred` with `sources`), or the "(from mail, through Instinct)" suffix is accepted as the marker. |
| F2 | advisory | kgme/intake_io.py:153 | State lives in `logs/scratch/intake/`, which `kgme clean` deletes. After a clean only `filed` is restored from the ledger. An item the conductor dropped or asked about comes back as pending, and every mail of the last 30 days is extracted again. A filed item is matched only if the model gives the same title again, so a drifted title can be filed twice. The report's line "a filed item stays filed" holds only with a repeatable title. | Restore `asked` and `dropped` from the `intake:tell:<id>` intents that are already written. Consider recording each read message's item ids in the outcome so a re-read needs no model. |
| F3 | advisory | kgme/intake.py:37 | Two patterns are quadratic on text an outsider can shape, and they run on up to 1 MB before the 20,000 character hold at kgme/intake_extract.py:143. `HIDDEN` rescans to the end for every unclosed `<!--` or `<script`. `CODE_TOKEN` (kgme/intake.py:48) does the same on a long `a-a-a-` run once the word "code" appears. A hung run holds the lock and repeats on the next run, because the message never gets a final result. Found by reading, not by running. | Apply the length hold before `screen_problem`. A held mail stores no text, so no code can leak. |
| F4 | advisory | tests/test_intake.py:418 | The test for "mail never counts as his yes" checks only `from kgme import ...`. A `from kgme.<module> import ...` or `import kgme.<module>` would pass unseen, and the existing `from kgme.intake import Mail, Rules, plain` already goes unchecked. Today's code is clean, so the test is weaker than its name without being wrong. | Check every `ImportFrom` whose module starts with `kgme` and every `Import` of `kgme.*` against the allowed set. |
| F5 | advisory | kgme/intake_io.py:1 | Three files pass ADR-015's limit of about 300 lines: `kgme/intake_io.py` at 372, `kgme/intake.py` at 337 and `tests/test_intake.py` at 423. `intake_io.py` also holds both the mailbox reader (`run_read`) and the filer (`run_act`, which imports `capture_io`). ADR-009 wants those as separate ends. | Split along the existing seam: the fetch and read half, and the filing half. That needs one more output path, which is the conductor's call. |
| F6 | advisory | kgme/intake_io.py:196 | Three runs with no answer from the extractor hold a mail for good, and nothing in the core releases a held mail. An outage of a few runs therefore costs real mail. Separately, `list_lines` (kgme/intake.py:335) prints every dropped and held row ever recorded, on every run. | Give the command task a release for held mail. List only rows since the last run, or cap the count. |
| F7 | advisory | kgme/intake.py:101 | The code reads two `[intake]` keys the report's table omits. `classify = false` switches the classifier off. `model` defaults to `models.builder`, the strongest tier, for every mail (kgme/intake.py:121), where ADR-025 puts the cheap tier at the bottom. | Add both keys to the report's table. Consider a cheaper default for extraction. |
| F8 | advisory | kgme/intake_io.py:271 | Intake writes ledger events as job `intake`, but has no `jobs/intake/` manifest and no `--dry-run`, which ADR-015 asks of every job. The handoff's Outputs name neither, and `picker` sets the same precedent. | Decide in the command task (after HANDOFF-0145) whether intake becomes a job folder with a manifest. |
| F9 | transient | tests/test_intake.py:1 | The sandbox is read-only, so I did not run pytest, ruff or `make check`. A hand count of the parametrized cases gives 58 and 33, which matches the report's 91. | Rely on the gate's own run of the acceptance command. |

## Verdict

PASS: no blocking finding stands open.

## Notes

I reviewed the staged diff with sha256 prefix `060b860324343112`, which matches the `.sha` file beside the patch.

**Dispositions verified.** `kgme/commands/intake.py` is absent from the diff, and the report says it waits for HANDOFF-0145. Acceptance step 2 is absent, and the report says it needs the mailbox. The report also says plainly that the code has never read a real mail or called the real extractor.

**Handoff tests.** Each of the seven "red first" items has a test:
- A forged sender and a failed sender check are covered by 13 cases.
- A forwarded instruction is extracted as text and nothing runs.
- The same deadline twice gives one item.
- A message with a code is dropped and the code is in no file.
- No due date with low certainty becomes ask.
- A message over the threshold reaches no model, and with the classifier off a planted injection still causes no action.
- The extractor is started with `--tools ""` and the mail on stdin.

**ADR-015 and ADR-034.**
- **Docstrings:** the diff has no docstrings or comments, which is what ADR-034 requires. That ADR amends ADR-015, so I raised nothing there.
- **Effects:** they are named `fetch_*`, `read_*`, `write_*` and `run_*`. The two logic modules import only `events` and `picker`.
- **Dependencies and subprocesses:** there is no new dependency, no `shell=True` and no TODO. The one subprocess is the existing `picker_io.run_claude`, called with an argument list.

**What the handoff's What leaves for integration.** The core marks an item `asked` but puts no line in the daily message, and *prepare* opens a task without a draft or plan. Both belong to the integration review.

**Three limits a cold reader should know:**
- **The sender check proves the service, not the account.** It shows the mail came from Instinct's domain. If Instinct sends every customer's mail from one shared address, another customer could reach this mailbox if they learn the address. I did not verify how Instinct sends. Items 3 and 7 of the handoff hold either way, because nothing acts on a mail.
- **The check trusts the provider's header handling.** It relies on the provider removing a forged `Authentication-Results` header or adding its own. The report asks for a trial of this before use, which is the right guard.
- **Title and who are unverified text.** Only the quote is checked against the mail. The model's title and "who" are what the conductor sees in the list, so the conductor must keep treating those lines as data.

**One small behaviour.** The conductor can lower a *prepare* item with no due date to *remind* (kgme/intake_io.py:367), which makes a reminder with no date.
