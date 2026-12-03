---
id: ADR-034
type: decision
status: accepted
created: 2026-12-02T20:50:00-08:00
author: claude-code
source: stated
sources: ["ADR-015", "control/review/prompt.md", "memory/inbox/friction-log.md (2026-12-02 20:34)"]
tier: 2
supersedes: null
---

# ADR-034: No comments in code unless Michou asks (amends ADR-015)

*Drafted by the conductor from Michou's words of 2026-12-02. It changes ADR-015, `CLAUDE.md` and the reviewer's prompt, so it needs his acceptance and his commit.*

## Context
Michou, 2026-12-02:
- "no comments anywhere unless i specifically ask. i hate that my agents are wasting tokens on writing comments and then that causes other agents to waste time reading them."
- "and fuck adr 15 and its comment bullshit"

What the record says today:
- **ADR-015 asks for the opposite in three lines.** "each file opens with a docstring stating purpose, inputs, outputs, and side effects" (line 25); "Comments explain *why*, never *what*" (line 38); a function the reviewer cannot explain "from its name and docstring" is rewritten (line 49).
- **The reviewer enforces it.** `control/review/prompt.md` line 5 tells every reviewer to judge a diff for "docstrings stating purpose, inputs, outputs, and side effects". On 2026-12-02 a review of HANDOFF-0079's first task listed two helpers without docstrings as a finding (AUDIT-0248, F2).
- **So builders write them because they are told to.** `kgme/crew_io.py` alone holds about 26 docstrings, several citing a review cycle or an audit by number.
- **One line of ADR-015 already agrees with him.** "If a shorter form needs a comment to be understood, the longer form wins" (line 26).

## Decision
1. **No comments.** Code written on this machine, in any language, carries no comment unless Michou asks for one, in the session or in the handoff. An ask covers the file or the change it names, and nothing after it.
2. **A docstring is a comment.** The same rule holds for docstrings, on modules, classes and functions. Names, type hints and tests say what code does and what it touches. ADR-015's effect names (`read_*`, `write_*`, `fetch_*`, `run_*`) stay and carry the side effects.
3. **What is not a comment:** a line a tool reads, such as a shebang, `# noqa`, `# type: ignore` or `# fmt: skip`. These stay, bare, with no words after them.
4. **History never goes in code.** A review cycle, an audit id, a handoff id or "why it was changed" belongs in the commit message and the audit.
5. **Files Michou writes are outside the rule:** `kgme.toml` and its key descriptions, Markdown, and anything under `docs/` and `memory/`.
6. **Code holds the rule.** The gate refuses a diff that adds a comment or a docstring outside decision 3. A reviewer no longer asks for either.
7. **What is already written is removed by a script, not by agents,** in one mechanical change of its own, after decision 6 is in place.

## Alternatives considered
- **Comments banned, docstrings kept** (what ADR-015's text suggests when only line 38 is struck). Michou's cost is the same for both, and an exception for docstrings is where the comments would move. Strike decision 2 if you want docstrings kept.
- **A sentence in the instruction files only.** The reviewer's prompt would still ask for docstrings, and builders would be told two opposite things.
- **Agents remove the existing ones as they pass.** It spends tokens on the thing the rule exists to stop, and it widens every diff.

## Consequences
- **ADR-015:** line 38's first sentence and the docstring clauses of lines 25 and 49 no longer apply. Its standard, that Michou can read any file cold in ten minutes, now rests on names, plain code and tests.
- **`control/review/prompt.md`** loses "docstrings stating purpose, inputs, outputs, and side effects" and gains the rule. His diff.
- **`CLAUDE.md`, Conventions,** gains one line. His diff.
- **The home-level instruction files** gain the rule so that it holds outside KGME: the three live ones today, and the home layer's global file, which is at its 3,000 character limit and needs something cut to fit it.
- **A handoff builds decisions 6 and 7.** Not drafted yet.
- **Not verified:** whether `kgme atlas` reads module docstrings as text. Nothing under `kgme/` reads them through Python's own lookup. The handoff checks this before anything is removed.
- **Until this is accepted and applied,** the conductor puts the rule in each builder's brief and, as arbiter, rejects a finding that asks for a comment or a docstring.

## How to check it
After the handoff lands: a staged diff that adds one comment line is refused by `kgme review` with the file and line named.
