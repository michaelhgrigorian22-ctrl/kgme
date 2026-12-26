import json
import subprocess
import sys
from pathlib import Path

import pytest
from cheaptools import run_out, write_cheap_checkout
from sessiontools import run_git

from kgme import cheap, crew, events, ledger, session, worker_lane, workspace

pytestmark = pytest.mark.blocking

HANDOFF, TASK = "HANDOFF-9047", "lane"
UNIT = crew.unit(HANDOFF, TASK)
CLOSED = "tests/test_lane.py"
ACCEPTANCE = f"{Path(sys.executable).resolve()} -B {CLOSED}"
OUTPUTS = ("kgme/toy.py", "kgme/sub/", CLOSED)
FIXED = "def add(a, b):\n    return a + b\n"
LANE_TEST = (
    "import sys\nfrom pathlib import Path\n"
    "sys.path.insert(0, str(Path.cwd()))\n"
    "from kgme import toy\n"
    "sys.exit(0 if toy.add(2, 2) == 4 and toy.add(1, 2) == 3 else 1)\n"
)
SPOIL = "from pathlib import Path\nPath('tests/test_lane.py').write_text('')\n"


def write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)


def run_plain(where, mains, settings, red, denied, opened=()) -> tuple[int, str]:
    done = subprocess.run(
        cheap.read_red_argv(red), cwd=where, capture_output=True, text=True, timeout=60
    )
    return done.returncode, done.stdout + done.stderr


class Lane:
    def __init__(self, tmp_path: Path) -> None:
        self.base, settings = write_cheap_checkout(tmp_path)
        write(self.base, "kgme/__init__.py", "")
        write(self.base, "kgme/other.py", "VALUE = 1\n")
        write(self.base, "kgme/sub/part.py", "PART = 1\n")
        write(self.base, ".gitignore", "logs/scratch/\nlogs/ledger-test/\n__pycache__/\n")
        run_git(self.base, "add", "-A")
        run_git(self.base, "commit", "-q", "-m", "more")
        self.settings = {**settings, "crew": {"root": str(tmp_path / "work")}}
        self.starts: list[list[str]] = []
        self.seen: set[str] = set()

    def open(self, outputs: tuple[str, ...] = OUTPUTS, acceptance: str = ACCEPTANCE) -> Path:
        task = crew.Task(HANDOFF, TASK, outputs, acceptance, "claude", "claude-opus-5-5")
        self.tree, _ = workspace.run_create(self.settings, self.base, task)
        write(self.tree, CLOSED, LANE_TEST)
        run_git(self.tree, "add", "-A")
        run_git(self.tree, "commit", "-q", "-m", "the tests first")
        self.head = run_out(self.tree, "rev-parse", "HEAD")
        return self.tree

    def run(self, change=None, **more) -> int:
        def run_claude(argv, cwd, env, **_):
            self.starts.append(argv)
            self.seen = {p.relative_to(cwd).as_posix() for p in Path(cwd).rglob("*")}
            if change:
                change(Path(cwd))
            usage = {"input_tokens": 900, "output_tokens": 34}
            reply = {"type": "result", "subtype": "success", "num_turns": 3, "usage": usage}
            return subprocess.CompletedProcess(argv, 0, json.dumps(reply), "")

        given = {"model_key": "cheap", "task": TASK, "run_claude": run_claude} | more
        return session.run_session("work", HANDOFF, [], self.base, self.settings, **given)

    def outcomes(self) -> list[dict]:
        dirs = ledger.read_default_dirs(self.settings, self.base)
        return [e for e in ledger.read(dirs) if e["job"] == f"lane:{UNIT}" and e["status"]]

    def untouched(self) -> bool:
        clean = run_out(self.tree, "status", "--porcelain") == ""
        return clean and run_out(self.tree, "rev-parse", "HEAD") == self.head


@pytest.fixture
def lane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Lane:
    monkeypatch.setattr(cheap, "run_red", run_plain)
    return Lane(tmp_path)


def fix(root: Path) -> None:
    write(root, "kgme/toy.py", FIXED)


def test_the_task_branch_is_exported_and_the_patch_is_left_staged(lane: Lane, capsys) -> None:
    lane.open()
    assert lane.run(fix) == 0, capsys.readouterr().err
    assert CLOSED in lane.seen and not (lane.base / CLOSED).exists()
    assert "memory/notes" not in lane.seen and "logs" not in lane.seen
    assert run_out(lane.tree, "diff", "--cached", "--name-only") == "kgme/toy.py"
    assert run_out(lane.tree, "diff", "--name-only") == ""
    assert run_out(lane.tree, "rev-parse", "HEAD") == lane.head, "never a commit"
    assert "a - b" in (lane.base / "kgme/toy.py").read_text()
    prompt = lane.starts[0][-1]
    assert ACCEPTANCE in prompt and "`docs/audit/toy.md`" in prompt
    assert all(f"`{path}`" in prompt for path in OUTPUTS)
    (outcome,) = lane.outcomes()
    assert outcome["status"] == "ok" and " green" in outcome["summary"]


def test_an_uncommitted_change_is_refused(lane: Lane, capsys) -> None:
    lane.open()
    write(lane.tree, "kgme/new.py", "")
    assert lane.run(fix) == 2
    assert "kgme/new.py" in capsys.readouterr().err and lane.starts == []


def test_a_green_acceptance_command_starts_nothing(lane: Lane, capsys) -> None:
    lane.open()
    write(lane.tree, "kgme/toy.py", FIXED)
    run_git(lane.tree, "commit", "-q", "-am", "built already")
    assert lane.run(fix) == 2
    assert "already green" in capsys.readouterr().err
    assert lane.starts == [] and lane.outcomes() == []
    assert not list((lane.tree.parent).glob("cheap-*"))


@pytest.mark.parametrize(
    "acceptance", ["true", "python3 tests/test_absent.py", "no-such-tool tests/test_lane.py"]
)
def test_a_command_that_proves_nothing_starts_nothing(lane: Lane, acceptance: str) -> None:
    lane.open(acceptance=acceptance)
    assert lane.run(fix) == 2 and lane.starts == []


def move(root: Path) -> None:
    (root / "kgme/other.py").rename(root / "kgme/sub/other.py")


REFUSED = {
    "outside": (lambda r: write(r, "kgme/other.py", "VALUE = 2\n"), "kgme/other.py"),
    "a new file outside": (lambda r: write(r, "kgme/new name.py", "X = 1\n"), "kgme/new name.py"),
    "the closed test": (lambda r: write(r, CLOSED, LANE_TEST + "\n"), CLOSED),
    "a conftest": (lambda r: write(r, "kgme/sub/conftest.py", "\n"), "kgme/sub/conftest.py"),
    "a rename": (move, "kgme/other.py"),
    "a delete": (lambda r: (r / "kgme/other.py").unlink(), "kgme/other.py"),
    "a mode change": (lambda r: (r / "kgme/other.py").chmod(0o755), "kgme/other.py"),
    "a link outside": (lambda r: (r / "kgme/link.py").symlink_to("toy.py"), "kgme/link.py"),
    "a link inside": (lambda r: (r / "kgme/sub/l.py").symlink_to("../toy.py"), "kgme/sub/l.py"),
}


@pytest.mark.parametrize(("change", "named"), REFUSED.values(), ids=REFUSED.keys())
def test_one_path_that_is_not_allowed_refuses_the_whole_patch(
    lane: Lane, capsys, change, named: str
) -> None:
    lane.open()
    assert lane.run(lambda root: (fix(root), change(root))) == 1
    assert named in capsys.readouterr().err
    assert lane.untouched()
    (outcome,) = lane.outcomes()
    assert outcome["status"] == "error" and "patch refused" in outcome["summary"]


def test_no_output_opens_memory_or_logs() -> None:
    touched = {"memory/notes/a.md": "100644", "Logs/ledger/x.jsonl": "100644", "a.py": "100644"}
    found = worker_lane.refused_paths(touched, ("memory/", "Logs/", "a.py"), ())
    assert found == ["Logs/ledger/x.jsonl", "memory/notes/a.md"]


@pytest.mark.parametrize(
    "output", ["kgme/land.py", "Kgme/Land.py", "control/hooks/x.sh", "control/", "kgme/"]
)
def test_safety_code_is_refused_to_a_code_model(lane: Lane, capsys, output: str) -> None:
    lane.open(outputs=("kgme/toy.py", output))
    assert lane.run(fix) == 2
    assert "two PASSes" in capsys.readouterr().err and lane.starts == []


def test_two_red_runs_stop_the_lane(lane: Lane, capsys) -> None:
    lane.open()
    assert lane.run() == 1 and lane.run() == 1
    assert len(lane.outcomes()) == 2 and lane.untouched()
    capsys.readouterr()
    assert lane.run(fix) == 2
    said = capsys.readouterr().err
    assert "2 tries" in said and "fix.patch" in said and len(lane.starts) == 2


def test_a_run_that_was_cut_off_is_a_try(lane: Lane) -> None:
    lane.open()

    def cut(root: Path) -> None:
        raise KeyboardInterrupt

    for _ in range(2):
        with pytest.raises(KeyboardInterrupt):
            lane.run(cut)
    assert lane.run(fix) == 2 and len(lane.starts) == 2


def test_a_session_that_never_started_is_no_try(lane: Lane) -> None:
    lane.open()

    def absent(root: Path) -> None:
        raise FileNotFoundError("claude")

    assert [lane.run(absent) for _ in range(3)] == [2, 2, 2]
    assert lane.run(fix) == 0


@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize("code", [0, 1])
@pytest.mark.parametrize(
    ("usage", "status"),
    [({"input_tokens": 0, "output_tokens": 0}, 402), (None, 401), ({}, 402), ("x", None)],
)
def test_a_session_that_used_no_token_is_no_try(
    lane: Lane, capsys, code: int, usage: object, status: int | None
) -> None:
    lane.open()
    reply = {"type": "result", "is_error": True, "api_error_status": status, "usage": usage}

    def refused(argv, **_):
        return subprocess.CompletedProcess(argv, code, json.dumps(reply), "")

    assert [lane.run(run_claude=refused) for _ in range(3)] == [2, 2, 2]
    assert "not started: no token was used" in capsys.readouterr().err
    assert lane.run(fix) == 0


def lane_events(summary: str) -> list[dict]:
    job, start = "lane:HANDOFF-0167:rows", events.new_ulid()
    shared = {"source": "kgme", "actor": worker_lane.ACTOR, "job": job}
    return [
        events.make_event(kind="intent", summary="lane", id=start, **shared),
        events.make_event(
            kind="outcome", summary=summary, ref=start, status="error", class_="blocking", **shared
        ),
    ]


def test_the_red_run_of_2026_12_25_with_no_token_is_not_counted() -> None:
    said = (
        "lane HANDOFF-0167:rows try=1 model=deepseek-v4.1-flash:cloud seconds=3 tokens=0 red: "
        "red in the export, exit 1"
    )
    for summary, tries in (
        (said, 0),
        (said.replace("tokens=0", "tokens=10"), 1),
        (said.replace("tokens=0", "tokens=-"), 1),
        ("tokens=0", 1),
    ):
        found = worker_lane.lane_runs(lane_events(summary), "lane:HANDOFF-0167:rows")
        assert len(worker_lane.spent(found)) == tries, summary


def test_a_patch_that_is_red_in_the_workspace_is_taken_back_out(
    lane: Lane, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane.open()

    def red_at_home(where, *rest) -> tuple[int, str]:
        return (1, "red here") if where == lane.tree else run_plain(where, *rest)

    monkeypatch.setattr(cheap, "run_red", red_at_home)
    assert lane.run(fix) == 1 and lane.untouched()
    (found,) = (lane.base / "logs/scratch/cheap").glob("*/workspace.txt")
    assert "red here" in found.read_text()


def test_a_green_run_that_rewrites_a_file_is_not_green(lane: Lane, capsys) -> None:
    lane.open()
    assert lane.run(lambda root: write(root, "kgme/toy.py", FIXED + SPOIL)) == 1
    assert CLOSED in capsys.readouterr().err


def test_a_workspace_that_moved_takes_no_patch(lane: Lane, capsys) -> None:
    lane.open()
    assert lane.run(lambda root: (fix(root), write(lane.tree, "kgme/late.py", ""))) == 1
    assert "kgme/late.py" in capsys.readouterr().err
    assert run_out(lane.tree, "diff", "--cached", "--name-only") == ""


def test_the_acceptance_command_runs_in_the_lanes_sandbox(tmp_path: Path, capsys) -> None:
    lane = Lane(tmp_path)
    lane.open()
    escape = lane.base / "escaped"
    code = (
        f"{FIXED}\nimport socket\nfrom pathlib import Path\n"
        "WHERE = Path.cwd().name\n"
        "for act in (\n"
        f"    lambda: Path({str(escape)!r} + WHERE).write_text('x'),\n"
        f"    lambda: Path({str(lane.base / 'CLAUDE.md')!r}).read_text(),\n"
        "    lambda: socket.create_connection(('127.0.0.1', 9), 1),\n"
        "):\n"
        "    try:\n        act()\n"
        "    except PermissionError:\n        continue\n"
        "    except OSError:\n        pass\n"
        "    raise SystemExit(7)\n"
    )
    assert lane.run(lambda root: write(root, "kgme/toy.py", code)) == 0, capsys.readouterr().err
    assert not list(lane.base.glob("escaped*"))
    status, _ = run_plain(lane.tree, [], {}, ACCEPTANCE, [])
    assert status == 7, "the same code outside the sandbox gets through"


@pytest.mark.parametrize(
    "more", [{"red": "true"}, {"dry_run": True}, {"task": None}, {"task": "absent"}]
)
def test_what_the_lane_does_not_take_is_refused(lane: Lane, more: dict) -> None:
    lane.open()
    assert lane.run(fix, **more) == 2 and lane.starts == []


def test_the_table_prints_each_run(lane: Lane, capsys) -> None:
    lane.open()
    lane.run()
    lane.run(fix)
    capsys.readouterr()
    assert worker_lane.run_table(lane.base, lane.settings) == 0
    head, first, last = capsys.readouterr().out.splitlines()
    assert head.split("\t") == list(worker_lane.COLUMNS)
    assert UNIT in first and "toy-model:cloud" in first and "\tred\t" in first
    assert "\t2\t" in last and "\t934\t" in last and "\tgreen\t" in last
