---
id: AUDIT-0415
type: report
status: final
handoff: HANDOFF-0150:send
author: codex
source: inferred
sources: ["HANDOFF-0150:send", "staged diff sha256 dee0b83260ce783a48a5ee715910f8c44960c5174f12f4ef7792b9300423f305"]
tier: 2
created: 2026-12-25T14:44:49-08:00
period: 2026-12-25
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0150:send, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `dee0b83260ce783a48a5ee715910f8c44960c5174f12f4ef7792b9300423f305`. Verdict **PASS**: blocking 0, transient 0, cosmetic 1, advisory 6 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/nous_send.py:29 | The argument list carries flags the handoff's measurement does not name (`--max-turns`, `--source tool`, `--query-file`, `-p`), and `parse_stream` requires `subtype: init` and a `model` key on the `system` line, which the handoff also does not state. The tests run a stub, so none of this is proven against Hermes. A wrong guess fails closed (non-zero exit or a refused stream), so no bad reply can pass. | In acceptance step 2 the conductor confirms the exact command and the `system` line's shape, and the Part A report records them. |
| F2 | advisory | tests/test_nous_send.py:236 | `test_a_timeout_ends_the_children_and_leaves_no_folder` proves that the Hermes process is killed and the folder removed, but not that the grandchild `sleep 30` died: the test would also pass if only the direct child were killed. | Have the stub write the grandchild's pid to a file and assert that the pid is gone after the timeout. |
| F3 | advisory | kgme/nous_review.py:33 | `count_rows` counts only lines that start with a pipe. A reply whose header row has a leading pipe but whose blocking row does not (`F1 \| blocking \| ...`) parses as zero findings, so a PASS above it counts. It takes a self-contradictory reply to reach this. | Count every line in the Findings section that holds a pipe and is not the header, the rule line or the `(none)` row. |
| F4 | advisory | kgme/nous_review.py:66 | `run_diff` accepts only `HANDOFF-NNNN`, so a crew unit such as `HANDOFF-0150:send` is refused before anything is sent. Every review also goes out as cycle 1 with no earlier findings, which the report states. | Part B strips the task suffix before calling `review` and decides how a second cycle is sent. |
| F5 | advisory | kgme/nous_send.py:109 | `send` writes the query file inline, not through a `write_*` function, and the stream parsing sits in the same module as the subprocess call. ADR-015 asks for effects named and apart from logic. `kgme/diff_lane.py` has the same mix. | Move the write into `write_query(folder, text)`; split out the parsing only if the module grows. |
| F6 | advisory | kgme/nous_send.py:12 | `[providers] nous_profile` is read by code but is not in `kgme.toml`, and the 600-second timeout is a constant. ADR-015 puts all configuration in the one TOML file. Part A is new files only, so the builder could not add the key, and the report says so. | Part B, or Michou, adds `nous_profile` to `kgme.toml` with its description. |
| F7 | cosmetic | docs/audit/2026-12-25-reviews-through-nous.md:47 | "How to check it" gives `uv run pytest`, while the task's acceptance check is `uv run --frozen pytest`. | Add `--frozen`. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/nous_send.py:29 | The argument list carries flags the handoff's measurement does not name (`--max-turns`, `--source tool`, `--query-file`, `-p`), and `parse_stream` requires `subtype: init` and a `model` key on the `system` line, which the handoff also does not state. The tests run a stub, so none of this is proven against Hermes. A wrong guess fails closed (non-zero exit or a refused stream), so no bad reply can pass. | In acceptance step 2 the conductor confirms the exact command and the `system` line's shape, and the Part A report records them. |
| F2 | advisory | tests/test_nous_send.py:236 | `test_a_timeout_ends_the_children_and_leaves_no_folder` proves that the Hermes process is killed and the folder removed, but not that the grandchild `sleep 30` died: the test would also pass if only the direct child were killed. | Have the stub write the grandchild's pid to a file and assert that the pid is gone after the timeout. |
| F3 | advisory | kgme/nous_review.py:33 | `count_rows` counts only lines that start with a pipe. A reply whose header row has a leading pipe but whose blocking row does not (`F1 \| blocking \| ...`) parses as zero findings, so a PASS above it counts. It takes a self-contradictory reply to reach this. | Count every line in the Findings section that holds a pipe and is not the header, the rule line or the `(none)` row. |
| F4 | advisory | kgme/nous_review.py:66 | `run_diff` accepts only `HANDOFF-NNNN`, so a crew unit such as `HANDOFF-0150:send` is refused before anything is sent. Every review also goes out as cycle 1 with no earlier findings, which the report states. | Part B strips the task suffix before calling `review` and decides how a second cycle is sent. |
| F5 | advisory | kgme/nous_send.py:109 | `send` writes the query file inline, not through a `write_*` function, and the stream parsing sits in the same module as the subprocess call. ADR-015 asks for effects named and apart from logic. `kgme/diff_lane.py` has the same mix. | Move the write into `write_query(folder, text)`; split out the parsing only if the module grows. |
| F6 | advisory | kgme/nous_send.py:12 | `[providers] nous_profile` is read by code but is not in `kgme.toml`, and the 600-second timeout is a constant. ADR-015 puts all configuration in the one TOML file. Part A is new files only, so the builder could not add the key, and the report says so. | Part B, or Michou, adds `nous_profile` to `kgme.toml` with its description. |
| F7 | cosmetic | docs/audit/2026-12-25-reviews-through-nous.md:47 | "How to check it" gives `uv run pytest`, while the task's acceptance check is `uv run --frozen pytest`. | Add `--frozen`. |

## Verdict

PASS

## Notes

- **Reviewed:** `logs/scratch/review-handoff-0150-send.patch`, sha256 prefix `dee0b83260ce783a`, which matches the `.sha` file beside it.
- **Not run:** I ran no tests, since the sandbox is read-only. "Red before, green after" is the builder's statement in the report, not something I checked.
- **Docstrings:** the review prompt still asks for them, but ADR-034 (accepted 2026-12-02) amends ADR-015 and bans comments and docstrings. The new modules have none, and the only comments are bare `# fmt: skip`, so I raised no finding. The prompt's docstring clause is stale.
- **Handoff items 1 to 3:** each is built and has a test.
  - **Item 1, `send`:** the query file goes in a fresh temporary folder that is refused if it sits inside a repository. The command is an argument list with no shell, and `-t ""` and `--safe-mode` are fixed. Model and profile names that could read as options are refused. It times out at 600 seconds, kills the process group, and the folder is removed on every path.
  - **Item 2, the stream check:** exactly one `system` line naming the model, then text lines, then one `result` line with integer exit code 0 and text that matches the text lines. Any other line refuses the reply, and errors never quote the stream.
  - **Item 3, `review`:** it goes through `run_diff`, so the class check and the `memory/` and `logs/` path check run before anything is sent. An unreadable reply raises `UnreadableReply` and the ledger records an error outcome.
- **"Tests, red first" list:** every Part A line has a test, and every test carries an ADR-016 class marker. The Part B line is out of this task.
- **Rules ahead of the patch:** `review` passes the rules plus the patch to `check_patch`. The current `control/review/prompt.md` has no line that reads as a patch header, and `test_the_loops_own_prompt_can_be_carried` holds that. A later prompt edit that adds a `rename from` or `copy to` line would make `run_diff` refuse, not leak.
- **Absent by the conductor's ruling, not judged:** Part B (items 4 to 6, `tests/test_nous_route.py`) and acceptance steps 2 and 3. The report lists them as pending.
- **Cannot send from this tree:** `kgme.toml` on this branch still has `nous = "none"`, so `run_diff` refuses. The report says so. The live step needs the class change the handoff describes.
- **Other checks:** the files are 70, 117, 164 and 265 lines. There is no new dependency, no `shell=True` and no TODO. `AUDIT-0413` is used by no other file under `docs/audit/`.
