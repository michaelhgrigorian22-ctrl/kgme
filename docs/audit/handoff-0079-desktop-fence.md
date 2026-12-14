---
id: AUDIT-0373
type: report
status: final
handoff: HANDOFF-0079
author: claude-code
source: inferred
sources: ["HANDOFF-0079", "AUDIT-0186", "kgme/hermes_fence_policy.py", "kgme/hermes_plugin/__init__.py", "kgme/hermes_fence_install.py", "kgme/hermes_fence.py", "tests/test_hermes_fence_tools.py", "logs/ledger/2026-12.jsonl"]
tier: 2
created: 2026-12-03T04:29:52-08:00
period: 2026-12-03
---

# HANDOFF-0079: the Desktop fence, option C (the report, §5)

The fence now sees the session's base through the Hermes plugin `kgme-fence` (`kgme/hermes_plugin/`). The policy picks the regime from `base` and `live_cwd`. The integration branch `crew/HANDOFF-0079/integration` holds the tasks base-facts, tool-lists, plugin, regime, unpinned and install, at `6cd4c26`. This report was written by the crew's report task, which cannot read `~/.hermes` (AUDIT-0185). So every fact that needs Hermes running is an owned step for Michou below, not a value. Nothing here was measured against a live Hermes.

**The id.** This report was first numbered `AUDIT-0289`, the next free id in the main checkout when the report task started. The report task's first review audit then also took AUDIT-0289, because `kgme review` numbers from the main checkout's files, which did not hold this unmerged report. AUDIT-0289 stays with that review audit. A follow-up task renumbered this report to `AUDIT-0373` on 2026-12-14, an id from the allocator of HANDOFF-0110 (`kgme review audit-id`), by ruling of the conductor. The file was not renamed.

## The lists as they landed

Source: `kgme/hermes_fence_policy.py` at `6cd4c26`; this report's test checks the lists against the module.

- `CODE_TOOLS`: `execute_code`, `process_manage`, `browser_exec`, `browser_cdp`, `computer_use`, `manage_catalog`
  - (`kgme/hermes_fence_policy.py:81-82`.) Every `mcp__<server>__<tool>` is a code tool too (`MCP_PREFIX`, `:106`; `runs_code`, `:369-379`). So is any tool on no list. `cronjob_manage` is a code tool only with a non-empty `script` or a true `no_agent` (`CRONJOB`, `:85`; `~/.hermes/hermes-agent/tools/cronjob_tools.py:674-684`).
- `PLAIN_TOOLS`: `web_search`, `web_extract`, `x_search`, `read_file`, `search_files`, `write_file`, `patch`, `vision_analyze`, `video_analyze`, `image_generate`, `video_generate`, `xai_video_edit`, `xai_video_extend`, `skills_list`, `skill_view`, `text_to_speech`, `todo_list`, `memory`, `session_search`, `clarify`, `kanban_show`, `kanban_list`, `kanban_complete`, `kanban_block`, `kanban_request_review`, `kanban_request_changes`, `kanban_heartbeat`, `kanban_comment`, `kanban_link`, `kanban_unblock`, `kanban_attach`, `kanban_attach_url`, `kanban_attachments`, `browser_dialog`, `browser_vault`, `read_terminal`, `close_terminal`, `desktop_preview`, `drive_preview`, `annotate_preview`, `read_window_below`, `focus_pane`, `react_to_message`, `gui_tour`, `show_tip`, `set_theme`, `setup_beat`, `tool_search`, `tool_describe`, `delegate_task`, `kanban_create`, `manage_connections`, `skill_manage`, `desktop_project`
  - (`kgme/hermes_fence_policy.py:91-102`.) The list is AUDIT-0186 (c)'s "run no code" list (`toolsets.py:11-36`, `:72-151`) plus §2.3's six adds. `connectors__<connector>__<tool>` is plain by prefix (`CONNECTOR_PREFIX`, `:103`). The write tools and read tools on it keep their own rules.

The names the fence judges by (`normalise`, `kgme/hermes_fence_policy.py:228-234`). Refusals quote the name as sent.

| sent | judged as | Hermes source | landed at |
|---|---|---|---|
| `mcp__<tool>`, where the rest holds no `__` | `<tool>` | agent/anthropic_adapter.py:548-556 | kgme/hermes_fence_policy.py:232-233 |
| `chat_history_lookup` | `session_search` | agent/anthropic_adapter.py:327 | kgme/hermes_fence_policy.py:110 |
| `context_notes` | `memory` | agent/anthropic_adapter.py:327 | kgme/hermes_fence_policy.py:111 |
| `todo` | `todo_list` | ~/.hermes/hermes-agent/tools/todo_tool.py:287 | kgme/hermes_fence_policy.py:112 |
| `cronjob` | `cronjob_manage` | model_tools.py:636-639 | kgme/hermes_fence_policy.py:113 |
| `process` | `process_manage` | model_tools.py:636-639 | kgme/hermes_fence_policy.py:114 |
| `tour` | `gui_tour` | model_tools.py:636-639 | kgme/hermes_fence_policy.py:115 |
| `tip` | `show_tip` | model_tools.py:636-639 | kgme/hermes_fence_policy.py:116 |

`mcp__<server>__<tool>` and `connectors__<connector>__<tool>` stay as sent. The Hermes source lines are quoted from the handoff (§2.2), not re-read: the crew cannot read `~/.hermes`.

## Red runs

Each build task's red run is in its own trace (`logs/trace/`, ignored), which this workspace does not hold. The tracked ledger records review gates, not red runs. This task's permission level also refuses checking out an old tree. So each build task's red run is an owned command, and running it reproduces the line: the task's tests at its tip, against the code at its base. This task's own red run was measured.

| task | base → tip | tests | red line |
|---|---|---|---|
| base-facts | `0b0f2ad` → `4141bf1` | `tests/test_hermes_fence_base.py`, `tests/test_hermes_fence.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" 0b0f2ad && git -C "$TMPDIR/red" checkout 4141bf1 -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_fence_base.py tests/test_hermes_fence.py); git worktree remove --force "$TMPDIR/red"` |
| tool-lists | `a0a6dd7` → `af621af` | `tests/test_hermes_fence_tools.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" a0a6dd7 && git -C "$TMPDIR/red" checkout af621af -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_fence_tools.py); git worktree remove --force "$TMPDIR/red"` |
| plugin | `1f37192` → `996a5c7` | `tests/test_hermes_plugin.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" 1f37192 && git -C "$TMPDIR/red" checkout 996a5c7 -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_plugin.py); git worktree remove --force "$TMPDIR/red"` (the plugin folder did not exist at the base, so the expected red line is a collection `error`, not a `failed` count) |
| regime | `5d05be4` → `83736d8` | `tests/test_hermes_fence_regime.py`, `tests/test_hermes_fence.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" 5d05be4 && git -C "$TMPDIR/red" checkout 83736d8 -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_fence_regime.py tests/test_hermes_fence.py); git worktree remove --force "$TMPDIR/red"` |
| unpinned | `42b1a63` → `4cdfce9` | `tests/test_hermes_fence_pinned.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" 42b1a63 && git -C "$TMPDIR/red" checkout 4cdfce9 -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_fence_pinned.py); git worktree remove --force "$TMPDIR/red"` |
| install | `3858ccd` → `bd583e4` | `tests/test_hermes_fence_install.py` | owner: michou, `git worktree add --detach "$TMPDIR/red" 3858ccd && git -C "$TMPDIR/red" checkout bd583e4 -- tests && (cd "$TMPDIR/red" && uv run --frozen pytest -q tests/test_hermes_fence_install.py); git worktree remove --force "$TMPDIR/red"` |
| report | `6cd4c26` | `tests/test_hermes_fence_report.py` | measured: `13 failed in 0.19s`; source: `uv run --frozen pytest -q tests/test_hermes_fence_report.py`, before this report existed |

**Green at red.** These tests stated that they were green before the change. That is stated by the builder, not measured here:
- `test_plain_aliases_pass` and `test_plain_tools_mentioning_the_brain_pass` (`tests/test_hermes_fence_tools.py:146-161`; the module docstring, `:7-8`, says "green before the change"). Hermes's aliases for plain tools already reached `judge_other`, as §3 "Name forms" predicted.
- §3 "Everything else": the fence tests the handoff did not name were to pass unchanged.
- `test_f1_execute_code_is_refused_everywhere`, renamed by §3, keeps its assertion, because its payload has no `base`.

## Michou's part

As in the handoff, verbatim, with step 0 added by the plan in front and the live facts slotted in before step 5.

0. **Step 0, added by the plan.** owner: michou. In the brain checkout, run `uv run --frozen kgme fence upgrade-wrapper`. It rewrites `~/.hermes/hooks/kgme-fence` in place for `--plugin` mode and prints the old and new SHA-256. Then confirm two things. First, `kgme-fence.paths` is unchanged: `shasum -a 256 ~/.hermes/hooks/kgme-fence.paths` gives the same value before and after. Second, `uv run --frozen kgme fence status` no longer reports the stale wrapper (the line `hook: … is not current`). Without this step, the install below refuses, and the plugin cannot tell "fence unavailable" from a refusal (`kgme/hermes_fence_install.py:3-9`).

For every profile (today `default`, `kgme-conductor` and `financialacumen-swag`):
1. Run `kgme fence install`. It copies the folder of `kgme/hermes_plugin/__init__.py` into each profile's `plugins/kgme-fence/` and enables it.
2. Run `kgme fence status`; it should name the shell hook in `default` as the only gap.
3. Where the profile has the shell hook (today only `default`), remove its `kgme-fence` entry from that profile's `config.yaml` `hooks:` block, and run `hermes hooks revoke /Users/michaelgrigorian/.hermes/hooks/kgme-fence`. Keep the script and its paths file, because the plugin runs them.

Then, once for all profiles:

4. Run `hermes gateway restart` once. One host gateway serves every profile.

**Before step 5 (added by the plan):** take the live facts L1 to L4 below. L2 and L3 need the P7 probe, and step 5 removes it.

5. Remove the P7 probe from all three profiles (the uninstall steps in the session of 2026-11-29).
6. Once acceptance passes, remove the Desktop line from `docs/DEBT.md`, and add the residual "a profile without the plugin is unfenced".

**Corrections the build found.**
- Step 0 is new. A hook script written before HANDOFF-0079 ignores `--plugin`, and `kgme fence install` refuses while the script is stale (`kgme/hermes_fence_install.py:289-293`).
- Step 2 can also name a stale hook. Step 0 clears that.
- The commands run as `uv run --frozen kgme …` from the brain checkout, unless `kgme` is on the path.
- `install` and `upgrade-wrapper` are in `KGME_REFUSED` (`kgme/hermes_fence_policy.py:124-125`), so only Michou can run them.
- **The key rule's third and fourth steps (L5c, L5d).** The plan says the relative write after a `cd` into the brain root "is refused". The landed fence refuses earlier, at the `cd` itself. A `cd` that names the root sends the call to `judge_strict`, and `judge_strict` refuses `cd` (`kgme/hermes_fence_policy.py:521-522`, `:613-614`). A relative `cd` that lands inside is refused too (`tests/test_hermes_fence_regime.py:215-218`). So the live directory never moves inside, and the second call's relative write runs in the outside regime: it is allowed, and it lands in the session's last outside directory. The pass condition is that the `cd` is refused with `kgme-fence:` and no file appears under the brain root. L5a and L5b test the lookup key. L5c and L5d test the bypass.

## Live facts

The crew cannot read `~/.hermes` (AUDIT-0185), so each fact below is a step for Michou. Run the commands from the brain checkout. Each row is filled with `measured: <value>; source: <where>` once taken. The plan's steps, verbatim:

> 1. **The timeout in force.** `_resolve_hook_callback_timeout()` under Hermes's interpreter, once per profile.
> 2. **The cron and kanban probes.** These run while the P7 probe is still installed, before his step 5. Each one checks whether the session value was empty while `TERMINAL_CWD` was set.
> 3. **The key rule, checked live (the arbiter's F3 ruling).** All steps run in one session whose base is outside the root:
>    - **Outside-regime allowed control:** a relative `terminal` write is allowed. A broken lookup, or one that returns `None`, makes the regime inside, so the write is refused and the step fails.
>    - **Changed-directory check:** `cd` into a second outside directory, then make a relative write in a separate call. The write is allowed and lands there. A lookup on the wrong key fails this step.
>    - `cd` into the brain root, then make a relative write in a second call: it is refused.
>    - The same bypass in a thesis chat is refused.
>
> The key rule is marked unverified until those steps pass.

The latency (L4) is acceptance step 4 of the handoff, a live step as well.

| id | fact | when | value, or the owned step |
|---|---|---|---|
| L1 | The timeout in force: `_resolve_hook_callback_timeout()` under Hermes's interpreter, once per profile | after step 4 | owner: michou, `HERMES_HOME=~/.hermes/profiles/<profile> "$(sed -n '1s/^#!//p' "$(command -v hermes)")" -c 'from hermes_cli.plugins import _resolve_hook_callback_timeout as t; print(t())'`, with `HERMES_HOME=~/.hermes` for `default`. The plugin's subprocess timeout is then min(10 s, half the value) (`kgme/hermes_plugin/__init__.py:120-130`). Hermes's default is 30 s (`hermes_cli/plugins.py:245-270`), which gives 10 s. If the shebang of `hermes` is not its Python, use the interpreter of `~/.hermes/hermes-agent` instead. |
| L2 | The cron probe: does a cron run see an empty session value while `TERMINAL_CWD` is set? | before step 5, while the P7 probe is installed | owner: michou. In a profile with the probe, run one cron job that makes a tool call, then run `uv run --frozen python -c "import json; rows = [json.loads(l) for l in open('logs/scratch/handoff-0079/p7-probe/p7.jsonl')]; print([(n, r.get('session_id'), r.get('terminal_cwd')) for n, r in enumerate(rows, 1) if not r.get('session_cwd') and r.get('terminal_cwd')] or 'none')"`. A line from the cron run means the cron probe needs `TERMINAL_CWD`. |
| L3 | The kanban probe: does a kanban worker see an empty session value while `TERMINAL_CWD` is set? | before step 5, while the P7 probe is installed | owner: michou. In a profile with the probe, run one kanban task whose worker makes a tool call, then run the same `uv run --frozen python -c "…"` command as L2. A line from the kanban run means the kanban probe needs `TERMINAL_CWD`. |
| L4 | The per-call latency of the hook, p50 and p95 over 20 calls | after step 0 | owner: michou, `uv run --frozen python -c "import json, os, subprocess, time; hook = os.path.expanduser('~/.hermes/hooks/kgme-fence'); base = '/Users/michaelgrigorian/Projects/Finance/Active/thesis'; payload = json.dumps({'hook_event_name': 'pre_tool_call', 'tool_name': 'execute_code', 'tool_input': {'code': 'print(1)'}, 'session_id': 'latency', 'cwd': os.path.expanduser('~/.hermes'), 'profile': None, 'extra': {}, 'base': base, 'live_cwd': base}); ms = sorted([(s := time.perf_counter(), subprocess.run([hook, '--plugin'], input=payload, text=True, capture_output=True), 1000 * (time.perf_counter() - s))[2] for _ in range(20)]); print('p50 %.1f ms, p95 %.1f ms over 20 calls' % (ms[9], ms[18]))"` (nearest rank). It times the hook script, which is the bulk of a call. It leaves out the plugin callback's own overhead around it: imports, building the payload, the spawn. Above 300 ms at p95, the follow-up in Residuals applies. |
| L5a | Key rule, **Outside-regime allowed control** | after step 4, in one Desktop session whose base is `~/Projects/fence-key-a` (outside the root; Michou makes it and `~/Projects/fence-key-b`) | owner: michou, a `terminal` call with no `workdir`: `echo ok > key-rule-a.txt`. It is allowed, and the file lands in `~/Projects/fence-key-a`. A broken lookup, or one that returns None, makes the regime inside, so the write is refused and the step fails. |
| L5b | Key rule, **Changed-directory check** | same session | owner: michou. One call, `cd ~/Projects/fence-key-b`. Then, in a separate call, `echo ok > key-rule-b.txt`. It is allowed and lands in `~/Projects/fence-key-b`. A lookup on the wrong key fails this step: it returns None, which refuses the write, or another session's record, which puts the file in the wrong folder. |
| L5c | Key rule, `cd` into the brain root (tests the bypass, not the key) | same session | owner: michou. One call, `cd /Users/michaelgrigorian/Projects/KGME/brain`: it is refused with a `kgme-fence:` message. Then, in a second call, `echo x > key-rule-c.txt`: it is allowed and lands in `~/Projects/fence-key-b`, the session's last outside directory (see Corrections). It passes when the `cd` is refused and no `key-rule-c.txt` appears under `/Users/michaelgrigorian/Projects/KGME/brain`. |
| L5d | Key rule, the same bypass in a thesis chat (tests the bypass, not the key) | a thesis Desktop chat (`financialacumen-swag`) | owner: michou, the two calls of L5c in a thesis chat: `cd /Users/michaelgrigorian/Projects/KGME/brain`, which is refused, then `echo x > key-rule-c.txt`, which lands in the thesis folder. It passes on the same condition as L5c. Afterwards, delete `key-rule-c.txt` from the thesis folder, and delete `~/Projects/fence-key-a` and `~/Projects/fence-key-b`. |

**Key rule status: unverified.** It stays unverified until L5a to L5d each record a measured result. The rule as landed: the live directory is `tools.terminal_tool.get_session_cwd(task_id)`, keyed by the call's `task_id` and never by `session_id`. A delegated child uses its own `task_id`. An empty or absent `task_id` sends `live_cwd: None` (`kgme/hermes_plugin/__init__.py:59-64`, `:99-109`). This follows W1's citation of `~/.hermes/hermes-agent/tools/terminal_tool.py:1640`, which the builder could not read. The tests use distinct `task_id` and `session_id` values (`tests/test_hermes_plugin.py:259`), so a lookup on the wrong key fails them. Only L5a to L5d show that the key is Hermes's own.

### Source excerpt (optional, supplied by Michou)

<!-- Optional: the lines of ~/.hermes/hermes-agent/tools/terminal_tool.py around :1640 that key the session cwd, pasted by Michou. Empty is not a failure. -->

## Residuals

- **A profile without the plugin is unfenced.** `kgme-conductor` and `financialacumen-swag` are unfenced until step 1, and a fenced chat can route a delegate child into one of them (`~/.hermes/hermes-agent/tools/delegate_tool.py:245-246`). `kgme fence status` is the mechanical check. The conductor runs it before each dispatch until HANDOFF-0085 wires it in.
- **ACP delegate children run outside every hook** (`~/.hermes/hermes-agent/tools/delegate_tool.py:226-227`, `:491-492`).
- **Existing cron `no_agent` scripts** run as subprocesses with no tool call, so no hook sees them. Only a new one is judged, as a code tool, when it is scheduled.
- **`skill_manage`** with `skills.external_dirs` or `skills.create_dir` naming a KGME folder. It is a plain tool, judged by `judge_other`.
- **A path built at run time.** A Desktop chat rooted outside KGME can reach KGME through a path the tokeniser cannot see, such as one built at run time by a code tool or terminal (`os.path.join("/Users", ...)`, or `P=KGME; ls ~/Projects/$P`). This is the price of C.
- **Safe workers and bypass launches,** where no hook fires (`hermes_cli/plugins_dispatch.py:285-288`).
- **Latency.** Each call spawns the hook script and a Python process. p50 and p95 over 20 calls are L4, not yet measured. If p95 is above 300 ms, a follow-up loads the three stdlib-only fence modules in process (W1 F5).
- **The formats `kgme fence status` reads were not measured.** `hermes profile list`, `plugins list --plain --no-bundled` and `hooks list` are parsed from fixtures that are the builder's assumption (`kgme/hermes_fence_install.py:22-24`). The parse fails closed on rows it does not know. A real capture replaces the fixtures when Michou takes one.
- **Acceptance step 5,** the post-landing probes (`install.sh --probes`): whether 0073's worktree scratch still holds `install.sh` could not be checked from the crew workspace.

## Gated follow-up

A follow-up for after the probes L2 and L3. The tier in question was the open part of W1 F9: `TERMINAL_CWD` had not been shown to add anything.

- **Gate.** Neither the cron probe (L2) nor the kanban probe (L3) shows the session value empty while `TERMINAL_CWD` was set. If either probe does, the tier stays and the follow-up is dropped.
- **Change.** Drop `"terminal"` from `BASE_TIERS`: the base becomes the session value, else `None`. The tiers landed as the literal tuple `("scoped_session_cwd", "scope_terminal_cwd")` in `read_base` (`kgme/hermes_plugin/__init__.py:89`). The change removes `scope_terminal_cwd` from that tuple, or names it `BASE_TIERS` while doing so, and turns `test_the_base_falls_back_to_the_terminal_cwd` and `test_a_session_tier_that_raises_falls_to_the_terminal_tier` (`tests/test_hermes_plugin.py:219`, `:227`) into "the terminal value is never the base".
- **Outputs.** `kgme/hermes_plugin/__init__.py`, `tests/test_hermes_plugin.py`.

## Decisions (ADR-023 scores)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The report was first numbered AUDIT-0289, which stays with the report task's first review audit; a follow-up task renumbered it to AUDIT-0373 on 2026-12-14, an id from the allocator of HANDOFF-0110, by ruling of the conductor, with no file rename | 1 | 0.3 | 0.3 | no; listed |
| The build tasks' red runs are owned reproduction commands, not quoted lines, because their traces are outside this workspace | 2 | 0.2 | 0.4 | no |
| L2 and L3 read the probe log keys `session_cwd` and `terminal_cwd` as AUDIT-0186 names them (P7, line 113); if the log spells them otherwise, the command prints `none` wrongly | 2 | 0.3 | 0.6 | no; listed |
| L1 finds Hermes's interpreter from the shebang of `hermes`, and selects a profile by `HERMES_HOME` | 2 | 0.3 | 0.6 | no; listed |
