---
id: AUDIT-0441
type: report
status: final
handoff: HANDOFF-0148:rules
author: codex
source: inferred
sources: ["HANDOFF-0148:rules", "staged diff sha256 3cdb875dc2337aa426f7fe1693c6656e95ce1cd75c255f8b57b8a6b152a41590"]
tier: 2
created: 2026-12-25T18:36:26-08:00
period: 2026-12-25
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0148:rules, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `3cdb875dc2337aa426f7fe1693c6656e95ce1cd75c255f8b57b8a6b152a41590`. Verdict **PASS**: blocking 0, transient 0, cosmetic 2, advisory 11 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `kgme/checks/stale_rule.py:62`, `tests/test_rules.py:211` | What 3 and the first red-first test say "lint" refuses stale wording. Only `kgme rule check` reaches the check; neither `kgme lint` nor `make check` calls it, so no gate keeps the page current. `kgme/commands/lint.py` is not in the Outputs, and the report says so. | A follow-up handoff that names `kgme/commands/lint.py`, after the listed stale lines are fixed. The integration review should hold acceptance item 2 open until then. |
| F2 | advisory | `kgme/hooks/pre_tool_guard.py:187` | What 6 is built in the guard but cannot take effect: the report says the `loose` deny list in `.claude/settings.json` still refuses the opened path, and the fix sits in `kgme/session_logic.py`, outside the Outputs. `docs/rules.md` is therefore absent, with its text in the audit as the Outputs clause allows. | The follow-up also names `kgme/session_logic.py`; HANDOFF-0149 depends on it. |
| F3 | advisory | `kgme/rules.py:164` | What 1 caps the page at 6,000 characters, but only the carried text is measured. Frontmatter, intro and "Replaced wording" are uncounted, and the last grows with `rule set`. With 5,906 carried, the file as drafted is very likely over 6,000 (not measured). | The conductor rules which is meant. If the file, measure `render(changed)`. |
| F4 | advisory | `kgme/rules.py:17`, `kgme/rules.py:114` | The quote requirement follows the handoff's letter. Rules under `land`, `review` and `agents` with no held word, such as `land.green`, `review.who` and `agents.conductor`, can be rewritten with no quote. | Consider adding `land` and `review` to `HELD_TOPICS`. |
| F5 | advisory | `kgme/roles_run.py:122`, `tests/test_rules.py:275` | `rules` is not a registered role field, so a role file that names topics draws an advisory on every lint. The test patches `read_runnable`, so no role file carrying the field is exercised. `kgme/roles.py` is outside the Outputs. | Add `rules` to `OPTIONAL` in the follow-up. |
| F6 | advisory | `kgme/atlas_read.py:235` | With `--around` and no handoff, every ADR, audit and closed handoff is excluded, even one named as a seed. This follows the handoff's letter. | Keep an explicitly named seed, or say in the reader that `--around` never returns history. |
| F7 | advisory | `kgme/rules_io.py:249` | A committed page that does not parse is carried raw and whole: frontmatter, stored patterns and no cap. | Carry nothing and record `rules_error`, as a missing page does. |
| F8 | advisory | `docs/audit/2026-12-25-current-rules.md:324` | The task asks for red before, green after. The report says the code came first; its evidence is 19 one-line mutations, 18 caught. | None in this diff; a note for the weekly review. |
| F9 | cosmetic | `kgme/hooks/pre_tool_guard.py:1`, `tests/test_rules.py:1`, `docs/audit/2026-12-25-current-rules.md:1` | These files are over ADR-015's "about 300 lines". `kgme/roles_run.py` and `kgme/atlas_slice.py` are at the line. | Move `read_opened` and its helpers to their own hook module when a handoff may name a new file. |
| F10 | cosmetic | `kgme/roles_run.py:122`, `kgme/rules_io.py:77`, `kgme/atlas_slice.py:117` | `read_topics`, `read_since` and `read_history` are pure but carry the effect prefix. | Rename to `topics_of`, `since_of`, `history_of` in a later pass. |
| F11 | advisory | `kgme/session.py:200` | What 5 says launches carry the rules. `kgme session tight` and `work`, the crew planner and Codex sessions do not; only `loose`, the cheap lane and `agent run` do. The report states this (item 4 and "Other gaps"), and the files that would fix it are outside the Outputs. | The follow-up names `kgme/session.py` and `kgme/crew_io.py` and covers the Codex route. The integration review should count What 5 as partial. |
| F12 | advisory | `kgme/rules.py:17` | `HELD_WORDS` has send, buy and delete but not publish, submit or sign, which are also acts done in his name. A new rule such as `agents.publish` "Agents publish reports on their own." is accepted with no quote. The list does cover ADR-040 §7, so this is not blocking. | Add `publish\w*`, `submi\w*` and `sign\w*` to the pattern, with a test. |
| F13 | advisory | `kgme/checks/stale_rule.py:25` | `compiled` replaces each space in a pattern with `(?:[\s#>])+`, so `work ?on` becomes a lazy `+?` that requires a space. It silently stops matching "workon". | Refuse a quantifier or character class that touches a space in `pattern_problem`, or substitute the gap only between plain words. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | `kgme/checks/stale_rule.py:62`, `tests/test_rules.py:211` | What 3 and the first red-first test say "lint" refuses stale wording. Only `kgme rule check` reaches the check; neither `kgme lint` nor `make check` calls it, so no gate keeps the page current. `kgme/commands/lint.py` is not in the Outputs, and the report says so. | A follow-up handoff that names `kgme/commands/lint.py`, after the listed stale lines are fixed. The integration review should hold acceptance item 2 open until then. |
| F2 | advisory | `kgme/hooks/pre_tool_guard.py:187` | What 6 is built in the guard but cannot take effect: the report says the `loose` deny list in `.claude/settings.json` still refuses the opened path, and the fix sits in `kgme/session_logic.py`, outside the Outputs. `docs/rules.md` is therefore absent, with its text in the audit as the Outputs clause allows. | The follow-up also names `kgme/session_logic.py`; HANDOFF-0149 depends on it. |
| F3 | advisory | `kgme/rules.py:164` | What 1 caps the page at 6,000 characters, but only the carried text is measured. Frontmatter, intro and "Replaced wording" are uncounted, and the last grows with `rule set`. With 5,906 carried, the file as drafted is very likely over 6,000 (not measured). | The conductor rules which is meant. If the file, measure `render(changed)`. |
| F4 | advisory | `kgme/rules.py:17`, `kgme/rules.py:114` | The quote requirement follows the handoff's letter. Rules under `land`, `review` and `agents` with no held word, such as `land.green`, `review.who` and `agents.conductor`, can be rewritten with no quote. | Consider adding `land` and `review` to `HELD_TOPICS`. |
| F5 | advisory | `kgme/roles_run.py:122`, `tests/test_rules.py:275` | `rules` is not a registered role field, so a role file that names topics draws an advisory on every lint. The test patches `read_runnable`, so no role file carrying the field is exercised. `kgme/roles.py` is outside the Outputs. | Add `rules` to `OPTIONAL` in the follow-up. |
| F6 | advisory | `kgme/atlas_read.py:235` | With `--around` and no handoff, every ADR, audit and closed handoff is excluded, even one named as a seed. This follows the handoff's letter. | Keep an explicitly named seed, or say in the reader that `--around` never returns history. |
| F7 | advisory | `kgme/rules_io.py:249` | A committed page that does not parse is carried raw and whole: frontmatter, stored patterns and no cap. | Carry nothing and record `rules_error`, as a missing page does. |
| F8 | advisory | `docs/audit/2026-12-25-current-rules.md:324` | The task asks for red before, green after. The report says the code came first; its evidence is 19 one-line mutations, 18 caught. | None in this diff; a note for the weekly review. |
| F9 | cosmetic | `kgme/hooks/pre_tool_guard.py:1`, `tests/test_rules.py:1`, `docs/audit/2026-12-25-current-rules.md:1` | These files are over ADR-015's "about 300 lines". `kgme/roles_run.py` and `kgme/atlas_slice.py` are at the line. | Move `read_opened` and its helpers to their own hook module when a handoff may name a new file. |
| F10 | cosmetic | `kgme/roles_run.py:122`, `kgme/rules_io.py:77`, `kgme/atlas_slice.py:117` | `read_topics`, `read_since` and `read_history` are pure but carry the effect prefix. | Rename to `topics_of`, `since_of`, `history_of` in a later pass. |
| F11 | advisory | `kgme/session.py:200` | What 5 says launches carry the rules. `kgme session tight` and `work`, the crew planner and Codex sessions do not; only `loose`, the cheap lane and `agent run` do. The report states this (item 4 and "Other gaps"), and the files that would fix it are outside the Outputs. | The follow-up names `kgme/session.py` and `kgme/crew_io.py` and covers the Codex route. The integration review should count What 5 as partial. |
| F12 | advisory | `kgme/rules.py:17` | `HELD_WORDS` has send, buy and delete but not publish, submit or sign, which are also acts done in his name. A new rule such as `agents.publish` "Agents publish reports on their own." is accepted with no quote. The list does cover ADR-040 §7, so this is not blocking. | Add `publish\w*`, `submi\w*` and `sign\w*` to the pattern, with a test. |
| F13 | advisory | `kgme/checks/stale_rule.py:25` | `compiled` replaces each space in a pattern with `(?:[\s#>])+`, so `work ?on` becomes a lazy `+?` that requires a space. It silently stops matching "workon". | Refuse a quantifier or character class that touches a space in `pattern_problem`, or substitute the gap only between plain words. |

## Verdict
PASS: no blocking finding stands open.

## Notes
- **Reviewed:** sha256 prefix `3cdb875dc2337aa4`, matching `logs/scratch/review-handoff-0148-rules.sha`. I did not recompute the hash, and I ran no tests or commands.
- **Guard opening:** I read it against `decide`, the launcher's `session:loose` note and `read_places`. The handoff is read from the main checkout, the other fences still apply, and `memory/` stays closed. I found no way past it in the file-tool path.
- **Rule setting:** the quote goes through the same `read_answer` as `kgme yes`. One message can change several different keys within 24 hours, and a test expects that. The conductor's marker does not block `kgme rule set`, and builder markers do.
- **Integration review:** three things are not met by this task alone. Acceptance item 2 is open (F1, F2: no page, no lint wiring, and stale Nous wording still in `kgme.toml` and elsewhere). What 6 is inert (F2). What 5 is partial (F11).
- **Page content:** I spot-checked the Nous rule against HANDOFF-0150 and a few numbers against the charter, ADR-035 and ADR-040. This is not the ten-rule judgement of acceptance item 3.
- **Docstrings:** the new files have none. The diff's rule map says ADR-034 replaced that part of ADR-015, so I raised no finding.
