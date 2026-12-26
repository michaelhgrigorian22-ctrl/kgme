import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from kgme import review

FULL = "full"
DOCUMENTS = "documents"
DIFF = "diff"
SCOPES = (FULL, DIFF)
SCOPE_VARIABLE = "GATE_SCOPE"
DOCUMENT_ROOTS = ("docs/", "memory/")
RECORD_ROOTS = ("logs/",)
DEFAULT_ARGS = ("tests", "-m", "not agents", "--ignore-glob=tests/test_design_*.py")
CODE_DOCUMENTS = ("memory/templates/",)
STALLED_PUSH = "test_stalled_push_is_killed_with_its_helpers_and_is_one_transient_outcome"
DEFAULT_ALONE = (
    "tests/policy",
    "tests/test_guard_decisions.py",
    "tests/test_hooks.py",
    "tests/test_hooks_session_end.py",
    "tests/test_ledger.py::test_configured_test_streams_leave_git_status_unchanged",
    "tests/test_loose_route.py",
    "tests/test_server.py",
    "tests/test_sync.py::test_commit_with_the_hook_enabled_reaches_origin_by_itself",
    "tests/test_sync.py::test_the_post_commit_hook_does_nothing_off_main",
    "tests/test_sync.py::test_the_post_commit_hook_syncs_on_main",
    "tests/test_sync.py::test_c1_f3_the_atlas_is_regenerated_after_every_commit_on_any_branch",
    f"tests/test_sync_guards.py::{STALLED_PUSH}",
)
DEFAULT_DOCUMENT_TESTS = (
    "tests/test_agent_score.py",
    "tests/test_atlas.py::test_the_real_tree_holds_the_acceptance_links",
    "tests/test_atlas.py::test_c1_f4_every_tracked_top_level_folder_is_a_node",
    "tests/test_atlas.py::test_c1_f5_every_existing_file_an_outputs_names_is_linked",
    "tests/test_coherence.py::test_every_finished_handoff_report_exists_on_the_real_tree",
    "tests/test_coherence.py::test_review_finds_a_handoff_by_id_wherever_it_sits",
    "tests/test_coherence.py::test_the_whole_tree_is_coherent_in_a_fresh_clone",
    "tests/test_guard_loop.py::test_the_outputs_section_is_read_as_a_list_of_paths",
    "tests/test_hermes_fence_report.py",
    "tests/test_live_config.py::test_kgme_lint_passes_on_the_real_tree_under_the_live_file",
    "tests/test_live_config.py::test_live_file_every_tier2_nous_id_carries_the_full_evidence",
    "tests/test_live_config.py::test_models_table_in_reader_matches_config",
    "tests/test_live_config.py::test_the_real_vault_and_docs_carry_no_blocking_finding",
    "tests/test_live_config.py::test_the_whole_tree_is_coherent",
    "tests/test_toolbox.py::test_the_real_tree_carries_no_blocking_toolbox_finding",
)
DEFAULT_SLOW = (
    "tests/test_merge.py",
    "tests/test_land_two.py",
    "tests/test_land_undo.py",
    "tests/test_land.py",
    "tests/test_land_after.py",
    "tests/test_crew_resume.py",
    "tests/test_crew_run.py",
    "tests/test_crew_trial_tree.py",
    "tests/test_commit.py",
    "tests/test_sync_guards.py",
    "tests/test_sync.py",
    "tests/test_review_parallel.py",
    "tests/test_atlas_slice.py",
    "tests/test_audit_ids.py",
    "tests/test_gate_run.py",
    "tests/test_width.py",
)
SLOW_BATCH = 4
MAX_WORKERS = 6
BATCHES_PER_WORKER = 6
TIMEOUT_SECONDS = 1500
REPORT_LINE = re.compile(r"^kgme gate: scope=(?P<scope>[a-z]+)\b", re.MULTILINE)
TRAILER = re.compile(r"^kgme gate note: seconds=(?P<seconds>\d+) scope=(?P<scope>[a-z]+)$", re.M)
SECONDS_TOKEN = re.compile(r"\bseconds=(?P<seconds>\d+)\b")
NARROW_TOKEN = re.compile(r"\b(?:check|scope)=\S+")
KINDS = ("failed", "error", "passed", "skipped", "xfailed", "xpassed")


@dataclass(frozen=True)
class Options:
    workers: int
    alone: tuple[str, ...] = DEFAULT_ALONE
    slow: tuple[str, ...] = DEFAULT_SLOW
    document_tests: tuple[str, ...] = DEFAULT_DOCUMENT_TESTS
    timeout: int = TIMEOUT_SECONDS


@dataclass
class Tally:
    counts: dict[str, int] = field(default_factory=lambda: dict.fromkeys(KINDS, 0))
    failures: list[tuple[str, str, str]] = field(default_factory=list)
    finished: set[str] = field(default_factory=set)
    times: dict[str, float] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)

    @property
    def red(self) -> bool:
        return bool(self.counts["failed"] or self.counts["error"])


def pytest_args(rest: list[str]) -> list[str]:
    given = rest[1:] if rest[:1] == ["--"] else rest
    given = given[1:] if given[:1] == ["pytest"] else given
    return given or list(DEFAULT_ARGS)


def without_records(changed: list[str]) -> list[str]:
    return [p for p in changed if not p.startswith(RECORD_ROOTS)]


def read_options(settings: dict, processors: int, asked: int = 0) -> Options:
    table = settings.get("gate", {})
    workers = asked or int(table.get("workers", 0)) or min(MAX_WORKERS, max(2, processors // 2))
    return Options(
        workers=max(1, workers),
        alone=tuple(table.get("alone", DEFAULT_ALONE)),
        slow=tuple(table.get("slow", DEFAULT_SLOW)),
        document_tests=tuple(table.get("document_tests", DEFAULT_DOCUMENT_TESTS)),
        timeout=int(table.get("timeout_seconds", TIMEOUT_SECONDS)),
    )


def is_document(path: str) -> bool:
    return (
        path.endswith(".md")
        and path.startswith(DOCUMENT_ROOTS)
        and not path.startswith(CODE_DOCUMENTS)
    )


def stable_key(base: str, number: int) -> str:
    return f"{base}[#{number}]"


def named(test: str, entries: Iterable[str]) -> bool:
    return any(test == e or test.startswith((f"{e}::", f"{e}[", f"{e}/")) for e in entries)


def choose_scope(changed: list[str], tests: list[str], entries: tuple[str, ...]) -> tuple[str, str]:
    if not changed:
        return FULL, "no changed file was read"
    code = sorted(p for p in changed if not is_document(p))
    if code:
        return FULL, f"{code[0]} is not a document"
    lost = [e for e in entries if not any(named(t, (e,)) for t in tests)]
    if lost or not entries:
        return FULL, f"no document test matches {lost[0] if lost else 'an empty list'}"
    return DOCUMENTS, f"{len(changed)} document(s) changed"


def split_alone(tests: list[str], alone: tuple[str, ...]) -> tuple[list[str], list[str]]:
    return (
        [t for t in tests if not named(t, alone)],
        [t for t in tests if named(t, alone)],
    )


def make_batches(tests: list[str], workers: int, slow: tuple[str, ...]) -> list[list[str]]:
    size = max(1, len(tests) // (workers * BATCHES_PER_WORKER))
    first = [t for entry in slow for t in tests if named(t, (entry,))]
    first = list(dict.fromkeys(first))
    held = set(first)
    rest = [t for t in tests if t not in held]
    return [
        *(first[i : i + SLOW_BATCH] for i in range(0, len(first), SLOW_BATCH)),
        *(rest[i : i + size] for i in range(0, len(rest), size)),
    ]


def add_record(tally: Tally, record: dict) -> None:
    test = record["test"]
    if record["what"] == "finish":
        tally.finished.add(test)
        return
    kind = record.get("kind")
    tally.times[test] = tally.times.get(test, 0.0) + float(record.get("seconds", 0.0))
    if kind in tally.counts:
        tally.counts[kind] += 1
    if kind in ("failed", "error"):
        tally.failures.append((kind, test, str(record.get("text", ""))))


def add_failure(tally: Tally, test: str, why: str) -> None:
    tally.counts["failed"] += 1
    tally.finished.add(test)
    tally.failures.append(("failed", test, why))


def tally_line(tally: Tally, seconds: float) -> str:
    counts = [f"{n} {kind}" for kind, n in tally.counts.items() if n]
    return f"{', '.join(counts) or 'no tests ran'} in {seconds:.2f}s"


def report_lines(tally: Tally) -> list[str]:
    lines = []
    named_failures = [(k, tally.names.get(t, t), text) for k, t, text in tally.failures]
    for _, test, text in named_failures:
        lines += [f"____ {test} ____", text.rstrip()]
    for kind, test, text in named_failures:
        said = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("E ")), "")
        said = said or next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        lines.append(f"{'ERROR' if kind == 'error' else 'FAILED'} {test} - {said[:160]}")
    return lines


def slowest_lines(tally: Tally, count: int = 10) -> list[str]:
    ordered = sorted(tally.times.items(), key=lambda pair: -pair[1])[:count]
    return [f"  {seconds:7.2f}s {tally.names.get(test, test)}" for test, seconds in ordered]


def scope_of(output: str) -> str:
    found = REPORT_LINE.findall(output)
    return found[-1] if found else FULL


def trailer(seconds: float, scope: str) -> str:
    return f"kgme gate note: seconds={round(seconds)} scope={scope}"


def note_tokens(output: str) -> str:
    found = list(TRAILER.finditer(output))
    if not found:
        return ""
    last = found[-1]
    narrow = "" if last["scope"] == FULL else f" scope={last['scope']}"
    return f"{narrow} seconds={last['seconds']}"


def is_gate(event: dict) -> bool:
    return event["kind"] == "note" and (event.get("key") or "").startswith("gate:")


def full_gate(events: list[dict]) -> tuple[str, int] | None:
    gates = [e.get("summary") or "" for e in events if is_gate(e)]
    if not gates or NARROW_TOKEN.search(gates[-1]):
        return None
    return review.green_gate(events)


def last_seconds(events: list[dict]) -> tuple[int, str] | None:
    for event in filter(is_gate, reversed(events)):
        summary = event.get("summary") or ""
        found = SECONDS_TOKEN.search(summary)
        if found and " gate green " in summary and not NARROW_TOKEN.search(summary):
            return int(found["seconds"]), str(event["ts"])
    return None
