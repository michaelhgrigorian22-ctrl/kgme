---
id: AUDIT-0445
type: report
status: final
handoff: HANDOFF-0160
author: claude-code
source: inferred
sources: ["HANDOFF-0160", "HANDOFF-0148", "AUDIT-0429", "AUDIT-0438", "AUDIT-0441", "ADR-034"]
tier: 2
created: 2026-12-25T19:20:00-08:00
period: 2026-12-25
---

# HANDOFF-0160, part 1: the launcher leaves room for the opened path

Built on `crew/HANDOFF-0160/launcher`.

## What is not done, first
1. **`docs/rules.md` is not in this diff.** The conductor moved part 2 to HANDOFF-0161, because landing this branch closes HANDOFF-0160. So acceptance lines 2 (`kgme rule list` prints 51 rules) and 3 (the next launch carries the page) are not met by this task.
2. **A new file is no longer covered by the settings.** While a run has `docs/rules.md` open, the line `Edit(/docs/*.md)` is replaced by one line for each file that exists at launch. A `docs/` page created after that has no line. The guard still refuses it to the file tools, and a test shows that. A program started from Bash is not seen by the guard. I did not measure whether the sandbox stops such a program from creating a new page in the workspace. The merge gate refuses a file outside the Outputs either way.

## What works now
**1. The launcher (`kgme/session.py`, `kgme/session_logic.py`).** A `loose` launch drops a deny line only when all of this holds:
- this run's own Outputs name the exact path, and so does the open handoff in the main checkout;
- the guard's own functions would open it. They are called, not copied: `exact_entry`, `is_human_path`, `is_never_opened` and `is_blocklisted`, and the hook's own path and handoff checks. The one check left out is the ledger's `loose` note, which is written after this step; the launcher knows the level itself;
- exactly one deny line covers it, in the plain form `Edit(/folder/...)`.

In place of that line come lines for every other file it covers. They are listed by git from the main checkout and from the workspace, with untracked and ignored files. Any doubt about any opened path keeps the whole list and records `opening_error` in the start note: a link, a file name that cannot be written as a plain rule, two handoffs with the id, a handoff that cannot be read, a git failure. When it works, the note records `opened`.

`memory/` never opens. A note named beside `docs/rules.md` stays denied by its own line.

On the real deny list, `docs/rules.md` swaps `Edit(/docs/*.md)` for eight lines: `DEBT`, `README`, `STATUS`, `charter`, `corrections`, `roadmap`, `schema-v1` and `toolbox`. It took 0.06 seconds.

**2. His quote (`kgme/rules.py`).** Every rule under `land` and `review` needs it, and so does any rule that speaks of publishing, submitting or signing, in their forms. Nothing was taken off the list.

**3. Stale patterns (`kgme/checks/stale_rule.py`).** A quantifier after a space is refused, and so is a `[...]` class that holds a space or stands next to one. Both patterns of the page's "Replaced wording" section still pass and still match. A quantifier before a space, as in `nous\S? (`, works and is allowed. `work [oi]n` would have worked too; it is refused because the handoff says "touching", and `(o|i)` does the same.

**4. A broken page (`kgme/rules_io.py`).** It is not carried, and the launch records `rules_error`. One result to know: a role that names topics used to be refused on a broken page. It now starts without rules, as it does when the page is missing.

**5. `rules` is a known optional field of a role (`kgme/roles.py`).**

## What was tested
- **Red first:** 51 of the new cases failed before any code was written, and pass now. They cover each of the five items.
- **Green before and after, on purpose:** the 12 byte-for-byte cases. They compare the whole settings text of a launch that opens nothing with an expected text built in the test. They passed on the old launcher and pass on the new one. They include `memory/notes/` in four spellings, folders and globs.
- **Also green before:** the cases where nothing may open (two covering lines, lines of another form, a doubt about one of two paths, a path named by the task or the handoff alone), the guard's refusal of a new file, and the patterns that must keep passing.
- **One test changed its meaning:** `test_a_page_that_does_not_parse_is_still_carried_whole` asserted what item 4 reverses. It is now `test_a_page_that_does_not_parse_is_not_carried`.
- **Red in this sandbox:** guard, crew, cheap lane and similar tests that write the main checkout's test ledger, start a sandbox inside this one, or need the network. The ones I opened fail for those reasons. I did not open every one; the review's gate runs outside the sandbox and decides.

## Other gaps
- `kgme/session.py` was over 300 lines and is now over 400. A module of its own needs an Output for it.
- The launcher calls two functions of the guard's hook whose names start with `_`. Renaming them needs `kgme/hooks/pre_tool_guard.py`, which is not in the Outputs.
- The new code has no comments and no docstrings (ADR-034).

## How to check it
`uv run --frozen pytest -q tests -k "rules_in_place or test_rules or stale_rule"`

## How to remove it
In `kgme/session.py`, take out `read_opening`, `read_opening_problem` and `read_covered`, and call `carry_policy` without `swaps`. The full deny list is then carried again. The other four items are one small change each.
