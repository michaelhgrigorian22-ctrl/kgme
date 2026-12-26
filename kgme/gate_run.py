import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kgme import config, gate, paths
from kgme.sync_git import run_git

PARENT_POLL_SECONDS = 1.0
OUTPUT_CHARS = 4000
RECORDER = "kgme.gate_run"


@dataclass
class Recorder:
    path: Path | None = None
    chosen: frozenset[str] | None = None
    keys: dict[str, str] = field(default_factory=dict)
    seen: Counter = field(default_factory=Counter)

    def key(self, nodeid: str) -> str:
        return self.keys.get(nodeid, nodeid)

    def write(self, **record: object) -> None:
        if self.path is not None:
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")


RECORD = Recorder()


def pytest_addoption(parser: Any) -> None:
    parser.addoption("--gate-record", default=None)
    parser.addoption("--gate-tests", default=None)
    parser.addoption("--gate-parent", default=0, type=int)


def run_parent_watch(parent: int, read_parent: Callable[[], int], never: threading.Event) -> None:
    while read_parent() == parent:
        never.wait(PARENT_POLL_SECONDS)
    os.killpg(os.getpid(), signal.SIGKILL)


def pytest_configure(config: Any) -> None:
    parent = config.getoption("--gate-parent")
    if parent:
        watch = (parent, os.getppid, threading.Event())
        threading.Thread(target=run_parent_watch, args=watch, daemon=True).start()
    named = config.getoption("--gate-record")
    RECORD.path = Path(named) if named else None
    chosen = config.getoption("--gate-tests")
    RECORD.chosen = frozenset(json.loads(Path(chosen).read_text())) if chosen else None


def pytest_itemcollected(item: Any) -> None:
    base = item.nodeid.partition("[")[0]
    RECORD.seen[base] += 1
    if base != item.nodeid:
        RECORD.keys[item.nodeid] = gate.stable_key(base, RECORD.seen[base])


def pytest_collection_modifyitems(items: list[Any]) -> None:
    if RECORD.chosen is not None:
        items[:] = [item for item in items if RECORD.key(item.nodeid) in RECORD.chosen]


def pytest_collection_finish(session: Any) -> None:
    if session.config.option.collectonly:
        for item in session.items:
            RECORD.write(what="collect", test=RECORD.key(item.nodeid), name=item.nodeid)


def pytest_runtest_logstart(nodeid: str) -> None:
    RECORD.write(what="start", test=RECORD.key(nodeid))


def pytest_runtest_logfinish(nodeid: str) -> None:
    RECORD.write(what="finish", test=RECORD.key(nodeid))


def kind_of(when: str, outcome: str, expected: bool) -> str:
    if outcome == "failed":
        return "failed" if when == "call" else "error"
    if outcome == "skipped":
        return "xfailed" if expected else "skipped"
    if when != "call":
        return ""
    return "xpassed" if expected else "passed"


def pytest_runtest_logreport(report: Any) -> None:
    kind = kind_of(report.when, report.outcome, hasattr(report, "wasxfail"))
    text = report.longreprtext if report.failed else ""
    test = RECORD.key(report.nodeid)
    RECORD.write(what="report", test=test, kind=kind, seconds=report.duration, text=text)


@dataclass
class Batch:
    tests: list[str]
    code: int = 0
    timed_out: bool = False
    output: str = ""
    records: list[dict] = field(default_factory=list)


@dataclass
class Live:
    running: set[subprocess.Popen] = field(default_factory=set)
    stopped: bool = False


def worker_env(environ: dict[str, str]) -> dict[str, str]:
    return {k: v for k, v in environ.items() if k != gate.SCOPE_VARIABLE}


def worker_argv(record: Path, args: list[str]) -> list[str]:
    head = [sys.executable, "-P", "-m", "pytest", "-q", "-p", RECORDER, "-p", "no:cacheprovider"]
    own = [f"--gate-record={record}", f"--basetemp={record.parent / 't'}"]
    return [*head, *own, f"--gate-parent={os.getpid()}", *args]


def read_records(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            found.append(json.loads(line))
        except ValueError:
            continue
    return found


def run_worker_kill(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        process.kill()


def write_chosen(where: Path, tests: list[str]) -> list[str]:
    chosen = where / "tests.json"
    chosen.write_text(json.dumps(tests), encoding="utf-8")
    return [f"--gate-tests={chosen}", *dict.fromkeys(t.partition("::")[0] for t in tests)]


def run_batch(root: Path, tests: list[str], folder: Path, timeout: int, live: Live) -> Batch:
    where = Path(tempfile.mkdtemp(dir=folder))
    done = run_pytest(root, write_chosen(where, tests), where, timeout, live)
    done.tests = tests
    return done


def run_pytest(root: Path, args: list[str], folder: Path, timeout: int, live: Live) -> Batch:
    where = Path(tempfile.mkdtemp(dir=folder))
    record, said = where / "record.jsonl", where / "output.txt"
    done = Batch(tests=[])
    with open(said, "wb") as handle:
        process = subprocess.Popen(
            worker_argv(record, args), cwd=root, env=worker_env(dict(os.environ)),
            stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT,
            start_new_session=True,
        )  # fmt: skip
        live.running.add(process)
        if live.stopped:
            run_worker_kill(process)
        try:
            done.code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            done.timed_out = True
            run_worker_kill(process)
            done.code = process.wait()
        finally:
            live.running.discard(process)
    done.output = said.read_text(encoding="utf-8", errors="replace")
    done.records = read_records(record)
    return done


def take_batch(tally: gate.Tally, batch: Batch, timeout: int) -> list[str]:
    before = len(tally.failures)
    for record in batch.records:
        gate.add_record(tally, record)
    left = [t for t in batch.tests if t not in tally.finished]
    how = f"timed out after {timeout}s" if batch.timed_out else f"died with exit {batch.code}"
    tail = batch.output[-OUTPUT_CHARS:]
    if not left:
        if batch.code and len(tally.failures) == before:
            gate.add_failure(tally, batch.tests[-1], f"its worker {how} after the tests\n{tail}")
        return []
    started = [r["test"] for r in batch.records if r["what"] == "start" and r["test"] in left]
    if started:
        gate.add_failure(tally, started[-1], f"the worker {how} in this test\n{tail}")
    elif len(left) == len(batch.tests):
        for test in left:
            gate.add_failure(tally, test, f"the worker {how} before this test\n{tail}")
    else:
        previous = [t for t in batch.tests if t not in left][-1]
        gate.add_failure(tally, previous, f"its worker {how} after this test\n{tail}")
    return [t for t in batch.tests if t not in tally.finished]


def run_batches(
    root: Path,
    batches: list[list[str]],
    workers: int,
    folder: Path,
    timeout: int,
    tally: gate.Tally,
    live: Live,
) -> None:
    waiting = list(batches)
    held: set[Future[Batch]] = set()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        try:
            while waiting or held:
                while waiting and len(held) < workers:
                    held.add(pool.submit(run_batch, root, waiting.pop(0), folder, timeout, live))
                ended, held = wait(held, return_when=FIRST_COMPLETED)
                for future in ended:
                    left = take_batch(tally, future.result(), timeout)
                    if left:
                        waiting.insert(0, left)
        except BaseException:
            live.stopped = True
            for process in list(live.running):
                run_worker_kill(process)
            raise


def read_changed(root: Path) -> list[str]:
    listed = run_git(
        ["status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all"],
        root,
        check=False,
    )
    if listed.returncode != 0:
        return []
    return [entry[3:] for entry in listed.stdout.split("\0") if len(entry) > 3]


def read_load() -> str:
    try:
        return f"{os.getloadavg()[0]:.1f}"
    except OSError:
        return "unknown"


def run_gate(root: Path, args: list[str], options: gate.Options, scope: str) -> int:
    started = time.monotonic()
    load = read_load()
    live = Live()
    tally = gate.Tally()
    with tempfile.TemporaryDirectory(prefix="kgme-gate-", ignore_cleanup_errors=True) as name:
        folder = Path(name)
        found = run_pytest(root, ["--collect-only", *args], folder, options.timeout, live)
        tally.names = {r["test"]: r["name"] for r in found.records if r["what"] == "collect"}
        tests = list(tally.names)
        if found.code != 0 or not tests:
            print(found.output)
            print(f"kgme gate: the tests could not be collected (exit {found.code})")
            return found.code or 1
        chosen, why = gate.FULL, "the whole suite"
        if scope == gate.DIFF:
            changed = gate.without_records(read_changed(root))
            chosen, why = gate.choose_scope(changed, tests, options.document_tests)
        if chosen == gate.DOCUMENTS:
            tests = [t for t in tests if gate.named(t, options.document_tests)]
        together, alone = gate.split_alone(tests, options.alone)
        batches = gate.make_batches(together, options.workers, options.slow)
        print(
            f"kgme gate: scope={chosen} ({why}); {len(tests)} tests, {len(alone)} of them alone "
            f"after the rest; {len(batches)} batches on {options.workers} workers; load {load}",
            flush=True,
        )
        run_batches(root, batches, options.workers, folder, options.timeout, tally, live)
        together_seconds = time.monotonic() - started
        if alone:
            run_batches(root, [alone], 1, folder, options.timeout, tally, live)
    for test in tests:
        if test not in tally.finished:
            gate.add_failure(tally, test, "no worker reported this test")
    seconds = time.monotonic() - started
    for line in gate.report_lines(tally):
        print(line)
    print("kgme gate: slowest tests")
    for line in gate.slowest_lines(tally):
        print(line)
    print(
        f"kgme gate: scope={chosen} workers={options.workers} together={together_seconds:.0f}s "
        f"alone={seconds - together_seconds:.0f}s load {load} to {read_load()}"
    )
    print(gate.tally_line(tally, seconds))
    return 1 if tally.red else 0


def raise_stop(number: int, frame: object) -> None:
    raise SystemExit(128 + number)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m kgme.gate_run")
    parser.add_argument("--scope", choices=gate.SCOPES, default=gate.FULL)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("rest", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    rest = gate.pytest_args(args.rest)
    options = gate.read_options(config.read_config(), os.cpu_count() or 2, args.workers)
    previous = signal.signal(signal.SIGTERM, raise_stop)
    try:
        return run_gate(paths.root(), rest, options, args.scope)
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    sys.exit(main())
