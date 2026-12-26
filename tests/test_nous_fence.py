import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from test_worker_lane import write

from kgme import cheap, paths

pytestmark = pytest.mark.blocking

OSASCRIPT = "/usr/bin/osascript"
RULES = ("(deny mach-lookup)", "(deny appleevent-send)", "(deny lsopen)")
BOARD = """ObjC.import('AppKit');
function run(argv) {
  const board = $.NSPasteboard.pasteboardWithName($(argv[1]));
  const kind = 'public.utf8-plain-text';
  if (argv[0] === 'write') {
    board.clearContents;
    return board.setStringForType($(argv[2]), kind);
  }
  if (argv[0] === 'release') {
    board.releaseGlobally;
    return 'released';
  }
  return ObjC.unwrap(board.stringForType(kind));
}
"""
SMALL = "def test_small():\n    assert 1 + 1 == {}\n"


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv("UV_CACHE_DIR", raising=False)
    for name, asked in {"UV_PYTHON_INSTALL_DIR": "python", "UV_CACHE_DIR": "cache"}.items():
        found = subprocess.run(
            ["uv", asked, "dir"], capture_output=True, text=True, check=True, timeout=60
        )
        monkeypatch.setenv(name, found.stdout.strip())
    place = tmp_path.resolve() / "home"
    place.mkdir()
    monkeypatch.setenv("HOME", str(place))
    return place


def ask(home: Path, argv: list[str]) -> str:
    where = home / "Projects/work/export"
    probe = (
        "import subprocess\nprint('started', flush=True)\n"
        f"done = subprocess.run({argv!r}, capture_output=True, text=True, timeout=60)\n"
        "print(f'exit={done.returncode}', done.stdout, done.stderr)\n"
    )
    write(where, "probe.py", probe)
    command = f"{Path(sys.executable).resolve()} -B probe.py"
    status, output = cheap.run_red(
        where, [], {}, command, [home / "absent"], cheap.read_run_places()
    )
    assert status == 0 and "started" in output and "exit=" in output, output
    return output


def run_board(script: Path, *words: str) -> str:
    done = subprocess.run(
        [OSASCRIPT, "-l", "JavaScript", str(script), *words],
        capture_output=True, text=True, check=True, timeout=60,
    )  # fmt: skip
    return done.stdout.strip()


def test_a_pasteboard_gives_nothing_behind_the_fence(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    board, text = f"kgme-test-{uuid.uuid4()}", f"known {uuid.uuid4()}"
    script = home / "Projects/work/export/board.js"
    write(script.parent, script.name, BOARD)
    read = [OSASCRIPT, "-l", "JavaScript", str(script), "read", board]
    try:
        assert run_board(script, "write", board, text) == "true"
        assert text not in ask(home, read)
        monkeypatch.setattr(cheap, "OTHER_PROGRAMS", "")
        assert text in ask(home, read), "without the three rules the text is read"
    finally:
        run_board(script, "release", board)


def test_an_application_is_not_found_behind_the_fence(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    find = ["/usr/bin/open", "-Ra", "Calculator"]
    assert "exit=0" not in ask(home, find)
    monkeypatch.setattr(cheap, "OTHER_PROGRAMS", "")
    assert "exit=0" in ask(home, find), "without the three rules it is found"


def test_another_application_does_not_answer_behind_the_fence(home: Path) -> None:
    script = 'tell application "Finder" to count windows'
    assert "exit=0" not in ask(home, [OSASCRIPT, "-e", script])


def test_the_real_form_runs_in_an_export_under_the_closed_home(home: Path) -> None:
    settings = {"paths": {"work_dir": str(home / "Projects/work")}}
    export, _ = cheap.write_export(paths.root(), settings, "real-form")
    write(export, "tests/test_small_green.py", SMALL.format(2))
    write(export, "tests/test_small_red.py", SMALL.format(3))
    opened = cheap.read_run_places()

    def run(name: str) -> tuple[int, str]:
        command = f"uv run --frozen pytest -q tests/{name}.py"
        return cheap.run_red(export, [], settings, command, [home / "absent"], opened)

    status, output = run("test_small_green")
    assert status == 0 and "1 passed" in output, output
    status, output = run("test_small_red")
    assert status == 1 and "1 failed" in output and "assert (1 + 1) == 3" in output, output


def seen_by_a_run(
    where: Path, monkeypatch: pytest.MonkeyPatch, opened: tuple[Path, ...]
) -> tuple[str, dict[str, str]]:
    seen: list[tuple[str, dict[str, str]]] = []

    def run(argv, **more):
        seen.append((argv[2], more["env"]))
        return subprocess.CompletedProcess(argv, 0, "", "")

    with monkeypatch.context() as patched:
        patched.setattr(cheap.subprocess, "run", run)
        assert cheap.run_red(where, [], {}, "true", [], opened) == (0, "")
    return seen[0]


def test_only_named_variables_reach_the_fenced_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    passed = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "LC_TIME", "TMPDIR", "TZ"}
    for name in [n for n in os.environ if n.startswith("LC_")]:
        monkeypatch.delenv(name)
    for name in passed - {"PATH", "HOME"}:
        monkeypatch.setenv(name, "x")
    left_out = {"FMP_KEY", "DATABASE_URL", "KGME_SESSION", "MY_PATH", "PATH_KEY", "UV_INDEX"}
    for name in left_out:
        monkeypatch.setenv(name, "x")
    _, env = seen_by_a_run(tmp_path, monkeypatch, (Path("/opt/uv"),))
    own = {"GIT_CONFIG_GLOBAL", "UV_NO_CONFIG", "UV_NO_SYNC", "UV_CACHE_DIR"}
    assert set(env) == passed | own
    _, env = seen_by_a_run(tmp_path, monkeypatch, ())
    assert left_out <= set(env), "the other routes stay as they were"


def test_only_the_fenced_profile_closes_other_programs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    profile, _ = seen_by_a_run(tmp_path, monkeypatch, (Path("/opt/uv"),))
    allowed = profile.index("(allow default)")
    assert all(profile.index(rule) > allowed for rule in RULES)
    assert not any(f"(allow {word}" in profile for word in ("mach", "appleevent", "lsopen"))
    profile, _ = seen_by_a_run(tmp_path, monkeypatch, ())
    assert not any(rule in profile for rule in RULES)
