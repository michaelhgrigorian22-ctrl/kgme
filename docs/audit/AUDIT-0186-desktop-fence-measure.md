---
id: AUDIT-0186
type: report
status: final
handoff: HANDOFF-0078
author: claude-code
source: inferred
sources: ["HANDOFF-0078", "~/.hermes/hermes-agent@8fc0374447313e276f6b9a2764bfc750190c966a"]
tier: 2
created: 2026-11-27T13:55:50-08:00
period: 2026-11-27
---

# HANDOFF-0078 §1: the Desktop fence, measured

## The installed Hermes
Hermes v0.23.4 at commit `8fc0374447313e276f6b9a2764bfc750190c966a` (2026-11-23T23:04:14-08:00, "fix(cron): conversational /blueprint keeps the blueprint's skills"), from `git log -1` and `git describe` in `~/.hermes/hermes-agent`. `install-stamp.json` agrees (`baseVersion 0.23.4`, `dirty false`, built 2026-11-27T19:44:49Z). `pyproject.toml:7` says `0.0.0`, which is a placeholder. Every path below is relative to `~/.hermes/hermes-agent` unless it starts with `kgme/`.

Configuration was read for key names only, and no value is reported. `~/.hermes/config.yaml` has a top-level `hooks:` key and no `mcp_servers` key. `~/.hermes/profiles/kgme-conductor/config.yaml` has **no `hooks:` key** and does have an `mcp_servers` key. The two files share these top-level keys: `_config_version database runtime attachments plugins model kanban cron terminal browser tool_loop_guardrails compression memory max_concurrent_sessions group_sessions_per_user streaming skills agent gateway platform_toolsets stt code_execution delegation display telemetry auth updates command_allowlist approvals computer_use known_plugin_toolsets known_builtin_toolsets`. Only the root has `_left_core_installed hooks onboarding`, and only `kgme-conductor` has `mcp_servers fallback_providers moa timezone`. The shell-hook allowlist file exists in the root home and is absent from `~/.hermes/profiles/kgme-conductor/` (existence checked with `ls`, contents never opened). The profile's `hooks/` folder is empty, and its `plugins/` folder holds only `agent-importers`.

## The leads
**Lead 1, confirmed in its lines, refuted in its inference.** `agent/anthropic_adapter.py:548-556` (`_normalize_to_mcp_wire`) puts every name on the OAuth wire as `mcp__<name>`. A name that already starts with `mcp__` is kept (`:554-555`), and a legacy `mcp_<x>` loses one underscore and becomes `mcp__<x>` (`:556`). `:327` aliases `session_search` to `chat_history_lookup` and `memory` to `context_notes`. The reverse runs in `agent/transports/anthropic.py:88-92`, through `_unprefix_oauth_tool_name` (`:12-23`), which tries the wire name itself, then `mcp_`+bare, then bare, against the registry, and only then the reverse alias. The inference that Desktop may keep the prefix does not hold. The strip flag is the agent's route, `strip_tool_prefix=agent._is_anthropic_oauth` (`agent/turn_truncation.py:166`, `agent/chat_completion_helpers.py:2184`), set from the provider route (`agent/agent_init.py:682`). The surface does not set it. Prefixing and stripping are keyed on the same flag, so on Hermes's own loop the hook sees a native tool's bare name on every surface. One exception remains: a wire name whose bare form is not in this process's registry keeps its `mcp__` prefix (`:20-23`), and the loop's hook still fires on it (see (a)1).

**Lead 2, confirmed.** `tools/mcp_tool_schema.py:157-164` sets `MCP_TOOL_NAME_PREFIX = "mcp__"`, and `mcp_prefixed_tool_name` (`:175-184`) builds `mcp__<server>__<tool>`, each component sanitised to `[A-Za-z0-9_]` (`:151-154`). A name longer than 64 characters is cut and given a hash suffix (`:166-171`, `:180-184`). Because the registry holds that name as is, `_unprefix_oauth_tool_name` returns it unchanged, and the hook sees `mcp__<server>__<tool>`.

**Lead 3, confirmed in its lines, refuted as a gap.** `agent/tool_executor.py:1761` and `agent/agent_runtime_helpers.py:2116` do pass `skip_pre_tool_call_hook=True`, but only after the loop has already fired the hook itself: `_pre_tool_block` (`agent/tool_executor.py:670-683`, called at `:719`), and `_pre_tool_block_message` (`agent/agent_runtime_helpers.py:2034-2047`, called at `:2076-2077` unless `pre_tool_block_checked`). The docstring of `model_tools.py:919-920` states the single-fire contract. The past bug is described in `tests/tools/test_tool_call_bridge_hook_scope.py:1-11`. It is fixed at `model_tools.py:955-966`, where an unwrapped `tool_call` is re-dispatched with all three skip flags `False`; `tools/connectors/dispatch.py:53` does the same for connector batches.

**Lead 4, confirmed, and it is the cause.** `agent/shell_hooks.py:51-53` keys a registration by `(home, event, matcher, command)`. Registration reads the current home's config (`:154-183`), and consent comes from that home's own allowlist (`allowlist_path`, `:708-710`). Hooks fire through `get_plugin_manager()`, which keeps one manager per resolved home (`hermes_cli/plugins.py:741-747`, `:835-854`, `:993-1006`). The gateway serves several homes from one process (`apps/desktop/src/AGENTS.md`, "one multiplexing owner per home"; `tui_gateway/AGENTS.md:72-84`). A session in the `kgme-conductor` home therefore has no shell hook to fire: its config has no `hooks:` key and that home has no allowlist.

**Lead 5, confirmed.** `tools/code_kernel.py:300-320`: `_invoke` calls `handle_function_call(tool_name, tool_args, task_id=…, **identity)` with the default `skip_pre_tool_call_hook=False`, so each inner call fires `pre_tool_call` under its own name (`model_tools.py:984`, `:792-813`).

## (a) Desktop's path
The path runs as follows. The Electron app talks JSON-RPC over WebSocket to the gateway that `hermes gateway ensure` attaches to (`apps/desktop/src/AGENTS.md`, "Desktop local execution belongs to the canonical gateway"). The gateway builds the session's `AIAgent` either in process, through `tui_gateway/agent_factory.py:648-711`, or in a managed child per turn (`gateway/session_managed_worker.py:598-611` spawns `agent.managed_worker`, which builds `AIAgent` at `agent/managed_worker.py:424-430`). Either way the call goes through the same loop as the CLI: `_pre_tool_block` → `_dispatch_pre_tool_call_hooks` (`hermes_cli/plugins.py:1252-1259`) → `invoke_hook` (`hermes_cli/lifecycle.py:24-37`; `hermes_cli/plugins.py:1009-1020`). From there it reaches `handle_function_call` with skip set, and then the registry handler (`model_tools.py:984-1000`).

1. **Yes, `pre_tool_call` fires.** Desktop uses the CLI's dispatcher, and nothing on the path skips the hook before the loop fires it (Lead 3). Two cases send nothing to the hooks: a safe worker (`hermes_cli/lifecycle.py:32-35`) and `HERMES_SAFE_MODE` (`agent/shell_hooks.py:281-288`). On top of that, `refresh_profile_hooks` registers nothing for a bypass launch (`policy.ignore_user_config`, `gateway/session_policy.py:824-834`, `:843-850`).
2. **The shell hook from `hooks:` fires only when the session's own home has the entry and its consent.** The registrations are at `tui_gateway/agent_factory.py:666-669` (in process), `gateway/session_policy.py:824-840` (on every session open, from the owner home's live config), `gateway/session_policy.py:843-856` with `agent/managed_worker.py:424-426` (in the managed child), `gateway/run_startup.py:1120-1155` (the launch profile at startup) and `gateway/run_adapters.py:1098-1107` (each served secondary). Under `kgme-conductor` nothing registers. The callback also skips any tool its `matcher` does not fullmatch (`agent/shell_hooks.py:553`, `:131-137`), and a hosted scope turns it off (`:551`).
3. **A plugin hook fires under exactly the same condition: it must be registered in the session's home.** Shell hooks are appended to the same per-home manager's `_hooks` (`agent/shell_hooks.py:300-316`), so the two share one dispatcher. A plugin loaded only in the root home does not fire for a `kgme-conductor` session (`hermes_cli/plugins.py:835-854`), and no fence plugin is loaded in that profile (its `plugins/` holds only `agent-importers`). The source therefore gives no case where a plugin fires and the shell hook does not, other than a shell `matcher` that misses the name.
4. **Why they differ: the profile home.** Consent is per home too (`agent/shell_hooks.py:708-710`). A `matcher` could also exclude a name, which is pending P2. Two of the handoff's candidates are refuted: no skip flag removes the hook (Lead 3), and Desktop does not use a different dispatcher. One inference rests on configuration facts, not on a run. AUDIT-0180 recorded two MCP servers on Desktop, and only `kgme-conductor` has an `mcp_servers` key (the root has none; servers come from the home's config, `tools/mcp_tool_config.py:742-775`). That points to the failing Desktop chat running in `kgme-conductor`. This is pending P1.

**The payload on this path**, assembled by `agent/shell_hooks.py:87-106` and `:631-633`, is `{hook_event_name: "pre_tool_call", tool_name, tool_input, session_id, cwd, profile, extra}`.
- `tool_name` is the bare name for a native tool, `mcp__<server>__<tool>` for an MCP tool, and `connectors__<connector>__<tool>` for a connector (`tools/connectors/gateway/names.py:40-46`). A `tool_call` bridge call reaches the hook as the underlying tool's name (`model_tools.py:941-966`).
- The arguments arrive under `tool_input`. `kgme/hermes_fence_parse.py:26` already reads that key.
- `cwd` is `Path.cwd()` of the Hermes process that fires the hook (`:90-93`). It is never the session's directory. In the managed child it is the install root, `~/.hermes/hermes-agent` (`gateway/session_managed_worker.py:605-610`). In process it is the gateway's own launch directory (pending P3).
- `profile` is the active profile name (`:103`).
- `extra` holds `task_id`, `tool_call_id`, `turn_id`, `api_request_id`, `middleware_trace`, `conversation_id` and `kanban_task_id` (`hermes_cli/plugins.py:1156-1160`; `agent/shell_hooks.py:94-97`).

**The base directory does not reach a shell hook.** The Desktop project's directory is the session's logical cwd, a context variable (`agent/runtime_cwd.py:22`, `:40-56`; bound at `gateway/session_policy.py:1308` and `tui_gateway/methods_tools.py:516`). It is not among the hook's kwargs (`hermes_cli/plugins.py:1156-1160`). The shell hook's environment is a copy of `os.environ` (`agent/shell_hooks.py:514-516`; `tools/environments/local.py:417`). Under multiplexing, `TERMINAL_CWD` there may be another profile's (`agent/runtime_cwd.py:64-75`), so it is no substitute. **A plugin hook can read the base.** Callbacks run in `contextvars.copy_context()` (`hermes_cli/plugins_dispatch.py:388`), so in-process code can call `agent.runtime_cwd.resolve_agent_cwd()` (`:107-109`). Whether that context variable is bound while a Desktop turn's tools run is pending P7.

**The current fence, read beside this.** Under `mcp__terminal`, AUDIT-0180's command would also pass. `judge` (`kgme/hermes_fence_policy.py:320-331`) sends an unknown name to `judge_other` (`:307-317`). That function checks only strings that `path_like` accepts, and `path_like` rejects any string that contains whitespace (`kgme/hermes_fence_parse.py:277`). The root path inside `echo /Users/…/brain/fence-check` is therefore never seen. Under the bare name `terminal`, `why_inside` (`:166-174`) counts the call as inside, and `judge_strict` refuses `echo`. Two causes can each account for AUDIT-0180: no hook registered in the session's home, or the hook fired under a prefixed name. The source points to the first.

## (b) Surfaces
Every surface runs the same dispatcher, `AIAgent`'s loop firing `pre_tool_call` once. Every shell and plugin hook is keyed to the home the session runs in.

| surface | shell hook fires | plugin hook fires | name the hook sees |
|---|---|---|---|
| CLI | yes, when the launch home's `hooks:` entry is consented; it may prompt once (`hermes_cli/main.py:2718-2724`, `interactive=` for `chat`) | yes, when loaded in that home | bare for native tools, `mcp__<s>__<t>`, `connectors__<c>__<t>` |
| TUI (Ink → `tui_gateway`) | yes, under the same conditions, never prompting (`tui_gateway/agent_factory.py:666-669`; `agent/shell_hooks.py:157-163`) | yes, same home | same |
| Gateway messaging platforms | yes, for the launch profile (`gateway/run_startup.py:1120-1155`), each secondary (`gateway/run_adapters.py:1098-1107`), on each session open (`gateway/session_policy.py:824-840`) and in the managed child (`:843-856`); never prompting | yes, same home | same |
| Cron under the gateway | yes, in process with the gateway's registration for the job's home; an external worker registers the owning profile's hooks itself (`cron/scheduler.py:3840-3851`) | yes (`hermes_cli/plugins.py:993-1006` discovers lazily) | same; a `no_agent` script makes no tool call (see (c)) |
| Desktop | yes, only when the session's profile home has the entry and that home's consent; as with the TUI, through `tui_gateway/agent_factory.py:666-669` or the managed child | yes, same home | same; Desktop also adds the `project`, `desktop_ui` and `catalog` toolsets (`tui_gateway/agent_factory.py:340-345`; `toolsets.py:67`) |

A session whose provider is an `external_process` ACP agent runs that agent's own tools outside Hermes's loop, and no Hermes hook sees them (`agent/acp_client.py:1-10`, `:491` opens the session with `mcpServers: []`). The wire names AUDIT-0180 saw (`mcp__terminal`) are Hermes's own OAuth names, so the Desktop chat ran Hermes's loop, not an ACP agent.

## (c) Tools that run code
The registry name is the name the hook sees. Which of these are enabled today is held in `platform_toolsets` and related values that this report does not read; that is pending P4. MCP servers are pending P5. A classification taken from a module docstring alone is marked (doc).

**These run code directly:**
- `terminal`, toolset `terminal`, runs a shell (`toolsets.py:98`).
- `process_manage`, toolset `terminal`, controls background processes that `terminal(background=true)` starts: poll, wait, kill (`tools/process_registry.py:1-4`). It starts none itself, but it acts on running code. Legacy alias `process` (`model_tools.py:637`).
- `execute_code`, toolset `code_execution`, runs Python in a per-conversation kernel. Its tool calls go through `handle_function_call`, so each inner call fires its own hook (`tools/code_execution_tool.py:1-8`, `:792-801`; Lead 5).
- `browser_exec`, toolset `browser`, runs Python over CDP (`toolsets.py:16`; `tools/browser_use_cli.py:1008-1013`, a required `code` argument).
- `browser_cdp`, toolset `browser`, sends raw CDP commands, which includes evaluating script in the page (`tools/browser_cdp_tool.py:1-6`, doc).
- `computer_use`, toolset `computer_use`, drives the GUI through cua-driver: mouse, keyboard and screenshots (`toolsets.py:92-97`; `tools/computer_use_tool.py:1-8`).
- Every MCP tool `mcp__<server>__<tool>`, toolset per server. What it runs is the server's business; `node_repl` (Node) and `computer-use` (GUI) are the two AUDIT-0180 lists.

**These run code indirectly:**
- `delegate_task` (`delegation`) spawns child `AIAgent`s (`tools/delegate_tool.py:1-8`). Their calls run through the same loop, so each fires its own hook in the child's home.
- `cronjob_manage` (`cronjob`; alias `cronjob`, `model_tools.py:637`) schedules prompts or a `script`. With `no_agent=True` the script is the job (`tools/cronjob_tools.py:674-684`), run later as a subprocess with no tool call, so no hook sees it (`cron/scheduler_script.py:446-457`). Only the `cronjob_manage` call that creates the job is hooked.
- `kanban_create` (`kanban`) hands work to the dispatcher's worker agents (`toolsets.py:153-162`, doc).
- `skill_manage` (`skills`) writes skills, `scripts/` included, under `~/.hermes/skills/` (`tools/skill_manager_tool.py:1-6`).
- `manage_catalog` (`catalog`, Desktop only) installs plugins and skills through an approval card (`toolsets.py:145-149`, doc).
- `tool_call` (Tool Search bridge) is unwrapped, so the hook sees the inner tool (`model_tools.py:941-966`).
- `connectors__<c>__<t>` and `manage_connections` (`connections`) re-dispatch with the hook on (`tools/connectors/dispatch.py:53`). They run remote connector actions, not local code.
- `desktop_project` (`project`) runs no code, but it moves the session's cwd (`tools/project_tools.py:1-8`), and so the base of later calls.

**These run no code** (from `toolsets.py:11-36`, `:72-151`): `web_search`, `web_extract`, `x_search`, `read_file`, `search_files`, `write_file` and `patch` (writes, judged by the write rule), `vision_analyze`, `video_analyze`, `image_generate`, `video_generate`, `xai_video_edit`, `xai_video_extend`, `skills_list`, `skill_view`, `text_to_speech`, `todo_list`, `memory`, `session_search`, `clarify`, `kanban_show`, `kanban_list`, `kanban_complete`, `kanban_block`, `kanban_request_review`, `kanban_request_changes`, `kanban_heartbeat`, `kanban_comment`, `kanban_link`, `kanban_unblock`, `kanban_attach`, `kanban_attach_url`, `kanban_attachments`, `browser_dialog`, `browser_vault`, `read_terminal`, `close_terminal`, `desktop_preview`, `drive_preview`, `annotate_preview`, `read_window_below`, `focus_pane`, `react_to_message`, `gui_tour`, `show_tip`, `set_theme`, `setup_beat`, `tool_search`, `tool_describe`. The `drive_preview` and `browser_dialog` tools click inside a browser but run no script (`tools/drive_preview_tool.py:1-7`, doc). `todo_list`, `memory`, `session_search` and `delegate_task` are handled by the loop (`model_tools.py:632`).

## Pending (each needs a live call by Michou, and no script is written)
- **P1, the profile of the failing Desktop chat.** In a Desktop chat in the brain project, run `terminal` with `command: "printenv HERMES_HOME"` and `workdir: "/tmp"`. If it runs, the output names the home. If the fence refuses it, the hook fires there.
- **P2, the shell hook's `matcher`.** Run `hermes hooks list` and `hermes -p kgme-conductor hooks list` in a terminal.
- **P3, the payload `cwd` in process.** Run `lsof -a -p "$(cat ~/.hermes/gateway.pid)" -d cwd` while Desktop is connected.
- **P4, the enabled tools.** Run `hermes tools list --platform cli` and `--platform desktop`, under the root profile and under `-p kgme-conductor` (`hermes_cli/subcommands/tools.py:21-23`).
- **P5, the configured MCP servers.** Run `hermes -p kgme-conductor mcp list` and `hermes mcp list`.
- **P6, the route.** `/status` in the Desktop chat, to confirm the Anthropic OAuth route that the `mcp__` names imply.
- **P7, whether the session cwd is bound while a Desktop turn's tools run.** Only a plugin that logs `resolve_agent_cwd()` can settle this; it belongs to §2's plugin step.

## (d) What §2 needs
- **The stop rule is not met.** `pre_tool_call` fires on Desktop's path. What is missing is a registration in the home the Desktop session runs in. §2 can be built, but the fence reaches Desktop only when Michou's part adds the hook to every profile that can open a KGME project: the `hooks:` entry, consent in that home's allowlist, and the paths file. The candidate today is `kgme-conductor`, pending P1. A profile created later is unfenced until it gets the same treatment. That residual cost belongs in the report on §2.
- **Name forms to normalise.** Strip `mcp__` when the rest has no `__`. That is the OAuth wire form, and it reaches the hook only for a name the registry does not hold (`agent/transports/anthropic.py:20-23`). Reverse the OAuth aliases `chat_history_lookup` → `session_search` and `context_notes` → `memory` (`agent/anthropic_adapter.py:327`). Map the legacy aliases `process` → `process_manage`, `cronjob` → `cronjob_manage`, `tour` → `gui_tour` and `tip` → `show_tip`, plus the todo legacy aliases (`model_tools.py:636-639`). Keep `mcp__<server>__<tool>` and `connectors__<connector>__<tool>` as unknown tools that run code until they are listed. The rewrite §2 rule 1 proposes is still correct as a defence, though on Hermes's own loop the hook already sees native names bare.
- **The code list:** `terminal` (kept under its own rule), `process_manage`, `execute_code`, `browser_exec`, `browser_cdp`, `computer_use`, `delegate_task`, `cronjob_manage`, `kanban_create`, `skill_manage`, `manage_catalog`, and every `mcp__*`. `desktop_project` should be refused on a KGME call as well, because it moves the base.
- **The plain list:** the "run no code" list in (c), with `write_file` and `patch` kept under the write rule and `read_file`, `search_files`, `skills_list` and `skill_view` under the read rule (`kgme/hermes_fence_policy.py:59`).
- **The hook for each surface.** A shell hook registered in the session's home reaches the CLI, the TUI, the gateway's platforms, cron and Desktop alike. A plugin reaches the same surfaces, through the same dispatcher, and under the same per-home condition. A plugin is not needed for reach. It is needed only if §2 wants the base directory.
- **The base directory.** No base reaches the shell hook on Desktop. `cwd` is the process directory, the install root in the managed child, and no key in `tool_input` or `extra` carries the session's directory. The 0073 rule stands for a shell hook: a call with no absolute `workdir` counts as inside. A plugin could read `agent.runtime_cwd.resolve_agent_cwd()` in-process (`hermes_cli/plugins_dispatch.py:388`; `agent/runtime_cwd.py:107-109`), pending P7. `kgme/hermes_fence_parse.py` needs no new key.
- **A defect for §2 to fix.** `judge_other` never inspects strings that contain whitespace (`kgme/hermes_fence_parse.py:277`). Rule 3's `names_root` over every argument string closes that.

## P7 result (live, 2026-11-29)

Verdict: BOUND. A plugin's pre_tool_call sees each chat's own project root through the session context, in every profile; the shell hook's payload never carries it.

Probe: logging-only plugin `kgme-p7-probe` (`logs/scratch/handoff-0079/p7-probe/`), installed in `default`, `kgme-conductor` and `financialacumen-swag`; log `logs/scratch/handoff-0079/p7-probe/p7.jsonl`. No error file was written.

- One host gateway, pid 82326, ran every call; its process directory was `/Users/michaelgrigorian/.hermes` in all of them. `hermes -p kgme-conductor gateway restart` reports that a profile "does not get a gateway of its own".
- `default`, this conductor chat rooted at brain (lines 7, 10-13, 15-18, 26-27, 40): session_cwd, terminal_cwd and resolved = `/Users/michaelgrigorian/Projects/KGME/brain`.
- `kgme-conductor`, a Desktop chat rooted at brain (line 14): session_cwd, terminal_cwd and resolved = `/Users/michaelgrigorian/Projects/KGME/brain`. This settles P1: the Desktop brain chat runs in `kgme-conductor`, which has no shell hook.
- `financialacumen-swag`, Desktop chats rooted at the thesis folder (lines 22-25, 28, 37-39, 41-42, 51-52, four sessions: `local-9c2c47db…`, `local-f5248ead…`, `local-a2f664dc…`, `local-d8611948…`): session_cwd, terminal_cwd and resolved = `/Users/michaelgrigorian/Projects/Finance/Active/thesis`.
- A fifth session in `financialacumen-swag`, `20261129_201945_5e190e`, made 13 calls (lines 29-36, 43-47) with the same three values. Its first call came 4 seconds after `delegate_task` in `local-9c2c47db…` (line 28, 20:19:44.955; line 29, 20:19:48.947), and its id carries 20:19:45. That it is the delegated child, and so that a child inherits its parent's base, is inferred from timing, not verified.
- Before the probe was installed in `financialacumen-swag`, the thesis chat's calls left no line. That confirms that plugins, like shell hooks, are per profile home.
- `kwarg_names` in every call: api_request_id, args, conversation_id, middleware_trace, session_id, task_id, telemetry_schema_version, tool_call_id, tool_name, turn_id. `platform` was absent, and no kwarg carries a directory.

Consequences for §2:
- The base must be read from `scoped_session_cwd()`, else `scope_terminal_cwd()`, else treated as unknown. It must never come from `resolve_agent_cwd()`, whose fallback is the process directory (`agent/runtime_cwd.py:107-109`), here `/Users/michaelgrigorian/.hermes`, outside the root.
- `financialacumen-swag` was created after this report's first section. Every profile is a Desktop entry point, and none of the three is fully fenced today: only `default` has the shell hook.
