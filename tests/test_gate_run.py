import dataclasses
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from kgme import (
    crew,
    crew_io,
    events,
    gate,
    gate_run,
    land,
    review,
    review_io,
    review_run,
    workspace,
)
from tests.test_crew_run import fixture_main, unit_id

pytestmark = pytest.mark.blocking

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
TOY = """
import pytest

def test_one(): pass

@pytest.mark.parametrize("value", ["a b", "x::y", "[z]", "é", "tests/test_q.py::t"])
def test_many(value): pass

@pytest.mark.skip
def test_skipped(): pass

@pytest.mark.xfail
def test_expected(): assert False

@pytest.fixture
def broken(): raise RuntimeError("no fixture")

def test_error(broken): pass

@pytest.fixture
def unclean():
    yield
    raise RuntimeError("no cleanup")

def test_unclean(unclean): pass
"""
BAD = "\ndef test_bad():\n    assert 1 == 2, 'one is not two'\n"
CRASH = "import os, signal\n\ndef test_before(): pass\n\ndef test_crash():\n    {}\n\n" + "".join(
    f"def test_after_{n}(): pass\n\n" for n in range(3)
)
OPTIONS = gate.Options(workers=3, timeout=120)
ROOT = Path(__file__).resolve().parents[1]
RUNNER = ["uv", "run", "python", "-P", "-m", "kgme.gate_run"]
SERIAL_ARGS = ["-q", "tests", "-m", "not agents", "--ignore-glob=tests/test_design_*.py"]


def write_tests(root: Path, **files: str) -> Path:
    (root / "tests").mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (root / "tests" / f"{name}.py").write_text(text)
    return root


def run_toy(root: Path, capsys, scope: str = gate.FULL, options=OPTIONS) -> tuple[int, str]:
    code = gate_run.run_gate(root, ["tests"], options, scope)
    return code, capsys.readouterr().out


def counts(line: str) -> dict[str, int]:
    return {m[2].rstrip("s"): int(m[1]) for m in re.finditer(r"(\d+) ([a-z]+)", line)}


def write_repository(tmp_path: Path) -> Path:
    touch = "from pathlib import Path\n\ndef test_ran(): Path('ran-{0}').touch()\n"
    root = write_tests(tmp_path, test_code=touch.format("code"), test_docs=touch.format("docs"))
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("a note\n")
    (root / "code.py").write_text("x = 1\n")
    (root / ".gitignore").write_text("ran-*\n__pycache__/\n.pytest_cache/\n")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "toy"]):
        subprocess.run([*GIT, *args], cwd=root, check=True)
    return root


def ran(root: Path) -> list[str]:
    return sorted(p.name for p in root.glob("ran-*"))


def test_the_parallel_total_is_the_serial_total(tmp_path, capsys) -> None:
    root = write_tests(tmp_path, test_toy=TOY, test_bad=BAD, test_more=TOY)
    argv = [sys.executable, "-P", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]
    serial = subprocess.run(argv, cwd=root, capture_output=True, text=True, check=False)
    code, out = run_toy(root, capsys)
    assert code == serial.returncode == 1
    wanted = counts(serial.stdout.strip().splitlines()[-1].partition(" in ")[0])
    assert counts(out.strip().splitlines()[-1].partition(" in ")[0]) == wanted
    assert wanted == {"failed": 1, "passed": 14, "skipped": 2, "xfailed": 2, "error": 4}


def test_a_failing_test_is_named_and_the_run_is_red(tmp_path, capsys) -> None:
    code, out = run_toy(write_tests(tmp_path, test_ok=BAD.replace("1 == 2", "1"), t=""), capsys)
    assert code == 0 and "FAILED" not in out
    code, out = run_toy(write_tests(tmp_path, test_bad=BAD), capsys)
    assert code == 1
    assert review.failed_tests(out) == ["tests/test_bad.py::test_bad"]
    assert "one is not two" in out
    assert review.gate_failures(code, out[-2000:]) == 1


@pytest.mark.parametrize("dies", ["os._exit(0)", "os._exit(3)", "os.kill(os.getpid(), 9)"])
def test_a_worker_that_dies_fails_its_test_and_loses_no_other(tmp_path, capsys, dies) -> None:
    root = write_tests(tmp_path, test_crash=CRASH.format(dies), test_toy=TOY.split("@pytest")[0])
    code, out = run_toy(root, capsys, options=gate.Options(workers=1, timeout=120))
    assert code == 1
    assert review.failed_tests(out) == ["tests/test_crash.py::test_crash"]
    assert "died with exit" in out
    assert counts(out.strip().splitlines()[-1].partition(" in ")[0]) == {"failed": 1, "passed": 5}


def test_a_test_named_anew_at_every_collection_still_runs_once(tmp_path, capsys) -> None:
    text = (
        "import pytest, uuid\n\n"
        "@pytest.mark.parametrize('v', [uuid.uuid4().hex for _ in '12345'])\n"
        "def test_new(v):\n    open(v, 'x').close()\n\n"
        "@pytest.mark.parametrize('n', [1, 2, 3])\ndef test_n(n): assert n != 2\n"
    )
    root = write_tests(tmp_path, test_new=text, test_toy=TOY.split("@pytest")[0])
    code, out = run_toy(root, capsys)
    assert code == 1
    assert review.failed_tests(out) == ["tests/test_new.py::test_n[2]"]
    assert counts(out.strip().splitlines()[-1].partition(" in ")[0]) == {"failed": 1, "passed": 8}
    assert len([p for p in root.iterdir() if p.is_file()]) == 5


def test_a_hung_test_fails_and_the_rest_still_run(tmp_path, capsys) -> None:
    root = write_tests(tmp_path, test_hang=CRASH.format("import time; time.sleep(600)"))
    code, out = run_toy(root, capsys, options=gate.Options(workers=1, timeout=20))
    assert code == 1 and "timed out after 20s" in out
    assert counts(out.strip().splitlines()[-1].partition(" in ")[0]) == {"failed": 1, "passed": 4}


def test_a_worker_that_dies_before_or_after_its_tests_is_red() -> None:
    tally = gate.Tally()
    batch = gate_run.Batch(tests=["t.py::a", "t.py::b"], code=4, output="usage")
    assert gate_run.take_batch(tally, batch, 5) == []
    assert tally.counts["failed"] == 2 and tally.finished == {"t.py::a", "t.py::b"}
    tally = gate.Tally()
    records = [{"what": w, "test": "t.py::a", "kind": "passed"} for w in ("start", "report")]
    batch.records = [*records, {"what": "finish", "test": "t.py::a"}]
    assert gate_run.take_batch(tally, batch, 5) == ["t.py::b"] and tally.red
    batch.tests = ["t.py::a"]
    tally = gate.Tally()
    assert gate_run.take_batch(tally, batch, 5) == [] and tally.red


def test_tests_that_cannot_be_collected_are_red(tmp_path, capsys) -> None:
    code, out = run_toy(write_tests(tmp_path, test_broken="import nothing_here\n"), capsys)
    assert code != 0 and "could not be collected" in out
    code, out = run_toy(write_tests(tmp_path / "none", helper=""), capsys)
    assert code != 0


def test_the_alone_tests_run_after_the_rest_in_one_process(tmp_path, capsys) -> None:
    line = "import os, time\n\n" + "".join(
        f"def test_{n}():\n    time.sleep(0.2)\n"
        f"    open('log', 'a').write(f'{{__name__}} {{os.getpid()}}\\n')\n\n"
        for n in range(3)
    )
    root = write_tests(tmp_path, test_a_alone=line, test_b=line, test_c=line)
    options = dataclasses.replace(OPTIONS, alone=("tests/test_a_alone.py",))
    code, out = run_toy(root, capsys, options=options)
    assert code == 0, out
    rows = [ln.split() for ln in (root / "log").read_text().splitlines()]
    assert len(rows) == 9
    assert {name.rpartition(".")[2] for name, _ in rows[-3:]} == {"test_a_alone"}
    assert len({pid for _, pid in rows[-3:]}) == 1
    assert len({pid for _, pid in rows[:6]}) > 1


def test_a_documents_diff_starts_no_code_test_and_one_code_file_beside_it_does(
    tmp_path, capsys
) -> None:
    root = write_repository(tmp_path)
    options = dataclasses.replace(OPTIONS, document_tests=("tests/test_docs.py",))
    (root / "docs" / "note.md").write_text("another\n")
    (root / "docs" / "new.md").write_text("new\n")
    code, out = run_toy(root, capsys, gate.DIFF, options)
    assert code == 0 and ran(root) == ["ran-docs"]
    assert gate.scope_of(out) == gate.DOCUMENTS
    (root / "code.py").write_text("x = 2\n")
    code, out = run_toy(root, capsys, gate.DIFF, options)
    assert code == 0 and ran(root) == ["ran-code", "ran-docs"]
    assert gate.scope_of(out) == gate.FULL and "code.py is not a document" in out


def test_without_the_diff_scope_a_documents_diff_runs_everything(tmp_path, capsys) -> None:
    root = write_repository(tmp_path)
    options = dataclasses.replace(OPTIONS, document_tests=("tests/test_docs.py",))
    (root / "docs" / "note.md").write_text("another\n")
    code, _ = run_toy(root, capsys, gate.FULL, options)
    assert code == 0 and ran(root) == ["ran-code", "ran-docs"]


def test_a_document_moved_out_of_code_counts_both_names(tmp_path) -> None:
    root = write_repository(tmp_path)
    subprocess.run([*GIT, "mv", "code.py", "docs/code.md"], cwd=root, check=True)
    assert sorted(gate_run.read_changed(root)) == ["code.py", "docs/code.md"]


@pytest.mark.parametrize(
    ("changed", "scope"),
    [
        ([], gate.FULL),
        (["docs/a.md"], gate.DOCUMENTS),
        (["docs/a.md", "memory/notes/b.md"], gate.DOCUMENTS),
        (["docs/a.md", "kgme/cli.py"], gate.FULL),
        (["docs/design/station/index.html"], gate.FULL),
        (["CLAUDE.md"], gate.FULL),
        (["control/review/prompt.md"], gate.FULL),
        (["Makefile"], gate.FULL),
        (["docsx/a.md"], gate.FULL),
        (["memory/templates/daily.md"], gate.FULL),
    ],
)
def test_the_scope_of_a_diff(changed: list[str], scope: str) -> None:
    tests = ["tests/test_docs.py::test_a", "tests/test_code.py::test_b"]
    assert gate.choose_scope(changed, tests, ("tests/test_docs.py",))[0] == scope


def test_a_document_test_that_is_gone_means_the_whole_suite() -> None:
    tests = ["tests/test_docs.py::test_a"]
    assert gate.choose_scope(["docs/a.md"], tests, ("tests/test_gone.py",))[0] == gate.FULL
    assert gate.choose_scope(["docs/a.md"], tests, ())[0] == gate.FULL
    assert gate.without_records(["logs/ledger/2026-12.jsonl", "docs/a.md"]) == ["docs/a.md"]


def test_every_test_is_in_one_batch_and_the_slow_ones_come_first() -> None:
    tests = [f"tests/t{n % 7}.py::test_{n}" for n in range(200)]
    batches = gate.make_batches(tests, 4, ("tests/t3.py", "tests/t5.py::test_5"))
    assert sorted(t for b in batches for t in b) == sorted(tests)
    slow = [gate.named(b[0], ("tests/t3.py", "tests/t5.py::test_5")) for b in batches]
    assert slow == sorted(slow, reverse=True) and slow.count(True) == 8
    assert max(len(b) for b, first in zip(batches, slow, strict=True) if first) == gate.SLOW_BATCH
    assert gate.named("tests/t.py::test_1[a]", ("tests/t.py::test_1",))
    assert not gate.named("tests/t.py::test_10", ("tests/t.py::test_1",))


def test_the_options_have_safe_defaults_and_read_every_key() -> None:
    found = gate.read_options({}, 8)
    assert found.workers == 4 and found.alone == gate.DEFAULT_ALONE
    assert gate.read_options({}, 1).workers == 2
    assert gate.read_options({}, 64).workers == gate.MAX_WORKERS
    table = {"workers": 3, "alone": ["a"], "slow": ["b"], "document_tests": []}
    table["timeout_seconds"] = 9
    assert gate.read_options({"gate": table}, 8) == gate.Options(3, ("a",), ("b",), (), 9)
    assert gate.read_options({"gate": table}, 8, 5).workers == 5


def test_each_worker_has_its_own_temporary_folder(tmp_path, capsys) -> None:
    text = "def test_{0}(tmp_path): open('log', 'a').write(f'{{tmp_path.parent}}\\n')\n"
    root = write_tests(tmp_path, test_a=text.format("a"), test_b=text.format("b"))
    code, out = run_toy(root, capsys)
    folders = [Path(line) for line in (root / "log").read_text().splitlines()]
    assert code == 0 and len(set(folders)) == 2, out
    assert not any(folder.exists() for folder in folders)


def test_the_check_line_may_name_pytest_and_its_arguments() -> None:
    assert gate.pytest_args(["--", "pytest", "-q", "tests"]) == ["-q", "tests"]
    assert gate.pytest_args(["--", "tests"]) == ["tests"]
    assert gate.pytest_args([]) == list(gate.DEFAULT_ARGS)


def run_check_line(scope: str) -> list[str]:
    dropped = ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", gate.SCOPE_VARIABLE)
    env = {k: v for k, v in os.environ.items() if k not in dropped}
    env |= {gate.SCOPE_VARIABLE: scope} if scope else {}
    said = subprocess.run(
        ["make", "-n", "check"], cwd=ROOT, env=env, capture_output=True, text=True, check=True
    )
    [line] = [shlex.split(ln) for ln in said.stdout.splitlines() if "pytest" in ln]
    assert line[: len(RUNNER)] == RUNNER
    return line[len(RUNNER) :]


@pytest.mark.parametrize(("asked", "scope"), [("", gate.FULL), (gate.DIFF, gate.DIFF)])
def test_the_check_line_reaches_the_runner_as_it_was_given(monkeypatch, asked, scope) -> None:
    seen = []
    monkeypatch.setattr(gate_run.config, "read_config", lambda: {})
    monkeypatch.setattr(gate_run, "run_gate", lambda *given: seen.append(given) or 0)
    line = run_check_line(asked)
    assert line == [*(["--scope", asked] if asked else []), "--", "pytest", *SERIAL_ARGS]
    assert gate_run.main(line) == 0
    [(_, args, _, given_scope)] = seen
    assert args == SERIAL_ARGS and given_scope == scope


@pytest.mark.parametrize("asked", ["", gate.DIFF])
@pytest.mark.parametrize(("body", "code"), [("", 0), (BAD, 1)], ids=["green", "red"])
def test_the_check_line_runs_what_the_serial_line_ran_and_is_red_on_a_failure(
    tmp_path, monkeypatch, capsys, asked: str, body: str, code: int
) -> None:
    left_out = f"import pytest\n\n@pytest.mark.agents{BAD}"
    root = write_tests(
        tmp_path, test_ok=f"def test_ok(): pass\n{body}", test_agents=left_out, test_design_x=BAD
    )
    argv = [sys.executable, "-P", "-m", "pytest", "-p", "no:cacheprovider", *SERIAL_ARGS]
    serial = subprocess.run(argv, cwd=root, capture_output=True, text=True, check=False)
    monkeypatch.setattr(gate_run.config, "read_config", lambda: {})
    monkeypatch.setattr(gate_run.paths, "root", lambda: root)
    assert gate_run.main(run_check_line(asked)) == serial.returncode == code
    out = capsys.readouterr().out
    said = counts(serial.stdout.strip().splitlines()[-1].partition(" in ")[0])
    assert said["deselected"] == 1
    wanted = {kind: n for kind, n in said.items() if kind not in ("deselected", "warning")}
    assert f"; {sum(wanted.values())} tests, " in out
    assert counts(out.strip().splitlines()[-1].partition(" in ")[0]) == wanted
    assert ("FAILED tests/test_ok.py::test_bad" in out) == bool(body)


def test_the_named_tests_exist() -> None:
    root = Path(__file__).resolve().parents[1]
    for entry in (*gate.DEFAULT_ALONE, *gate.DEFAULT_SLOW, *gate.DEFAULT_DOCUMENT_TESTS):
        name, _, test = entry.partition("::")
        assert (root / name).exists(), entry
        assert not test or f"def {test}(" in (root / name).read_text(), entry


def write_gate_toy(tmp_path: Path, tag: str, recipe: str):
    h = unit_id(tag)
    main, _, places = fixture_main(tmp_path, h)
    dirs = dataclasses.replace(places.dirs, ledger=tmp_path / "ledger", trace=tmp_path / "trace")
    (main / "Makefile").write_text(f"check:\n\t@{recipe}\n")
    return h, main, dataclasses.replace(places, dirs=dirs)


@pytest.mark.parametrize(
    ("recipe", "narrow"),
    [("true", ""), ("echo 'kgme gate: scope=$(GATE_SCOPE)uments x' | sed s/diffu/docu/", "yes")],
)
def test_the_gate_note_carries_its_seconds_and_a_narrow_gate_is_never_reused(
    tmp_path, recipe: str, narrow: str
) -> None:
    h, main, places = write_gate_toy(tmp_path, f"G{len(narrow)}", recipe)
    code, output, tree = review_io.run_make_check(main)
    assert code == 0 and tree
    review_run.write_gate(h, code, output, places, "pair", tree)
    noted = [e for e in review_io.read_handoff_events(h, places.dirs) if e["kind"] == "note"]
    summary = noted[-1]["summary"]
    assert re.search(r" seconds=\d+$", summary)
    assert (" scope=documents " in summary) == bool(narrow)
    task = crew.Task(h, "a", (), "true")
    review_run.write_gate(workspace.unit(task.handoff, task.name), 0, output, places, "u", tree)
    assert (crew_io.read_full_gate(task, places) is None) == bool(narrow)
    assert (gate.last_seconds(noted) is None) == bool(narrow)


@pytest.mark.parametrize("scope", [gate.FULL, gate.DOCUMENTS])
def test_a_pass_after_a_documents_gate_can_land(scope: str) -> None:
    handoff, reviewer = "HANDOFF-0900", "other-model"

    def write(kind: str, key: str, summary: str, **more) -> dict:
        return events.make_event(
            source="kgme", actor="kgme.review", kind=kind, job=f"review:{handoff}", key=key,
            summary=summary, **more,
        )  # fmt: skip

    summary = review.gate_summary(handoff, 0, 0, "a" * 40)
    noted = write("note", "gate:1", summary + gate.note_tokens(gate.trailer(9, scope)))
    asked = write("intent", "cycle:1", f"review:{handoff} cycle 1 by reviewer={reviewer}")
    said = review.summary_line(handoff, 1, "PASS", "b" * 64, [], "AUDIT-0900")
    passed = write("outcome", "cycle:1", said, ref=asked["id"], status="ok")
    assert land.green_before([noted, asked, passed], asked["id"])


def test_a_red_gate_is_no_measure_of_the_check() -> None:
    def note(code: int, seconds: int) -> dict:
        tail = gate.note_tokens(gate.trailer(seconds, gate.FULL))
        summary = review.gate_summary("HANDOFF-0900", code, code, "a" * 40) + tail
        return {"kind": "note", "key": "gate:1", "summary": summary, "ts": "now"}

    assert gate.last_seconds([note(0, 300), note(1, 3)]) == (300, "now")
    assert gate.last_seconds([note(1, 3)]) is None


def test_the_longest_gate_note_keeps_its_scope_and_its_seconds() -> None:
    name = f"HANDOFF-{'9' * 40}:{'t' * 41}"
    note = gate.note_tokens(gate.trailer(99999, gate.DOCUMENTS))
    summary = review.gate_summary(name, 1, 9999, "a" * 40) + note
    assert len(summary) <= events.MAX_SUMMARY_CHARS and summary.endswith("seconds=99999")
    assert gate.note_tokens("no trailer") == ""


def test_the_scope_asked_for_reaches_no_test_and_no_landing(monkeypatch) -> None:
    monkeypatch.setenv(gate.SCOPE_VARIABLE, gate.DIFF)
    assert gate.SCOPE_VARIABLE not in gate_run.worker_env(dict(os.environ))
    assert gate.SCOPE_VARIABLE not in review_io.gate_env(dict(os.environ))


def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.parametrize("stop", [signal.SIGTERM, signal.SIGKILL])
def test_a_stopped_run_leaves_no_worker(tmp_path, stop: signal.Signals) -> None:
    text = "import os, time\n\ndef test_long():\n    open('pid', 'w').write(str(os.getpid()))\n"
    root = write_tests(tmp_path, test_long=f"{text}    time.sleep(600)\n")
    script = (
        "import signal, sys\nfrom pathlib import Path\nfrom kgme import gate, gate_run\n"
        "signal.signal(signal.SIGTERM, gate_run.raise_stop)\n"
        "gate_run.run_gate(Path(sys.argv[1]), ['tests'], gate.Options(workers=1), 'full')\n"
    )
    runner = subprocess.Popen([sys.executable, "-P", "-c", script, str(root)])
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and not (root / "pid").exists():
        time.sleep(0.05)
    time.sleep(0.2)
    worker = int((root / "pid").read_text())
    runner.send_signal(stop)
    wanted = 128 + stop if stop == signal.SIGTERM else -stop
    assert runner.wait(timeout=60) == wanted
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and is_alive(worker):
        time.sleep(0.05)
    assert not is_alive(worker)
