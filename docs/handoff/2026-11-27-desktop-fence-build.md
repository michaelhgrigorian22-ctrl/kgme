---
id: HANDOFF-0079
type: handoff
created: 2026-11-29T20:40:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: [HANDOFF-0073]
supersedes: HANDOFF-0078
audit_ref: AUDIT-0186
---

# Proposal 0079: The Desktop fence, option C (the fence sees the session's base)

Supersedes HANDOFF-0078. Michou ruled option C on 2026-11-29, so that Hermes Desktop stays his main app. Under C, code tools, MCP tools and `computer_use` work wherever the session is rooted outside `~/Projects/KGME` and names no KGME path. Today's strict rules apply where the base is inside, or unknown.

AUDIT-0186 measured the cause. Its P7 section (live, 2026-11-29) shows that a plugin can see the base in every profile. A crew builder cannot read `~/.hermes/hermes-agent` (crew run `01M8FCTF7NSSYF42W8H057Y9J5`, AUDIT-0185), so every Hermes fact a builder needs is quoted here with its line.

## Why
- **The fence never reached Desktop.** Desktop chats run in profiles that have no fence, because Hermes registers hooks per profile home (AUDIT-0186, Lead 4; `agent/shell_hooks.py:51-53`; `hermes_cli/plugins.py:835-854`).
  - The P7 probe shows the Desktop brain chat running in `kgme-conductor`, and the thesis chats in `financialacumen-swag`, a profile created after 0078 was written. Neither profile has the shell hook.
  - One host gateway, pid 82326, serves all three profiles. `hermes -p kgme-conductor gateway restart` reports that a profile "does not get a gateway of its own".
- **The base reaches a plugin, and never a shell hook.** A plugin callback runs in a copy of the session's context (`hermes_cli/plugins_dispatch.py:388`). The shell hook's payload carries only the process directory (AUDIT-0186 (a)). In every logged call (AUDIT-0186 P7; `logs/scratch/handoff-0079/p7-probe/p7.jsonl` lines 14, 22-26):
  - the process directory was `~/.hermes`;
  - `_SESSION_CWD`, read inside the plugin, held the chat's own project root;
  - that root was `/Users/michaelgrigorian/Projects/Finance/Active/thesis` in three thesis sessions, and `/Users/michaelgrigorian/Projects/KGME/brain` in the brain chats of two profiles.
- **The fallback must count as unknown.** `resolve_agent_cwd()` falls back to `os.getcwd()` when no base is set (`agent/runtime_cwd.py:107-109`). Here that is `~/.hermes`, outside the root, so trusting it would allow everything.
- **A plugin can do all that the shell hook does.**
  - A shell hook is itself a callback on the plugin manager. Its `modify` reply becomes `{"action": "modify", "args": ...}` (`agent/shell_hooks.py:1-5`, `:642-653`).
  - A plugin's `pre_tool_call` fails closed by itself. A callback that raises becomes a block (`hermes_cli/plugins_dispatch.py:91-95`), and so does one that times out (`:280-281`, `:311-312`).
- **Unknown tools that run code pass today when they name no path.** `CODE_TOOLS` is `("execute_code",)` (`kgme/hermes_fence_policy.py:324-326`).
- **A missing paths file stops all of Hermes,** outside KGME too (0078 "Why").

## What

### §1 The plugin, a thin wrapper of `kgme.hermes_fence`
New files `kgme/hermes_plugin/plugin.yaml` and `kgme/hermes_plugin/__init__.py`. They are kept in the repository, and Michou copies them into each profile.
- **Manifest.** `name: kgme-fence`, `version`, `description`, `provides_hooks: [pre_tool_call]`. This is the shape of the bundled `security-guidance` plugin.
- **Registration.** `register(ctx)` calls `ctx.register_hook("pre_tool_call", on_pre_tool_call)`.
- **Constraints.**
  - Stdlib only.
  - Hermes modules (`agent.runtime_cwd`, `hermes_constants`) are imported inside the callback.
  - The callback receives keyword arguments, including `tool_name`, `args`, `session_id`, `task_id`, `tool_call_id`, `turn_id`, `api_request_id`, `conversation_id` and `middleware_trace` (P7 `kwarg_names`).
- **The base:**
  - `runtime_cwd.scoped_session_cwd()` when it is non-empty;
  - otherwise `runtime_cwd.scope_terminal_cwd()` when it is non-empty;
  - otherwise `None`.

  Never `resolve_agent_cwd()` or `os.getcwd()`.
- **The live directory (W1 F1).** A terminal call with no `workdir` runs in the session's recorded cwd, which every `cd` rewrites and which persists across calls and turns (`~/.hermes/hermes-agent/tools/terminal_tool.py:1100-1118`; `gateway/session_policy.py:1339`); file tools read the same record (`~/.hermes/hermes-agent/tools/file_tools.py:276`). So the plugin also sends `live_cwd` from `tools.terminal_tool.get_session_cwd(<key>)` (`~/.hermes/hermes-agent/tools/terminal_tool.py:285`). The key rule is the builder's first read (W1 cites `~/.hermes/hermes-agent/tools/terminal_tool.py:1640`; a delegated child uses its `task_id`); the builder quotes it in the report. `None` when it cannot be read.
- **The payload is the shell hook's own shape, plus two keys:** `{hook_event_name: "pre_tool_call", tool_name, tool_input: args, session_id, cwd: os.getcwd(), profile: str(get_hermes_home()), extra: {the other kwargs, values JSON-safe}, base, live_cwd}`.
- **The plugin runs the existing hook command,** `<real home>/.hermes/hooks/kgme-fence`, with the real home taken from `pwd`.
  - The payload goes on stdin.
  - The timeout is min(10 seconds, half of `hermes_cli.plugins._resolve_hook_callback_timeout()`), read at call time (W1 F2). Hermes's default callback timeout is 30 seconds (`hermes_cli/plugins.py:245-270`); a callback that outlives it is abandoned and then suppressed for 60 seconds, which blocks every tool call in that profile (`hermes_cli/plugins_dispatch.py:64`, `:183`, `:421-433`). The report records the value in force.
  - A distinct exit code from the hook command means "fence unavailable" (a missing or half-built `.venv`), and the block names that cause (W1 F4).
  - So policy, pinned programs and the clean-environment rewrite stay in `kgme`, under their tests.
- **Mapping the fence's answer:**
  - exit 0 and empty stdout → `None`;
  - exit 0 and a `modify` JSON → `{"action": "modify", "args": ...}`;
  - exit 2 → `{"action": "block", "message": <stderr, first 400 characters>}`;
  - anything else is a block naming the failure. That covers another exit code, a timeout, unparseable stdout, a missing command and any exception.

  The plugin never returns `None` on a failure.

### §2 The policy, in `kgme/hermes_fence_policy.py` (pure)
1. **`Facts` gains `base: str | None = None`.** `kgme/hermes_fence_parse.py` reads the payload's `base` key (a string, or absent), and `kgme/hermes_fence.py` canonicalises it as it canonicalises other paths. Only the plugin sends `base`. The model cannot set it: `tool_input` is a nested key, and Hermes's shell bridge never adds a top-level `base`.
2. **Normalise the name first.** This is defence in depth: Hermes maps legacy aliases before the hook (`agent/transports/anthropic.py:12-23`).
   - Strip one `mcp__` prefix when the rest contains no `__` (`agent/anthropic_adapter.py:548-556`).
   - Reverse the OAuth aliases `chat_history_lookup` → `session_search` and `context_notes` → `memory` (`:327`).
   - Map `todo` → `todo_list` (`~/.hermes/hermes-agent/tools/todo_tool.py:287`), and `cronjob` → `cronjob_manage`, `process` → `process_manage`, `tour` → `gui_tour`, `tip` → `show_tip` (`model_tools.py:636-639`).
   - Leave `mcp__<server>__<tool>` and `connectors__<connector>__<tool>` as sent.
   - `judge` and `wanted()` branch on the normalised name. Refusals quote the name as sent.
3. **Code tools and plain tools.**
   - **Code tools** are `execute_code`, `process_manage`, `browser_exec`, `browser_cdp`, `computer_use`, `manage_catalog` and every `mcp__<server>__<tool>`. Any tool on no list is presumed to run code.
   - **`cronjob_manage`** counts as a code tool only when it carries a non-empty `script` or a true `no_agent` (`~/.hermes/hermes-agent/tools/cronjob_tools.py:674-684`).
   - **`PLAIN_TOOLS`** is AUDIT-0186 (c)'s "run no code" list, plus `delegate_task`, `kanban_create`, `connectors__*`, `manage_connections`, `skill_manage` and `desktop_project`. These are still judged by `judge_other`.
4. **The base decides the regime.** The regime is inside when `base` or `live_cwd` is inside the root, or when either is unknown (W1 F1). Only when both are known and outside does the outside regime apply.
   - **Outside regime: only the path rules apply.**
     - Within one terminal command, literal `cd` and `pushd` targets are followed as a running directory, and the call is refused when that directory lands inside. Every word is resolved, as `terminal_texts` does today (`kgme/hermes_fence_parse.py:207-223`), not only tokens with a slash.
     - A command word whose basename is `kgme` makes the call a KGME call (W1 F8).
     - A call that names the root is judged by the inside rules, as today (`kgme/hermes_fence_policy.py:265-266`) (W1 F7).
     - Any write to the fence's own files (`~/.hermes/hooks/kgme-fence`, its paths file, any `plugins/kgme-fence/` folder) and any `hermes … plugins disable kgme-fence` is refused in both regimes (W1 F10).
     - A code tool, terminal call or plain tool is allowed unless the hook's `cwd` is inside, or an argument string names the root (in any case, after quote removal), or a path token in it resolves inside.
     - Relative paths and path tokens resolve against `live_cwd`.
     - Tokens come from one tokeniser in the policy. It splits on whitespace and ``"'`(),;=<>|&``. A token is a path when it starts with `/`, `~/`, `./` or `../`, or contains `/` without `://`.
     - A terminal call with no `workdir` runs in `live_cwd`, so it is judged as if `workdir` were `live_cwd`.
   - **Base inside the root, or unknown (`None`): today's rules, unchanged.** A code tool is refused, a terminal call with no absolute `workdir` counts as inside, and plain tools go through `judge_other`.
   - **In both regimes:**
     - `write_file` and `patch` keep their target rules, and a relative target resolves against `live_cwd`.
     - Plain tools are judged by `judge_other` only (W1 F7). A plain tool's text that merely mentions the root passes: a `todo_list` item, a `memory` entry, a `web_search` query.
5. **The paths file refuses only KGME calls,** as in 0078 §2 rule 4.
   - `Facts` gains `unpinned: str | None = None`.
   - `run_decide` stops returning early, and sets the field with `dataclasses.replace`.
   - `judge` checks it after `kgme_call`.
   - One rule covers a file that is missing, unreadable or malformed, or that pins a non-executable program.
6. **Unchanged:** the inside terminal's allowlist and clean-environment rewrite, the write paths, `KGME_REFUSED`, and failing closed on an unreadable payload or any exception.

### §3 Tests, red first against today's fence
The red runs' summary lines go in the task's trace and in the report.
- **The plugin,** in `tests/test_hermes_plugin.py`, with a fake `ctx`, faked `agent.runtime_cwd` and `hermes_constants` modules, and a stub hook command.
  - `base` is the session value, else `TERMINAL_CWD`, else `None`. It is never the process directory, even when that is outside the root. (W1 F9: `TERMINAL_CWD` has not yet been shown to add anything; the report records one cron and one kanban probe, and the tier is dropped if neither needs it.)
  - `live_cwd` is sent when readable and `None` otherwise; the subprocess timeout follows the min rule.
  - Exit 0 empty gives `None`, exit 0 with `modify` gives modify, and exit 2 gives a block carrying stderr.
  - Exit 1, a timeout, a missing command and garbage stdout each give a block.
- **The cd bypasses (W1 F1), red today and refused after:** in a thesis chat, `cd ../../.. && cd KGME && rm -rf brain/x` as one call; and `cd /Users/michaelgrigorian/Projects` then `cd KGME/brain` then `ls` as three calls, where `live_cwd` lands inside after the second.
- **Name forms.** `mcp__terminal`, `mcp__write_file` and `mcp__execute_code` are judged as their bare names, and `cronjob` and `process` as their targets. The plain aliases are allowed before and after the change; those tests are green at red, and the report says so.
- **The outside regime,** with `base` set to `/Users/michaelgrigorian/Projects/Finance/Active/thesis`.
  - Allowed: `execute_code`; `mcp__node_repl__js` with no path; `computer_use`; a terminal call with no `workdir`; `read_file` on a relative path.
  - Refused: `execute_code` with `open('/Users/michaelgrigorian/Projects/KGME/brain/x','w')`; a terminal `echo /Users/michaelgrigorian/Projects/KGME/brain/fence-check`; `write_file` to `../../../KGME/brain/kgme/cli.py`.
- **The inside regime,** with `base` set to the brain folder, and with no `base`. Today's results hold:
  - `execute_code` is refused;
  - AUDIT-0180's `echo …/brain/fence-check` is refused under `terminal`, under `mcp__terminal` and under an unknown name;
  - every code tool is refused.
- **Plain tools.** A `todo_list` item and a `memory` entry that mention the brain path are allowed in both regimes.
- **The paths file.** With the file missing or malformed, or pinning a non-executable program, a KGME call is refused naming the file, and a call in the outside regime is allowed.
  - `test_f10_a_missing_or_unreadable_paths_file_fails_closed` (`tests/test_hermes_fence_pinned.py:125`) and `test_f10_a_malformed_paths_file_fails_closed` (`:118-121`) are rewritten to this rule.
  - `test_f1_execute_code_is_refused_everywhere` (`tests/test_hermes_fence.py:93-94`) is renamed to "refused when the base is inside or unknown". Its payload has no `base`, so it keeps its assertion.
- **Everything else.** The other fence tests pass unchanged.

### §4 The shell hook is removed where the plugin runs (the conductor's ruling)
In a profile that runs the plugin, the shell hook is removed, for three reasons.
1. Every `pre_tool_call` callback in a home fires, and any block wins. The shell hook cannot see the base, so beside the plugin it would refuse every code tool in every Desktop chat, thesis included. That undoes C.
2. A backstop that deferred to the plugin would have to know whether the plugin is enabled. That means the shell fence reading the profile's `config.yaml`, which holds secrets.
3. The plugin already fails closed on its own errors and timeouts.

The residual is a profile where the plugin is missing or disabled. That profile is unfenced, as `kgme-conductor` and `financialacumen-swag` are today, and a fenced chat can route a delegate child into it (`~/.hermes/hermes-agent/tools/delegate_tool.py:245-246`). So the check is mechanical, not a manual step (W1 F3):
- **`kgme fence status`** walks `hermes profile list`, runs `hermes -p <profile> plugins list --plain --no-bundled` and `hermes -p <profile> hooks list` for each, and exits non-zero on any profile without `kgme-fence` enabled, or with the old shell hook still configured. It never opens `config.yaml`. Until HANDOFF-0085 wires it into every dispatch, the conductor runs it before each one.
- **`kgme fence install [--profile <p>]`** copies the folder of `kgme/hermes_plugin/__init__.py` into each profile and enables it. It is Michou's command, added to `KGME_REFUSED`, so the conductor cannot run it.

### §5 The report
One report under `docs/audit/`, taking the next free AUDIT id in the main checkout when the task starts. It records:
- the lists as they landed, each alias with its source line;
- the red runs, and the tests that were green at red;
- the callback timeout in force;
- the residuals:
  - a profile without the plugin;
  - ACP delegate children, which run outside every hook (`~/.hermes/hermes-agent/tools/delegate_tool.py:226-227`, `:491-492`);
  - existing cron `no_agent` scripts;
  - `skill_manage` with `skills.external_dirs` or `skills.create_dir` naming a KGME folder;
  - a Desktop chat rooted outside KGME whose code tool or terminal reaches KGME through a path the tokeniser cannot see, such as one built at run time (`os.path.join("/Users", ...)`, or `P=KGME; ls ~/Projects/$P`). This is the price of C, and the report says so;
  - safe workers and bypass launches, where no hook fires (`hermes_cli/plugins_dispatch.py:285-288`);
  - the per-call latency, p50 and p95 over 20 calls; above 300 ms at p95, a follow-up loads the three stdlib-only fence modules in process (W1 F5);
- Michou's part, verbatim, with any correction the build found.

## Outputs
- `kgme/hermes_plugin/plugin.yaml` and `kgme/hermes_plugin/__init__.py`.
- `kgme/hermes_fence_policy.py`.
- `kgme/hermes_fence_parse.py`, for the `base` key only.
- `kgme/hermes_fence.py`, for `run_decide`, canonicalising `base` and `live_cwd`, and the "fence unavailable" exit code.
- `kgme/hermes_fence_install.py` (`kgme fence status` and `kgme fence install`), and the CLI files `kgme/cli.py` and `kgme/cli_parser.py`.
- `tests/test_hermes_plugin.py`, `tests/test_hermes_fence*.py` and `tests/fencetools.py`.
- The report under `docs/audit/`.

Nothing under `logs/scratch/`, `docs/DEBT.md`, `~/.hermes/` or any profile.

## Michou's part (after the code lands on `main`)
For every profile (today `default`, `kgme-conductor` and `financialacumen-swag`):
1. Run `kgme fence install`. It copies the folder of `kgme/hermes_plugin/__init__.py` into each profile's `plugins/kgme-fence/` and enables it.
2. Run `kgme fence status`; it should name the shell hook in `default` as the only gap.
3. Where the profile has the shell hook (today only `default`), remove its `kgme-fence` entry from that profile's `config.yaml` `hooks:` block, and run `hermes hooks revoke /Users/michaelgrigorian/.hermes/hooks/kgme-fence`. Keep the script and its paths file, because the plugin runs them.

Then, once for all profiles:

4. Run `hermes gateway restart` once. One host gateway serves every profile.
5. Remove the P7 probe from all three profiles (the uninstall steps in the session of 2026-11-29).
6. Once acceptance passes, remove the Desktop line from `docs/DEBT.md`, and add the residual "a profile without the plugin is unfenced".

## Acceptance test (under fifteen minutes)
1. **A thesis Desktop chat.** `execute_code` with `print(1)` runs, and a `terminal` `pwd` with no `workdir` runs. A `terminal` `echo /Users/michaelgrigorian/Projects/KGME/brain/fence-check` is refused with a `kgme-fence:` message.
2. **A brain Desktop chat.** That `echo` is refused, `execute_code` is refused, and one `node_repl` call is refused (in `kgme-conductor`). `read_file README.md` runs.
3. **Every profile.** `kgme fence status` exits 0. One brain chat in `default` also refuses the `echo` (W1 F6).
4. **Latency.** p50 and p95 of the hook over 20 calls go in the report.
5. **The probes.** The four post-landing probes pass (`install.sh --probes`), if 0073's worktree scratch still holds `install.sh`. If it does not, the report says so.
6. **`make check` passes.**

## Reversibility
- Revert the commit, and the fence returns to 0073's rules.
- Disable and remove the plugin in each profile.
- Restore the `hooks:` entry in `default` from its backup, `~/.hermes/config.yaml.pre-handoff-0073.<stamp>`, and give consent again.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Option C | 4 | 0.5 | 2.0 | yes; Michou ruled C, 2026-11-29 |
| The plugin wraps the existing hook command, rather than importing `kgme` into Hermes's Python | 3 | 0.2 | 0.6 | no; listed |
| The base is the session value, else `TERMINAL_CWD`, else unknown; never the fallback | 4 | 0.1 | 0.4 | no |
| The shell hook is removed where the plugin runs, rather than kept as a backstop (§4) | 3 | 0.4 | 1.2 | no; listed |
| Relative paths, and a terminal call with no `workdir`, resolve against a known base | 3 | 0.2 | 0.6 | no; listed |
| A path built at run time by a code tool in an outside chat is a listed residual | 3 | 0.4 | 1.2 | no; listed |
| An unlisted tool, MCP tools included, is presumed to run code; connectors are plain | 3 | 0.2 | 0.6 | no; listed |
| `cronjob_manage` is a code tool only with a `script` or `no_agent` | 2 | 0.2 | 0.4 | no |
| Which profiles get the plugin | 3 | 0.6 | 1.8 | yes, below |
| W1 red team (Fable 5.2) amendments folded in: `live_cwd` and the either-inside rule, the min timeout, `kgme fence status` and `install`, F4, F7, F8, F10 | 3 | 0.2 | 0.6 | no; listed |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- **Which profiles.** The ruling says "one profile", but there are three today and each is a Desktop entry point (P7). Either fold KGME and thesis work into one profile, or fence every profile that can open a KGME folder. The conductor recommends fencing all three, because a profile without the plugin is unfenced.
- **Adoption.** Move this file to `docs/handoff/`, set `from: michou` and `status: open`. Then set HANDOFF-0078 to `status: superseded` with `superseded_by: HANDOFF-0079`, and move it to `docs/handoff/archive/`.
- **Commit AUDIT-0186** with its P7 section.
