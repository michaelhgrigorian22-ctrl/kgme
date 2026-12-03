---
id: HANDOFF-0108
type: handoff
created: 2026-12-02T00:10:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: [HANDOFF-0107]
---

# Proposal 0108: Reviewers and workers routed by path and data class, and one model page

## Why
- **Every review takes the costliest route.** `kgme review` uses `--reviewer` or `[models] reviewer` (`kgme/cli.py:216`): `gpt-6-astra` through Codex (`kgme/review_io.py:137-139`), whatever the diff touches. So does the crew (`kgme/crew_io.py:73-80`).
- **That route is now the OpenAI API key,** kept for critical reviews, sparingly (ADR-031 §5), since the ChatGPT subscription ended on 2026-11-23. Michou: "Just defaulting to one is not a good idea, especially an expensive one like Astra."
- **Two plans are already paid:** Claude at 200 dollars a month, Hermes through Nous at 100.
- **`reviewer_alternate` is read by no code.** Only `kgme.toml` and `tests/test_smoke.py:91` name it.
- Replaces proposal 0077 §2 to §5; its §1 (the `diff` class) is HANDOFF-0107's.

## What
1. **The tier comes from paths.** A pure `review_tier(paths)` in a new `kgme/review_tier.py`, called by the CLI and the crew. One critical path makes the diff critical.
   - **critical:** `kgme/hooks/`, `kgme/hermes_fence*.py`, `kgme/session*.py`, `kgme/approve.py`, `kgme/policy.py`, `kgme/cheap.py`, `kgme/loop_outputs.py`, `kgme/review*.py`, `kgme/crew*.py`, `kgme/merge*.py`, `kgme/workspace.py`, `kgme/adapters/`, `kgme/canary*.py`, `tests/policy/`, `control/`, `roles/`, `mods/`, `skills/`, `.claude/`, `.agents/`, `CLAUDE.md`, `kgme.toml`, `Makefile`, `pyproject.toml`, `uv.lock`.
   - **light:** every path is under `docs/`, `memory/` or `atlas/`.
   - **standard:** the rest, including a path no list names.
   - A crew plan (`:plan`) is standard. An integration takes the tier of its whole diff.
2. **A route list per tier.** `[models]` gains `reviewer_critical` and `reviewer_standard`, ordered lists.
   - **critical:** Codex on the OpenAI key.
   - **standard:** a Claude model through `claude -p`, read-only (`kgme/review_io.py:140-143`), on the Claude plan.
   - **light:** the gate alone (`make check`, lint included). The cycle is a PASS with `reviewer=lint`.
   - `--tier` raises a tier and never lowers it; a handoff that wants more says so in its text. `--reviewer` (`kgme/cli_parser.py:111`) is refused unless it is on the diff's tier list or the critical list.
3. **Who may review whom (Michou's answer of 2026-12-03).** His words: "it should ideally be a different model reviewing, because the whole point is to minimize the bias baked into a given model", and "never a less capable model reviewing a more capable one".
   - **A different model, always.** At every tier a route whose model id is the builder's is skipped. At standard the reviewer may share the builder's vendor: another model id, a fresh read-only context. At critical `other_vendor_reviewer` stands as today.
   - **Never a less capable one.** `kgme.toml` gains a `[ranks]` table, model id to a whole number, higher is more capable. A route whose rank is below the builder's is skipped, at every tier. Equal ranks may review each other.
   - **A model with no rank counts as 0.** So an unranked model never reviews a ranked one, and the rule fails towards his.
   - **The ranks are his.** Nothing in the repository orders the models, so the report proposes one top rank shared by the Claude Opus and Fable ids and `gpt-6-astra` (not verified as an ordering), with the cheaper routes below. He asked whether an Opus could review a Fable: at equal rank, yes, in both directions; he moves one id up to forbid it.
   - **One pure function** takes the tier's list, the builder's model and the ranks, and returns the routes allowed, in order. The CLI and the crew both call it.
4. **Fallback.** A route is skipped when its provider's class is `none` or below what the review needs, and left when its attempts are exhausted (`kgme/review_run.py:72-125`). Each change is a `transient` note `route:<diff sha>` naming both routes. The outcome and the audit's `reviewer:` name the route that answered. A list never crosses tiers: when it ends, the outcome is today's exhausted one (`kgme/review_run.py:225-227`).
5. **`[routes]` and the model page.** `kgme.toml [routes]` maps each model id to a provider in `[providers]`. `docs/models.md` has one row per route: model, provider, harness, data class, what it costs Michou (inside a plan, or per token with the price's source and date, never guessed), what it is good for. `kgme.toml` stays the machine-readable copy. A new blocking test checks that rows and `[routes]` agree, as `tests/test_smoke.py:87-92` does for the reader. Instruction files point to the page and never repeat it (proposal 0106).
6. **Workers.** The plan gate refuses a task whose model is not in `[routes]`, beside `fits_harness` (`kgme/crew.py:191-193`). `skills/kgme-planner/SKILL.md` gains one line: pick from the page by data class, then cost, then capability.
7. **The replay eval is kept, smaller.** Candidates rerun past cycles from the bundles under `logs/scratch/evidence/` (`kgme/review_run.py:419-435`). The recorded findings are the baseline, so the key is not spent. Cost: at most 30 read-only runs per candidate, on the two plans. With fewer than 15 bundles the report says so and picks nothing. Kept because without it the standard reviewer is a guess.
8. **Order.** Part A (items 1 to 6) needs nothing from 0107. Part B waits for it: item 9, Nous routes in `[routes]`, a Nous model at the head of `reviewer_standard`, and the eval with its Nous candidates.
9. **The Nous transport (Part B; added 2026-12-03, because 0107 left it to this handoff and the first draft did not take it).**
   - **Through the `hermes` command, never over HTTP.** The Portal's only credential is the OAuth refresh token that Hermes keeps in its own auth file and turns into a short-lived token per request (Hermes documentation, the Nous Portal page, read by the conductor on 2026-12-03). KGME never reads that file, so KGME cannot call the Portal itself.
   - **One function.** New `kgme/nous_send.py` holds `send(model, text)`, the function `diff_lane.run_diff` takes (HANDOFF-0107 item 4). It writes the text to a query file in a new empty scratch folder, runs one non-interactive `hermes` chat there in the profile `kgme-nous` with the provider and the model named on the command line, and returns the reply. An argument list, no shell, a timeout. The builder takes the exact flags from the command's own help.
   - **The profile carries nothing.** `kgme-nous` has no memory, no skills, no context file and no toolset, so the request is the lane's three texts and the model can run nothing on this machine. `send` reads the profile's tool listing first and refuses, with nothing sent, when any toolset is on or the profile is missing. Creating the profile is Michou's act; the report gives him its settings as text.
   - **A Nous review is a diff-lane review.** A route whose provider is `nous` goes through `run_diff`, not `run_reviewer`: the reviewer gets the instruction, the handoff and the patch, and no tree. This needs no entry in `nous_tier2`, so it works for every Nous model at class `diff`.
   - **Not verified: where the serving lab can be read.** ADR-031 §2 wants the `provider` field of a live response before a model enters `nous_tier2`. Whether a one-shot `hermes` run shows that field is not known. The builder reports what the command exposes; if it shows nothing, no id enters `nous_tier2` and Nous stays a diff-lane reviewer only.
   - **No builder can make the live call:** a builder's sandbox has no network. The report gives one probe line per candidate model, with the prompt "Reply with the single word ok." and no KGME content. Michou or the conductor runs them.

## Tests, red first
In new `tests/test_review_tier.py` and `tests/test_models_page.py`:
- `kgme/hooks/guard.py` is critical; `kgme/brief.py` is standard; a report under `docs/audit/` is light; an unlisted path is standard.
- A light dry run names `lint` and starts no reviewer.
- `--tier light` on a critical diff is refused.
- A standard review of a Claude builder never picks the builder's model.
- A route ranked below the builder's model is skipped; one of equal rank is kept.
- A route whose model has no rank is skipped for a ranked builder.
- A list on which every route is the builder's model or ranked below it ends exhausted, and no reviewer starts.
- A failing first route: the second answers, and one `route:` note names both.
- A `none` route is skipped; a list of only such routes ends exhausted.
- The page and `[routes]` agree; skipped until the page exists (`tests/policy/test_agents_sessions.py:54`).
- A plan naming a model outside `[routes]` is refused.

In new `tests/test_nous_send.py`, with the `hermes` command replaced by a stub:
- `send` passes the profile, the provider, the model and a query file holding the text byte for byte, and runs in a folder that holds nothing else.
- A profile listing with one toolset on: `send` raises and the stub is never run.
- A missing profile: the same.
- A review routed to a Nous model calls `run_diff` and never `run_reviewer`.

## Outputs
- `kgme/review_tier.py`, `kgme/cli.py`, `kgme/cli_parser.py`, `kgme/review_run.py`, `kgme/crew.py`, `kgme/crew_io.py`, `kgme/nous_send.py`.
- `tests/test_review_tier.py`, `tests/test_models_page.py`, `tests/test_smoke.py`, `tests/test_nous_send.py`.
- `skills/kgme-planner/SKILL.md`.
- One report under `docs/audit/`, with the next free AUDIT id. It carries the full text of `docs/models.md` and the diffs below. Part B's eval is a second report.

## Michou's part
Apply from the report:
- `kgme.toml`: `reviewer_critical = ["gpt-6-astra", "gpt-5.6-sol"]`, `reviewer_standard = ["claude-fable-5-1"]`, `[routes]`, and `[ranks]` with the values he chooses.
- `docs/models.md`, new.
- `docs/readers/review-loop.md`: the Models table becomes a pointer; the crew paragraph gains item 3.
- `docs/toolbox.md`: one line pointing to the page.
- After 0107: the Nous lines of Part B.
- For item 9: create the Hermes profile `kgme-nous` from the settings in the report, and run the probe lines (or tell the conductor to).

## Acceptance test
1. `make check` passes.
2. `kgme review --dry-run` on a staged `kgme/brief.py` names `claude-fable-5-1`; on `kgme/hooks/guard.py` it names `gpt-6-astra`.
3. One live standard review ends with an audit whose `reviewer:` is a Claude model.

## Reversibility
Revert the commit and the four diffs. With no tier keys in `kgme.toml`, code falls back to `[models] reviewer`.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A Claude reviewer for a Claude builder at standard | 4 | 0.4 | 1.6 | yes; Michou: yes, with a different model and never a less capable one (item 3) |
| Capability is a `[ranks]` table he sets; equal ranks may review each other; no rank counts as 0 | 3 | 0.4 | 1.2 | no; listed |
| Critical list includes crew, merge, workspace and review code | 3 | 0.4 | 1.2 | no; listed |
| Plan reviews are standard | 3 | 0.3 | 0.9 | no; listed |
| Fallback never crosses tiers | 3 | 0.3 | 0.9 | no; listed |
| `claude-fable-5-1` reviews although it is also an arbiter | 2 | 0.4 | 0.8 | no; listed |
| Keep the eval, baseline from the record | 2 | 0.3 | 0.6 | no; listed |
| The page is `docs/models.md`, beside the toolbox | 2 | 0.3 | 0.6 | no; listed |
| Nous is reached through the `hermes` command, so KGME holds no Nous credential | 4 | 0.2 | 0.8 | no; listed |
| A Nous reviewer sees the diff and the handoff only, whatever its class | 3 | 0.4 | 1.2 | no; listed |

## Needs from Michou
- Answered, 2026-12-03: at standard a Claude model may review a Claude builder, as a different model and never a less capable one. Item 3 carries it.
- Prices are not needed before the build. A builder has no network, so the page marks a per-token price "not verified" until the conductor has read the provider's own pricing page and Michou applies the line.
- The ranks: he sets `[ranks]` from the report's proposal.
- Adopt: move this file to `docs/handoff/`, set `from: michou` and `status: open`. Part A may be adopted before 0107.
