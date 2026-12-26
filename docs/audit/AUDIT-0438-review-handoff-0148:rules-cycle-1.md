---
id: AUDIT-0438
type: report
status: final
handoff: HANDOFF-0148:rules
author: codex
source: inferred
sources: ["HANDOFF-0148:rules", "staged diff sha256 3cdb875dc2337aa426f7fe1693c6656e95ce1cd75c255f8b57b8a6b152a41590"]
tier: 2
created: 2026-12-25T17:45:26-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0148:rules, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `3cdb875dc2337aa426f7fe1693c6656e95ce1cd75c255f8b57b8a6b152a41590`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 8 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `kgme/checks/stale_rule.py:62`, `tests/test_rules.py:211` | What 3 and the first red-first test say "lint" refuses stale wording. The check is built and reached only through `kgme rule check`; nothing in `kgme lint` or `make check` calls it, so no gate keeps the page current. The cause is the handoff: `kgme/commands/lint.py` is not in its Outputs, and the checks folder is wired by hand, not discovered. The report states this (item 2 and "To wire lint"). | A follow-up handoff that names `kgme/commands/lint.py`, after the listed stale lines are fixed. The integration review should hold acceptance item 2 open until then. |
| F2 | advisory | `kgme/hooks/pre_tool_guard.py:187` | What 6 is built in the guard but cannot take effect: the report (item 3) says the `loose` launch's deny list in `.claude/settings.json` still refuses the opened path, and the fix sits in `kgme/session_logic.py`, outside the Outputs. `docs/rules.md` is therefore absent from this diff, with its text in the audit as the Outputs clause allows. | The same follow-up handoff names `kgme/session_logic.py`; HANDOFF-0149 depends on it. |
| F3 | advisory | `kgme/rules.py:164` | What 1 caps the page at 6,000 characters. The code caps only the carried text (title plus topics). The frontmatter, intro line and "Replaced wording" section are uncounted, and the last grows with every `rule set`. The report gives 5,906 carried, so the file as drafted is already over 6,000 by my estimate (not measured). | Conductor rules which is meant. If the file, measure `render(changed)`. |
| F4 | advisory | `kgme/rules.py:17`, `kgme/rules.py:114` | The quote requirement follows the handoff's letter (providers, tiers, budgets, his acts). Rules under `land`, `review` and `agents` with no held word, such as `land.green`, `review.who` and `agents.conductor`, can be rewritten by the conductor with no quote. | Consider adding `land` and `review` to `HELD_TOPICS`. |
| F5 | advisory | `kgme/roles_run.py:122`, `tests/test_rules.py:275` | `rules` is not in `roles.FIELDS` or `OPTIONAL`, so a role file that names topics draws the advisory "fields not in the registry: rules" on every lint. The test injects the field by patching `read_runnable`, so no role file carrying it is exercised. `kgme/roles.py` is outside the Outputs. | Add `rules` to `OPTIONAL` in the follow-up. |
| F6 | advisory | `kgme/atlas_read.py:235` | With no handoff (`--around` only, which is how `roles_run.read_slice` calls it), every ADR, audit and closed handoff is excluded, even one named as a seed. This is the handoff's letter, and no role slice names such a path today (grep of `roles/` is empty). | Either keep an explicitly named seed, or say in the reader that `--around` never returns history. |
| F7 | advisory | `kgme/rules_io.py:249` | A committed page that does not parse is carried raw and whole: frontmatter, stored patterns and no cap. | Carry nothing and record `rules_error`, as a missing page does. |
| F8 | advisory | `docs/audit/2026-12-25-current-rules.md:324` | The task asks for red before, green after. The report says the code came first; its evidence is 19 one-line mutations, 18 caught. The new test files import new modules, so they were trivially red beforehand. | None in this diff; a note for the weekly review. |
| F9 | cosmetic | `kgme/hooks/pre_tool_guard.py:1`, `tests/test_rules.py:1`, `docs/audit/2026-12-25-current-rules.md:1` | Over ADR-015's "about 300 lines": 350, 344 and 333. `kgme/roles_run.py` (307) and `kgme/atlas_slice.py` (301) are at the line. | Move `read_opened` and its three helpers to their own hook module when a handoff may name a new file. |
| F10 | cosmetic | `kgme/roles_run.py:122`, `kgme/rules_io.py:77`, `kgme/atlas_slice.py:117` | `read_topics`, `read_since` and `read_history` are pure but carry the effect prefix. `atlas_slice.py` already does this (`read_seeds`), so the "one grep" property was not clean before. | Rename to `topics_of`, `since_of`, `history_of` in a later pass. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `kgme/checks/stale_rule.py:62`, `tests/test_rules.py:211` | What 3 and the first red-first test say "lint" refuses stale wording. The check is built and reached only through `kgme rule check`; nothing in `kgme lint` or `make check` calls it, so no gate keeps the page current. The cause is the handoff: `kgme/commands/lint.py` is not in its Outputs, and the checks folder is wired by hand, not discovered. The report states this (item 2 and "To wire lint"). | A follow-up handoff that names `kgme/commands/lint.py`, after the listed stale lines are fixed. The integration review should hold acceptance item 2 open until then. |
| F2 | advisory | `kgme/hooks/pre_tool_guard.py:187` | What 6 is built in the guard but cannot take effect: the report (item 3) says the `loose` launch's deny list in `.claude/settings.json` still refuses the opened path, and the fix sits in `kgme/session_logic.py`, outside the Outputs. `docs/rules.md` is therefore absent from this diff, with its text in the audit as the Outputs clause allows. | The same follow-up handoff names `kgme/session_logic.py`; HANDOFF-0149 depends on it. |
| F3 | advisory | `kgme/rules.py:164` | What 1 caps the page at 6,000 characters. The code caps only the carried text (title plus topics). The frontmatter, intro line and "Replaced wording" section are uncounted, and the last grows with every `rule set`. The report gives 5,906 carried, so the file as drafted is already over 6,000 by my estimate (not measured). | Conductor rules which is meant. If the file, measure `render(changed)`. |
| F4 | advisory | `kgme/rules.py:17`, `kgme/rules.py:114` | The quote requirement follows the handoff's letter (providers, tiers, budgets, his acts). Rules under `land`, `review` and `agents` with no held word, such as `land.green`, `review.who` and `agents.conductor`, can be rewritten by the conductor with no quote. | Consider adding `land` and `review` to `HELD_TOPICS`. |
| F5 | advisory | `kgme/roles_run.py:122`, `tests/test_rules.py:275` | `rules` is not in `roles.FIELDS` or `OPTIONAL`, so a role file that names topics draws the advisory "fields not in the registry: rules" on every lint. The test injects the field by patching `read_runnable`, so no role file carrying it is exercised. `kgme/roles.py` is outside the Outputs. | Add `rules` to `OPTIONAL` in the follow-up. |
| F6 | advisory | `kgme/atlas_read.py:235` | With no handoff (`--around` only, which is how `roles_run.read_slice` calls it), every ADR, audit and closed handoff is excluded, even one named as a seed. This is the handoff's letter, and no role slice names such a path today (grep of `roles/` is empty). | Either keep an explicitly named seed, or say in the reader that `--around` never returns history. |
| F7 | advisory | `kgme/rules_io.py:249` | A committed page that does not parse is carried raw and whole: frontmatter, stored patterns and no cap. | Carry nothing and record `rules_error`, as a missing page does. |
| F8 | advisory | `docs/audit/2026-12-25-current-rules.md:324` | The task asks for red before, green after. The report says the code came first; its evidence is 19 one-line mutations, 18 caught. The new test files import new modules, so they were trivially red beforehand. | None in this diff; a note for the weekly review. |
| F9 | cosmetic | `kgme/hooks/pre_tool_guard.py:1`, `tests/test_rules.py:1`, `docs/audit/2026-12-25-current-rules.md:1` | Over ADR-015's "about 300 lines": 350, 344 and 333. `kgme/roles_run.py` (307) and `kgme/atlas_slice.py` (301) are at the line. | Move `read_opened` and its three helpers to their own hook module when a handoff may name a new file. |
| F10 | cosmetic | `kgme/roles_run.py:122`, `kgme/rules_io.py:77`, `kgme/atlas_slice.py:117` | `read_topics`, `read_since` and `read_history` are pure but carry the effect prefix. `atlas_slice.py` already does this (`read_seeds`), so the "one grep" property was not clean before. | Rename to `topics_of`, `since_of`, `history_of` in a later pass. |

## Verdict

PASS: no blocking finding stands open.

## Notes

- **Reviewed:** sha256 prefix `3cdb875dc2337aa4`, matching the `.sha` file. I ran nothing, so the green half of the acceptance check is the builder's claim, not mine. The gate outside the sandbox decides it.
- **Static checks that held:**
  - Every helper the new code calls exists with the signature used (`yes_io.read_answer`, `sync_git.write_lock`, `commit.check_quiet`, `clean_fs.read_regular_bytes`, `loop_outputs.parse_outputs`, `paths.handoff_dir` and the rest).
  - `kgme/commands/rule.py` meets the command loader's contract (`build_parser` plus `run`).
  - `session.write_note` writes the `session:<level>` note from `kgme.session` under the same run id the guard looks up.
  - The report's test counts match the files: 74 and 41.
- **Guard, which is safety code:** I found no way through.
  - The opening needs one path key, an exact entry in both the run's list and the main checkout's open handoff, a `loose` start note, and no link, folder or second spelling.
  - `decide` compares the whole resolved path tuple, so a second path or another working directory refuses.
  - Every doubt fails closed.
  - The case-folding change to `is_human_path` only widens refusal.
  - This diff touches `kgme/hooks/`, so it lands on two PASSes.
- **Docstrings:** the review prompt asks for ADR-015 docstrings, and the new modules have none. I raised no finding because ADR-034 (accepted, amends ADR-015) forbids them unless Michou asks.
- **Other ADR-015 points:** no `TODO`, no `shell=True`, git calls go through `run_git` argument lists, no new dependency, and every test file carries the `blocking` class marker.
- **Handoff tests:** all five bullets have a test, with the F1 caveat that bullet 1 runs `kgme rule check`, not lint.
- **For the integration review, from the report:**
  - Acceptance item 2 is not met: old Nous wording stands in `kgme.toml:194-196`, the conductor's persona and skill, and one open handoff.
  - `data.nous` was written from HANDOFF-0150 and the build message, not from the vault note.
  - Plain `tight` and `work` sessions and the crew planner do not carry the page.
  - Six conflicts between rulings are listed for the conductor.
