---
id: AUDIT-0477
type: report
status: final
handoff: HANDOFF-0168:text
author: codex
source: inferred
sources: ["HANDOFF-0168:text", "staged diff sha256 163dc26fa6f7ea2a87f6899420316a42069a1c03feb7621cefc3f6adc0286400"]
tier: 2
created: 2026-12-26T00:21:09-08:00
period: 2026-12-26
review_cycle: 1
reviewer: claude-fable-5-2
verdict: BLOCK
open_blocking: [F1]
---

# Review of HANDOFF-0168:text, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `163dc26fa6f7ea2a87f6899420316a42069a1c03feb7621cefc3f6adc0286400`. Verdict **BLOCK**: blocking 1, transient 0, cosmetic 2, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_worker.py:142-165, 196-216; kgme/cheap.py:190-207 | The link check and the file access are two separate steps, and model-written code can still be running between them. `find_place` tests `is_symlink()` and `st_nlink` on each path, then `read_file` calls `read_bytes()` and `write_edits` calls `write_bytes()` on the same path later. `run_red` uses `subprocess.run`, which returns when the direct child exits and its pipes close, so a process that forks, closes its descriptors and loops `rename` between a plain file and a link in the export outlives the acceptance run. KGME's next read or write is unsandboxed. A won race sends a fenced file (`memory/`, `~/.ssh`) to Nous, since the kept-name filter matches names and not contents, or writes model text outside the export. The report's line "A link in the export is neither read nor written" therefore does not hold against the party the sandbox exists for. This is reasoned from the code, not run. | Open each path component with `os.open(..., O_NOFOLLOW)` through a `dir_fd` walk from the export, `fstat` the descriptor for regular file and `st_nlink == 1`, and read or write through that descriptor. Add a test that swaps the path for a link between the check and the open. |
| F2 | advisory | kgme/nous_worker.py:1-346; kgme/worker_lane.py:1-404 | Both files are over the ADR-015 limit of about 300 lines. The report's Limits name only `worker_lane.py` ("about 410", actual 404) and omit `nous_worker.py` at 346. | Split `nous_worker.py` along its seam: the edit form and its application (`parse_edits` to `write_edits`) in one module, the text, send and rounds in another. Record both in `docs/DEBT.md`. |
| F3 | advisory | kgme/nous_worker.py:219-227 | `trim_output` cuts the acceptance output to its first 4,000 and last 12,000 characters. The handoff's item 2 says a text that is too large is refused, not cut. The cut is marked in the text sent, but the report does not state it. | State the cut and its two sizes in the report's "How it behaves", or have the conductor confirm that item 2 means the whole text only. |
| F4 | advisory | kgme/nous_worker.py:329-331 | Any exception on the first send is "not started", including a `ValueError` from `parse_stream` after hermes exited 0. In that case the model answered and tokens may be spent, yet the run is never a try, so the two-try cap does not bound it. The handoff's item 5 lists API error, no credit, refused login and timeout only. | Count as not started only `RuntimeError` and `TimeoutError` from `run_hermes`; treat an unreadable stream as an answered round with tokens unknown. |
| F5 | cosmetic | kgme/nous_worker.py:142, 219, 239 | `find_place` (stat, exists, resolve), `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) touch disk without a `read_*` name, against the ADR-015 naming rule. | Rename to `read_place` and `read_model_class`; pass the resolved folders and home into `trim_output`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:46-47 | Two standing gaps sit only in the report: `kgme land` cannot stop a Nous model from reviewing code it wrote, and the acceptance run can read unfenced folders such as `~/Documents`, with its output sent. The repository convention puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The conductor adds both to `docs/DEBT.md` at integration. |
| F7 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:57 | "How to check it" names two test files; the task's acceptance command has three, with `tests/test_land_two.py`. | Use the task's acceptance command verbatim. |

## Verdict

BLOCK

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | blocking | kgme/nous_worker.py:142-165, 196-216; kgme/cheap.py:190-207 | The link check and the file access are two separate steps, and model-written code can still be running between them. `find_place` tests `is_symlink()` and `st_nlink` on each path, then `read_file` calls `read_bytes()` and `write_edits` calls `write_bytes()` on the same path later. `run_red` uses `subprocess.run`, which returns when the direct child exits and its pipes close, so a process that forks, closes its descriptors and loops `rename` between a plain file and a link in the export outlives the acceptance run. KGME's next read or write is unsandboxed. A won race sends a fenced file (`memory/`, `~/.ssh`) to Nous, since the kept-name filter matches names and not contents, or writes model text outside the export. The report's line "A link in the export is neither read nor written" therefore does not hold against the party the sandbox exists for. This is reasoned from the code, not run. | Open each path component with `os.open(..., O_NOFOLLOW)` through a `dir_fd` walk from the export, `fstat` the descriptor for regular file and `st_nlink == 1`, and read or write through that descriptor. Add a test that swaps the path for a link between the check and the open. |
| F2 | advisory | kgme/nous_worker.py:1-346; kgme/worker_lane.py:1-404 | Both files are over the ADR-015 limit of about 300 lines. The report's Limits name only `worker_lane.py` ("about 410", actual 404) and omit `nous_worker.py` at 346. | Split `nous_worker.py` along its seam: the edit form and its application (`parse_edits` to `write_edits`) in one module, the text, send and rounds in another. Record both in `docs/DEBT.md`. |
| F3 | advisory | kgme/nous_worker.py:219-227 | `trim_output` cuts the acceptance output to its first 4,000 and last 12,000 characters. The handoff's item 2 says a text that is too large is refused, not cut. The cut is marked in the text sent, but the report does not state it. | State the cut and its two sizes in the report's "How it behaves", or have the conductor confirm that item 2 means the whole text only. |
| F4 | advisory | kgme/nous_worker.py:329-331 | Any exception on the first send is "not started", including a `ValueError` from `parse_stream` after hermes exited 0. In that case the model answered and tokens may be spent, yet the run is never a try, so the two-try cap does not bound it. The handoff's item 5 lists API error, no credit, refused login and timeout only. | Count as not started only `RuntimeError` and `TimeoutError` from `run_hermes`; treat an unreadable stream as an answered round with tokens unknown. |
| F5 | cosmetic | kgme/nous_worker.py:142, 219, 239 | `find_place` (stat, exists, resolve), `trim_output` (`Path.home()`, `resolve()`) and `check_model` (registry and config reads) touch disk without a `read_*` name, against the ADR-015 naming rule. | Rename to `read_place` and `read_model_class`; pass the resolved folders and home into `trim_output`. |
| F6 | advisory | docs/audit/2026-12-25-nous-writes-code.md:46-47 | Two standing gaps sit only in the report: `kgme land` cannot stop a Nous model from reviewing code it wrote, and the acceptance run can read unfenced folders such as `~/Documents`, with its output sent. The repository convention puts known gaps in `docs/DEBT.md`, which is outside this task's Outputs. | The conductor adds both to `docs/DEBT.md` at integration. |
| F7 | cosmetic | docs/audit/2026-12-25-nous-writes-code.md:57 | "How to check it" names two test files; the task's acceptance command has three, with `tests/test_land_two.py`. | Use the task's acceptance command verbatim. |

## Verdict
BLOCK, 1 blocking finding open (F1).

## Notes
- **Reviewed:** sha256 prefix `163dc26fa6f7ea2a`, matching the `.sha` file. I ran no tests, as instructed, so red-before and green-after are the builder's statement and the gate's to confirm.
- **F1 is a judgement on class.** The handoff never asks for link safety; the builder added it and the report claims it. I blocked because `kgme/nous_worker.py` is a protected safety file and the gap crosses the read fence under the lane's own premise that the acceptance run executes untrusted code. If the arbiter rules a deliberately racing model outside the mandate, F1 downgrades to advisory, the report line is reworded, and the diff passes.
- **Handoff items 1 to 6** each have code and a test.
  - Item 1: `read_route` sends `nous:<id>` with `--handoff` and `--task` to the lane and refuses `--red`, extra arguments and a bad name.
  - Item 2: class, kept names, Tier 1 paths and the 300,000-character limit are checked on every round, before any send.
  - Item 3: all edits are computed in memory before any write, and a failed write is rolled back.
  - Item 4: at most four rounds, and the try cap is unchanged at two.
  - Item 5: the Nous route can never record `tokens=0` (`Built.tokens` returns `-` for a zero sum), so an answered Nous run always counts. The test's summary for the 2026-12-25 run matches the line recorded at `logs/ledger/2026-12.jsonl:15166`.
  - Item 6: two Seatbelt deny rules after the export's allow cover `.git` as a folder and as a worktree pointer, on both routes.
- **Sandbox cases:** the eight in `tests/test_nous_worker.py` and one in `tests/test_worker_lane.py` are stated as not provable in the builder's sandbox. Only the gate's run is evidence for item 6.
- **ADR-015 and ADR-034:** apart from F2 and F5, the new code has no comment, docstring, TODO, `shell=True` or new dependency, and git runs as argument lists.
- **`--red` route:** no test in this task's three files covers it. Its only change is the shared `run_red` (secret-named environment variables dropped, `.git` denied), so `make check` at integration is its evidence.
- **For the integration review:** the report says the first real run needs `[providers] nous = "code"` in `kgme.toml`, while the handoff says it needs nothing from Michou. That key sets the class for every Nous model, reviews included.
