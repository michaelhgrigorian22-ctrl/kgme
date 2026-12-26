---
id: AUDIT-0451
type: report
status: final
handoff: HANDOFF-0161
author: claude-code
source: inferred
sources: ["HANDOFF-0161", "HANDOFF-0160", "AUDIT-0429", "ADR-044"]
tier: 2
created: 2026-12-25T20:15:00-08:00
period: 2026-12-25
---

# HANDOFF-0161: the rules page is written

Built on `crew/HANDOFF-0161/page`. The guard and the launcher let `docs/rules.md` through on the first try, with the Edit tool.

## What is not done, first
1. **`kgme rule list` and `kgme rule check` were not run.** This session's level does not list `kgme rule`, so it was refused in three forms: `uv run --frozen kgme rule list`, the same with `--project`, and `uv run kgme rule list`. The refusal begins: "Permission to use Bash has been denied because Claude Code is running in don't ask mode." I did not run it through a test instead. The counts below come from searches that use the command's own patterns. **Acceptance line 1 still needs the real command**, from the conductor or Michou.
2. **Acceptance line 3** (the next launch carries the page) is the conductor's to judge after landing.

## The page against its source
`git diff --no-index -U0 docs/audit/2026-12-25-current-rules.md docs/rules.md` removes the text before and after the fence, and changes three lines:

| Line of the page | Old | New |
|---|---|---|
| 6, `modified` | `17:00:00` | `20:10:00`, the time of writing to the minute |
| 20, `his.alerts` | three a day at most (ADR-043) | once per problem, with no daily limit (ADR-043, ADR-044) |
| 32, `data.nous` | open for reviews; note `01MAQK94ETK655CTMP8BSC8HYR` | open for building and reviews; note `01MAQKRN1XRJXVCN75M8ZPP4CA` |

## Counts
- **Rules: 51.** Lines of the page that match the form of a rule line (`grep -c`, through the search tool).
- **Carried text: 5,946 characters; the cap is 6,000.** That is the title and the topics, without the frontmatter, the "Key, rule, source" line and "Replaced wording". It was measured with a search that matches only at that exact length. The same method gives 5,906 for the source, the number AUDIT-0429 states. 54 characters are left.

## Old Nous wording in other files
Found by searching the files `kgme rule check` reads for the page's two patterns. Ten lines in four files, the same ones AUDIT-0429 names. None was changed.
- `control/hermes/kgme-conductor/SOUL.md:22`
- `skills/kgme-conductor/SKILL.md:39`
- `kgme.toml:194`, `195` and `196`
- `docs/handoff/2026-12-02-nous-model-classes.md:15`, `76`, `78`, `84` and `88`

The command counts matches, not lines, so its total can be higher. It exits 1 while any of these stand.

## Rules to look at, not changed
- `data.nous` cites a note that this workspace does not hold, so I could not check it. HANDOFF-0160 quotes his words.
- `data.routes` names only Claude and the OpenAI key for Tier 2, while charter §7 gives some Nous models Tier 2 (AUDIT-0429, conflict 1).
- `land.green` accepts a PASS from any model that is not the builder; `review.who` asks for one at least as capable (AUDIT-0429, conflict 4). The stricter one decides, but the page does not say so.

## How to check it
`uv run --frozen kgme rule list` and `uv run --frozen kgme rule check`.

## How to remove it
Delete `docs/rules.md`. Launches then carry no rules and record `rules_error`.
