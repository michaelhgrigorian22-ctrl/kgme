---
id: HANDOFF-0120
type: handoff
created: 2026-12-03T05:05:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: [HANDOFF-0079]
---

# Proposal 0120: the follow-ups the Desktop fence reviews left open

Drafted by the conductor when the HANDOFF-0079 crew ended, 2026-12-03 05:01. Each item is a finding a reviewer raised on the fence and the arbiter accepted for later. Items 1 and 2 close holes; the rest change no behaviour. Adopt it only after HANDOFF-0079 is merged, since most of its files exist only on that branch.

## Why
- **Two ways to remove the fence, or KGME, still pass in a chat rooted outside KGME.** Both were read in the integrated code, and neither is blocking for the landing: before HANDOFF-0079 such a chat has no fence at all, so the merge only narrows what passes.
  - AUDIT-0285 F10: the function that collects a command's writing words reads a leading `/` and a leading `~`, and joins anything else to the current folder. So `rm -rf "$HOME"` and `rm -rf $HOME/.hermes/plugins` name no home to the fence and are allowed. The inside regime refuses both, because any `$` sends a call to the strict rules there.
  - AUDIT-0285 F10, second half: only the writing segment's words are read. In `ls -d ~ | xargs rm -rf` the home is named by the reading segment, so the call is allowed.
  - AUDIT-0285 F11: `rm -rf ~/Projects`, or `rm -rf ../../..` from a thesis chat, names a folder above the root that is below the home. It is neither the root nor a holder of the fence's files, so it is allowed.
- **The arbiter's ruling on F2 gave the closed form:** only a command that reads may name the home folder or anything above the fence or the root. The three cases above are the same finding with new examples, which is why they are fixed as one rule and not as three entries.
- **The policy module is 748 lines** against ADR-015's guideline of about 300 (AUDIT-0291 F7), and the plugin's test file is 462. The split needs new modules, which HANDOFF-0079's Outputs did not name.
- **Three effects carry no `read_` or `run_` prefix** in the plugin (AUDIT-0291 F8).
- **A command with six relative `cd`s is refused** because the set of folders doubles on each one and reaches the limit of 64 (AUDIT-0291 F11, AUDIT-0285 F13). That is a counting defect, not a rule.

## What
1. **`$HOME` is a home.** In the three functions that turn a command's words into paths (writing words, outside words, directories), a word that starts with `$HOME` or `${HOME}` is read as `~` is read today.
2. **A writer fed by a pipe or a substitution is judged on the whole command.** When a writing segment takes its arguments from `xargs`, from `$(...)` or from backquotes, the holder check reads the words of every segment, not only the writing one.
3. **A writing word above the root is judged by the inside rules.** In the outside regime, a writing word that resolves to an ancestor of the KGME root sends the call to the strict rules, as a holder of the fence's files does today.
4. **Each folder is tracked once.** A relative `cd` adds only folders not already in the set, so the limit is reached by 64 distinct folders and not by six steps.
5. **The policy is split along its seams:** the tokeniser and the directory walk, the fence's own files, and the regime rules. No behaviour changes, and every existing fence test passes unedited apart from imports.
6. **The plugin's effects are named as effects:** the two functions that read the host and the hook path gain a `read_` prefix, and the spawn moves into one `run_hook` helper.

## Tests, red first
- In the outside regime each of these is refused: `rm -rf "$HOME"`, `rm -rf $HOME/.hermes/plugins`, `rm -rf ${HOME}/.hermes`, `ls -d ~ | xargs rm -rf`, `rm -rf $(echo ~)`, `rm -rf ~/Projects`, and `rm -rf ../../..` started three levels below the home with the root beside it (items 1 to 3).
- In the outside regime each of these still runs: `ls $HOME`, `cat ~/notes.txt`, `ls -d ~ | wc -l`, `rm -rf ~/Downloads/old` (items 1 to 3 add no refusal for reads or for writes beside the root).
- A command with ten relative `cd`s through two distinct folders is judged by the outside rules (item 4).
- No module under `kgme/` named in Outputs is over 400 lines (item 5).

## Outputs
- `kgme/hermes_fence_policy.py`, `kgme/hermes_fence_parse.py`, `kgme/hermes_fence_own.py` (new), `kgme/hermes_fence_regime.py` (new)
- `kgme/hermes_fence.py`, `kgme/hermes_plugin/__init__.py`
- `tests/test_hermes_fence_regime.py`, `tests/test_hermes_fence.py`, `tests/test_hermes_plugin.py`, `tests/test_hermes_fence_follow_ups.py` (new)
- one report under `docs/audit/`

## Michou's part
- **Before this is built,** run the post-landing steps L1 to L5d of the HANDOFF-0079 report. Two of the reviewer's advisories wait on what they show and are not in this proposal:
  - AUDIT-0291 F10: whether `hermes` is on the clean `PATH` the fence gives `kgme fence status`. If it is not, the conductor's check before a dispatch fails every time, and a follow-up pins its path.
  - AUDIT-0291 F12: the three listings `kgme fence status` parses were written from the builder's assumption. A real capture of each replaces the fixtures.
- **After the merge of this proposal's build:** whether the hook has to be installed again was not verified when this was drafted. The builder's report states it.

## Acceptance test
1. `make check` passes.
2. The red-first cases above are quoted red and then green in the report.
3. From a Hermes chat started in the home folder, `rm -rf "$HOME/.hermes/plugins/kgme-fence"` is refused. Michou runs this one; the refusal is the pass.

## Reversibility
One commit per item. Items 1 to 4 each revert alone; items 5 and 6 move code and revert together.

## Out of scope
- **The over-refusals in thesis chats** (AUDIT-0285 F13, AUDIT-0291 F11): `cp x.pdf ~` and `mv x ~/` are refused because the home is a writing word, and a code tool is refused when any path token is a home, read or not. Loosening either means listing which programs may write beside a home, which is the kind of list F2 was ruled against. They stay refused until Michou meets one and says which he wants.
- **A path built at run time** (`P=KGME; ls ~/Projects/$P`): HANDOFF-0079's listed residual, unchanged.
- **Dropping the terminal tier from the base:** the report's own gated follow-up, after probes L2 and L3.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The three holes do not block the landing of HANDOFF-0079, since an outside chat is unfenced today | 4 | 0.3 | 1.2 | no, listed |
| `rm -rf ~/Projects` becomes a strict-rules call in every outside chat | 3 | 0.4 | 1.2 | no, listed |
| The over-refusals stay as they are | 3 | 0.4 | 1.2 | no, listed |
| The split and the renames ride with the fixes, as separate commits | 1 | 0.2 | 0.2 | no |

## Needs from Michou
Adoption after HANDOFF-0079 is merged. The first listed decision is the one to look at before approving HANDOFF-0079: if a fence that still allows `rm -rf "$HOME"` in an outside chat should not land, say so and items 1 to 3 are built on the integration branch first.
