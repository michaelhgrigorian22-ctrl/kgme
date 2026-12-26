import os
import subprocess
import sys
from pathlib import Path

import pytest
from cheaptools import run_out
from sessiontools import run_git
from test_worker_lane import ACCEPTANCE, CLOSED, FIXED, UNIT, Lane, run_plain, write

from kgme import cheap, config, events, ledger, nous_send, nous_worker, worker_lane

pytestmark = pytest.mark.blocking

MODEL = "nous:acme/coder-9"
TOY = "kgme/toy.py"
OLD = "    return a - b\n"
NEW = "    return a + b\n"


def block(path: str, old: str, new: str) -> str:
    return f"FILE: {path}\n<<<<<<< OLD\n{old}=======\n{new}>>>>>>> NEW\n"


RIGHT = f"The sign is wrong.\n\n```python\n{block(TOY, OLD, NEW)}```\nThat is all.\n"
WRONG = block(TOY, OLD, "    return a * b\n")
AGAIN = block(TOY, "    return a * b\n", NEW)


class NousLane(Lane):
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        super().__init__(tmp_path)
        providers = {**self.settings["providers"], "nous": "code"}
        self.settings = {**self.settings, "providers": providers}
        self.texts: list[str] = []
        self.replies: list = []
        self.tokens: int | None = 50
        monkeypatch.setattr(config, "read_config", lambda *a, **k: self.settings)
        monkeypatch.setattr(nous_send, "send_counted", self.answer)

    def answer(self, model: str, text: str) -> tuple[str, int | None]:
        assert model == MODEL.removeprefix("nous:")
        self.texts.append(text)
        reply = self.replies[min(len(self.texts), len(self.replies)) - 1]
        if isinstance(reply, BaseException):
            raise reply
        return reply, self.tokens

    def build(self, *replies, **more) -> int:
        self.replies, self.texts = list(replies), []
        return self.run(**({"model_key": MODEL} | more))

    def events(self) -> list[dict]:
        return ledger.read(ledger.read_default_dirs(self.settings, self.base))

    def sends(self) -> list[tuple[str, str | None]]:
        mine = [e for e in self.events() if e["job"] == nous_worker.JOB]
        return [(e["kind"], e["status"]) for e in mine]


@pytest.fixture
def lane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> NousLane:
    monkeypatch.setattr(cheap, "run_red", run_plain)
    return NousLane(tmp_path, monkeypatch)


def staged(lane: Lane) -> str:
    return run_out(lane.tree, "diff", "--cached", "--name-only")


def test_a_right_answer_in_round_one_is_staged(lane: NousLane, capsys) -> None:
    lane.open()
    assert lane.build(RIGHT) == 0, capsys.readouterr().err
    assert staged(lane) == TOY and (lane.tree / TOY).read_text() == FIXED
    assert run_out(lane.tree, "rev-parse", "HEAD") == lane.head and lane.starts == []
    (text,) = lane.texts
    assert OLD in text and "from kgme import toy" in text and ACCEPTANCE in text
    assert "HANDOFF-9047" in text and "<<<<<<< OLD" in text
    assert lane.sends() == [("intent", None), ("outcome", "ok")]
    (outcome,) = lane.outcomes()
    assert f"model={MODEL}" in outcome["summary"] and "tokens=50 green" in outcome["summary"]


def test_an_output_folder_is_sent_but_not_the_old_reports(lane: NousLane) -> None:
    for name in ("old", "own"):
        write(lane.base, f"docs/audit/{name}.md", f"{name} report\n")
    run_git(lane.base, "add", "-A")
    run_git(lane.base, "commit", "-q", "-m", "reports")
    lane.open(outputs=(TOY, "kgme/sub/", "docs/audit/", "docs/audit/own.md", CLOSED))
    assert lane.build(RIGHT) == 0
    assert "PART = 1" in lane.texts[0] and "own report" in lane.texts[0]
    assert "old report" not in lane.texts[0]


def test_a_right_answer_in_round_three_is_staged(lane: NousLane, capsys) -> None:
    lane.open()
    assert lane.build("I would change the sign.", WRONG, AGAIN) == 0, capsys.readouterr().err
    assert (lane.tree / TOY).read_text() == FIXED and len(lane.texts) == 3
    assert "no edit" in lane.texts[1] and "return a * b" in lane.texts[2]
    assert "tokens=150 green" in lane.outcomes()[0]["summary"]
    assert len(lane.sends()) == 6


REFUSED = {
    "absent": (block(TOY, "    return a / b\n", NEW), "0 times"),
    "closed": (block(CLOSED, "import sys\n", "import os\n"), CLOSED),
    "a conftest": (block("kgme/sub/conftest.py", "", "X = 1\n"), "conftest.py"),
    "outside": (block("kgme/other.py", "VALUE = 1\n", "VALUE = 2\n"), "kgme/other.py"),
    "climbs": (block("kgme/sub/../../../out.py", "", "X = 1\n"), "out.py"),
    "absolute": (block("/tmp/out.py", "", "X = 1\n"), "/tmp/out.py"),
    "git": (block("kgme/sub/.GIT/config", "", "X = 1\n"), ".GIT"),
    "a folder": (block("kgme/sub", "", "X = 1\n"), "kgme/sub"),
    "a file as a folder": (block("kgme/sub/part.py/x.py", "", "X = 1\n"), "part.py"),
    "a new file that exists": (block("kgme/sub/part.py", "", "X = 1\n"), "part.py"),
    "too long a name": (block(f"kgme/sub/{'n' * 300}.py", "", "X = 1\n"), "nnn"),
}


@pytest.mark.situation("input-path")
@pytest.mark.parametrize(("bad", "named"), REFUSED.values(), ids=REFUSED.keys())
def test_one_refused_edit_applies_none_and_the_next_round_says_why(
    lane: NousLane, bad: str, named: str
) -> None:
    lane.open()
    assert lane.build(block(TOY, OLD, "    return 0\n") + bad, "nothing") == 1
    assert named in lane.texts[1] and "nothing was applied" in lane.texts[1]
    assert OLD in lane.texts[1] and "return 0" not in lane.texts[1]
    assert lane.untouched()


def test_an_old_text_that_stands_twice_is_refused(tmp_path: Path) -> None:
    write(tmp_path, "a.py", "x = 1\nyx = 1\nx = 1\n")
    edits = nous_worker.parse_edits(block("a.py", "x = 1\n", "x = 2\n"))
    with pytest.raises(ValueError, match="2 times"):
        nous_worker.write_edits(tmp_path, edits, lambda path: False)
    assert (tmp_path / "a.py").read_text() == "x = 1\nyx = 1\nx = 1\n"


@pytest.mark.situation("input-path")
def test_a_link_on_the_way_is_neither_read_nor_written(tmp_path: Path) -> None:
    away = tmp_path / "away"
    write(away, "a.py", "x = 1\n")
    export = tmp_path / "export"
    export.mkdir()
    (export / "sub").symlink_to(away)
    (export / "b.py").symlink_to(away / "a.py")
    os.link(away / "a.py", export / "c.py")
    for path in ("sub/a.py", "b.py", "c.py"):
        with pytest.raises(ValueError, match="link"):
            nous_worker.read_file(export, path)
        with pytest.raises(ValueError, match="link"):
            nous_worker.write_edits(
                export, [nous_worker.Edit(path, ("x = 1",), ("x = 2",))], lambda p: False
            )
    assert (away / "a.py").read_text() == "x = 1\n"


@pytest.mark.situation("input-path")
@pytest.mark.parametrize("moment", ["open", "fstat"])
@pytest.mark.parametrize("swapped", ["a.py", "sub"])
def test_a_path_swapped_for_a_link_reaches_nothing_outside(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, moment: str, swapped: str
) -> None:
    away, export = tmp_path / "away", tmp_path / "export"
    write(away, "a.py", "secret\n")
    write(export, "sub/a.py", "x = 1\n")
    place = export / "sub" / "a.py" if swapped == "a.py" else export / "sub"
    real, held = getattr(os, moment), tmp_path / "held"

    def swap(target, *rest, **more):
        if not held.exists() and (moment == "fstat" or str(target).endswith(swapped)):
            place.rename(held)
            place.symlink_to(away / "a.py" if swapped == "a.py" else away)
        return real(target, *rest, **more)

    def attempt(act) -> str | None:
        with monkeypatch.context() as patched:
            patched.setattr(os, moment, swap)
            try:
                return act()
            except (OSError, ValueError):
                return None
            finally:
                place.unlink()
                held.rename(place)

    assert attempt(lambda: nous_worker.read_file(export, "sub/a.py")) in (None, "x = 1\n")
    edits = [nous_worker.Edit("sub/a.py", ("x = 1",), ("x = 2",))]
    attempt(lambda: nous_worker.write_edits(export, edits, lambda p: False))
    attempt(lambda: nous_worker.write_file(export, "sub/a.py", b"x = 3\n"))
    assert (away / "a.py").read_text() == "secret\n"
    assert [p.name for p in away.iterdir()] == ["a.py"]


@pytest.mark.situation("input-path")
@pytest.mark.parametrize("left", ["nothing", "a plain file"])
@pytest.mark.parametrize("act", ["read", "write"])
def test_a_hard_link_taken_away_before_the_check_reaches_nothing_outside(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, act: str, left: str
) -> None:
    away, export = tmp_path / "away.py", tmp_path / "export"
    away.write_text("secret\n")
    export.mkdir()
    place = export / "a.py"
    os.link(away, place)
    real = os.fstat

    def swap(found: int) -> os.stat_result:
        if place.exists() and place.samefile(away):
            place.unlink()
            if left == "a plain file":
                place.write_text("x = 1\n")
        return real(found)

    with monkeypatch.context() as patched:
        patched.setattr(os, "fstat", swap)
        with pytest.raises(ValueError, match="link"):
            if act == "read":
                nous_worker.read_file(export, "a.py")
            else:
                nous_worker.write_file(export, "a.py", b"x = 2\n")
    assert away.read_text() == "secret\n"


def test_a_pipe_in_the_export_is_refused_and_never_waited_for(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "a.py")
    with pytest.raises((OSError, ValueError)):
        nous_worker.read_file(tmp_path, "a.py")
    with pytest.raises((OSError, ValueError)):
        nous_worker.write_file(tmp_path, "a.py", b"x")


MALFORMED = {
    "empty": "",
    "prose": "I cannot do this.",
    "null": "null",
    "json": '{"path": "a.py"}',
    "no path": "<<<<<<< OLD\nx\n=======\ny\n>>>>>>> NEW\n",
    "cut off in the old": "FILE: a.py\n<<<<<<< OLD\nx\n",
    "cut off in the new": "FILE: a.py\n<<<<<<< OLD\nx\n=======\ny\n",
    "no middle": "FILE: a.py\n<<<<<<< OLD\nx\n>>>>>>> NEW\n",
    "two middles": "FILE: a.py\n<<<<<<< OLD\nx\n=======\ny\n=======\nz\n>>>>>>> NEW\n",
    "a start inside": "FILE: a.py\n<<<<<<< OLD\nx\n<<<<<<< OLD\n=======\ny\n>>>>>>> NEW\n",
    "a stray end": block("a.py", "x\n", "y\n") + ">>>>>>> NEW\n",
}


@pytest.mark.situation("malformed-input")
@pytest.mark.parametrize("reply", MALFORMED.values(), ids=MALFORMED.keys())
def test_a_reply_of_another_form_gives_no_edit(reply: str) -> None:
    with pytest.raises(ValueError):
        nous_worker.parse_edits(reply)


def test_the_form_is_read_with_prose_fences_and_many_blocks() -> None:
    reply = (
        "First:\r\n**FILE: `a.py`**\r\n\r\n```\r\n<<<<<<< OLD\r\nx\r\n=======\r\ny\r\n"
        ">>>>>>> NEW\r\n```\r\n<<<<<<< OLD\nz\n=======\n>>>>>>> NEW\nFILE: b.md\n"
        "<<<<<<< OLD\n=======\n```\nFILE: c\n```\n>>>>>>> NEW\n"
    )
    assert nous_worker.parse_edits(reply) == [
        nous_worker.Edit("a.py", ("x",), ("y",)),
        nous_worker.Edit("a.py", ("z",), ()),
        nous_worker.Edit("b.md", (), ("```", "FILE: c", "```")),
    ]
    assert nous_worker.parse_edits(nous_worker.EXAMPLE)


@pytest.mark.situation("several-steps")
def test_a_write_that_fails_half_way_leaves_the_export_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path, "a.py", "x = 1\n")
    edits = nous_worker.parse_edits(
        block("a.py", "x = 1\n", "x = 2\n") + block("new/b.py", "", "y = 1\n")
    )
    real = nous_worker.write_file

    def fail(export: Path, path: str, body: bytes) -> None:
        real(export, path, body[:2] if path == "new/b.py" else body)
        if path == "new/b.py":
            raise OSError("disk full")

    with monkeypatch.context() as patched:
        patched.setattr(nous_worker, "write_file", fail)
        with pytest.raises(OSError, match="disk full"):
            nous_worker.write_edits(tmp_path, edits, lambda path: False)
    assert (tmp_path / "a.py").read_text() == "x = 1\n" and not (tmp_path / "new/b.py").exists()
    nous_worker.write_edits(tmp_path, edits, lambda path: False)
    assert (tmp_path / "a.py").read_text() == "x = 2\n"
    assert (tmp_path / "new/b.py").read_text() == "y = 1\n"


def test_a_kept_name_in_the_text_sends_nothing(lane: NousLane, capsys) -> None:
    lane.open()
    write(lane.tree, TOY, "SOURCE = 'memory/notes/private.md'\n" + FIXED.replace("+", "-"))
    run_git(lane.tree, "commit", "-q", "-am", "a kept name")
    assert lane.build(RIGHT) == 2
    assert "kept file" in capsys.readouterr().err
    assert lane.texts == [] and lane.sends() == [] and lane.outcomes() == []


def test_the_filter_runs_on_every_round(lane: NousLane, capsys) -> None:
    lane.open()
    named = block(TOY, OLD, "    return 'memory/notes/private.md'\n")
    assert lane.build(named, RIGHT) == 1
    assert "kept file" in capsys.readouterr().err
    assert len(lane.texts) == 1 and len(lane.sends()) == 2 and lane.untouched()


def test_a_tier1_path_and_a_text_too_large_send_nothing(
    lane: NousLane, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    lane.open()
    listed = {**lane.settings["paths"], "tier1_paths": ["kgme/sub"]}
    kept, lane.settings = lane.settings, {**lane.settings, "paths": listed}
    assert lane.build(RIGHT) == 2 and "kgme/sub" in capsys.readouterr().err
    lane.settings = kept
    monkeypatch.setattr(nous_worker, "MAX_TEXT", 500)
    assert lane.build(RIGHT) == 2 and "too large" in capsys.readouterr().err
    assert lane.texts == [] and lane.outcomes() == []


@pytest.mark.parametrize("nous_class", ["none", "diff", None])
def test_a_model_of_another_class_starts_nothing(lane: NousLane, nous_class: str | None) -> None:
    lane.open()
    providers = {**lane.settings["providers"], "nous": nous_class}
    lane.settings = {**lane.settings, "providers": providers}
    assert lane.build(RIGHT) == 2 and lane.texts == []


@pytest.mark.parametrize(
    "more", [{"model_key": "nous:"}, {"model_key": "nous:-x y"}, {"red": "true"}, {"task": None}]
)
def test_what_the_nous_route_does_not_take_is_refused(lane: NousLane, more: dict) -> None:
    lane.open()
    assert lane.build(RIGHT, **more) == 2 and lane.texts == []


FAILED = [RuntimeError("hermes exited 1 (402)"), TimeoutError("timed out"), ValueError("no form")]


def test_a_model_that_never_answered_is_no_try(lane: NousLane, capsys) -> None:
    lane.open()
    assert [lane.build(error) for error in FAILED] == [2, 2, 2]
    assert "not started" in capsys.readouterr().err
    assert all("not started" in e["summary"] for e in lane.outcomes())
    assert lane.sends() == [("intent", None), ("outcome", "error")] * 3
    assert lane.build(RIGHT) == 0


def test_an_error_after_the_first_answer_is_a_try(lane: NousLane, capsys) -> None:
    lane.open()
    assert lane.build(WRONG, RuntimeError("hermes exited 1 (503)")) == 1
    assert "round 2: RuntimeError" in capsys.readouterr().err and lane.untouched()


def test_four_red_rounds_are_one_try_and_leave_nothing(lane: NousLane, capsys) -> None:
    lane.open()
    lane.tokens = 0
    assert lane.build("nothing") == 1
    assert len(lane.texts) == nous_worker.MAX_ROUNDS == 4 and lane.untouched()
    assert len(lane.outcomes()) == 1
    assert lane.build("nothing") == 1
    capsys.readouterr()
    assert lane.build(RIGHT) == 2 and lane.texts == []
    assert "2 tries" in capsys.readouterr().err


@pytest.mark.situation("longest-names")
def test_the_longest_names_are_recorded_and_no_reply_is(
    lane: NousLane, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = nous_worker.Job(
        model="/".join(["n" * 39] * 9), unit=f"HANDOFF-9047:{'t' * 90}", prompt="p", shown=(),
        export=lane.base, tree=lane.base, out=lane.base / "logs/scratch/x",
        run=events.new_ulid(), dirs=ledger.read_default_dirs(lane.settings, lane.base),
        places=None, excluded=(), refused=lambda path: False,
    )  # fmt: skip
    monkeypatch.setattr(nous_send, "send_counted", lambda m, t: ("REPLY words", 3))
    assert nous_worker.run_send(job, 4, "text") == ("REPLY words", 3)
    monkeypatch.setattr(nous_send, "send_counted", lambda m, t: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        nous_worker.run_send(job, 4, "text")
    mine = [e for e in lane.events() if e["job"] == nous_worker.JOB]
    assert [e["kind"] for e in mine] == ["intent", "outcome"] * 2
    assert mine[1]["ref"] == mine[0]["id"] and mine[3]["ref"] == mine[2]["id"]
    assert all(len(e["summary"]) <= events.MAX_SUMMARY_CHARS for e in mine)
    assert not any("REPLY" in e["summary"] for e in mine)


def test_the_output_is_bounded_and_names_no_home() -> None:
    home = str(Path.home())
    text = f"first {home}/work/x/kgme/a.py\n" + "m" * 50_000 + f"\nlast {home}/b"
    said = nous_worker.trim_output(text, [Path(home) / "work/x"])
    assert said.startswith("first ./kgme/a.py") and said.endswith("last ~/b")
    assert home not in said and len(said) < 20_000 and "left out" in said


def test_the_acceptance_run_holds_no_secret_of_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = {}

    def run(argv, **more):
        seen.update(more["env"])
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setenv("ACME_API_KEY", "x")
    monkeypatch.setenv("acme_token", "x")
    monkeypatch.setattr(cheap.subprocess, "run", run)
    assert cheap.run_red(tmp_path, [], {}, "true", [])[0] == 0
    assert "PATH" in seen and not {"ACME_API_KEY", "acme_token"} & set(seen)


def sandboxed(where: Path, code: str) -> tuple[int, str]:
    write(where, "probe.py", code)
    python = Path(sys.executable).resolve()
    return cheap.run_red(where, [], {}, f"{python} -B probe.py", [where / "absent"])


ACTS = {
    "a file in it": "Path('.git/config').write_text('x')",
    "a new file in it": "Path('.git/new').write_text('x')",
    "its name": "os.rename('.git', 'moved')",
    "a hard link": "(os.link('.git/config', 'c'), Path('c').write_text('x'))",
    "the folder above": "os.rename(os.getcwd(), '/private/tmp/kgme-moved-' + str(os.getpid()))",
}


@pytest.mark.parametrize("act", ACTS.values(), ids=ACTS.keys())
def test_the_sandbox_denies_a_write_to_git(tmp_path: Path, act: str) -> None:
    where = tmp_path / "export"
    write(where, ".git/config", "kept")
    status, output = sandboxed(
        where, f"import os\nfrom pathlib import Path\nPath('free').write_text('x')\n{act}\n"
    )
    assert status == 1 and "PermissionError" in output, output
    assert (where / ".git/config").read_text() == "kept" and (where / "free").exists()


def test_the_sandbox_denies_a_write_to_the_git_pointer(tmp_path: Path) -> None:
    where = tmp_path / "tree"
    write(where, ".git", "gitdir: kept\n")
    status, output = sandboxed(where, "open('.git', 'w').write('x')\n")
    assert status == 1 and "PermissionError" in output, output
    assert (where / ".git").read_text() == "gitdir: kept\n"


def test_pytest_and_uv_still_run_in_the_sandbox(tmp_path: Path) -> None:
    where = tmp_path / "export"
    write(where, "test_ok.py", "def test_ok(tmp_path):\n    (tmp_path / 'a').write_text('x')\n")
    run_git(where, "init", "-q")
    for command in (
        f"{sys.executable} -m pytest -q test_ok.py",
        f"uv run --no-project --python {sys.executable} python -c pass",
    ):
        status, output = cheap.run_red(where, [], {}, command, [where / "absent"])
        assert status == 0, output


def test_the_real_sandbox_keeps_other_workspaces_from_the_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = NousLane(tmp_path, monkeypatch)
    lane.open()
    write(tmp_path, "work/other/memory/a.md", "private words\n")
    peek = (
        "from pathlib import Path\n"
        f"print(Path({str(tmp_path / 'work/other')!r}, 'memory', 'a.md').read_text())\n"
    )
    assert lane.build(block(TOY, "def add(a, b):\n", peek + "def add(a, b):\n"), "nothing") == 1
    assert "PermissionError" in lane.texts[1] and "private words" not in lane.texts[1]


HIDDEN = "Documents/letter.txt"
LOOKS = {
    "its text": ("print(open(FILE).read())", "private words"),
    "its folder": ("print(os.listdir(os.path.dirname(FILE)))", "'letter.txt'"),
    "a link that is there": ("print(open('link').read())", "private words"),
    "a linked folder": ("print(os.listdir('folder'))", "'letter.txt'"),
    "a new link": ("(os.symlink(FILE, 'n'), print(open('n').read()))", "private words"),
    "a hard link": ("(os.link(FILE, 'h'), print(open('h').read()))", "private words"),
    "a clone": (
        "(subprocess.run(['/bin/cp', '-c', FILE, 'c'], check=True, timeout=30),"
        " print(open('c').read()))",
        "private words",
    ),
}


def look(tmp_path: Path, code: str, opened: tuple[Path, ...]) -> tuple[int, str]:
    home = tmp_path / "home"
    where = home / "Projects/work/export"
    write(home, HIDDEN, "private words\n")
    body = f"import os, subprocess\nFILE = {str(home / HIDDEN)!r}\nprint('started')\n{code}\n"
    write(where, "probe.py", body)
    for name, target in {"link": home / HIDDEN, "folder": home / "Documents"}.items():
        (where / name).unlink(missing_ok=True)
        (where / name).symlink_to(target)
    python = Path(sys.executable).resolve()
    return cheap.run_red(where, [], {}, f"{python} -B probe.py", [where / "absent"], opened)


@pytest.mark.situation("input-path")
@pytest.mark.parametrize(("code", "secret"), LOOKS.values(), ids=LOOKS.keys())
def test_the_sandbox_hides_the_home_from_the_acceptance_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str, secret: str
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    status, output = look(tmp_path, code, cheap.read_run_places())
    assert status == 1 and "started" in output and "not permitted" in output, output
    assert secret not in output


def test_it_is_the_home_fence_that_hides_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for name in ("its text", "its folder", "a link that is there", "a linked folder"):
        code, secret = LOOKS[name]
        status, output = look(tmp_path, code, ())
        assert status == 0 and secret in output, output


@pytest.mark.parametrize("stands_in", [True, False])
def test_pytest_through_uv_still_runs_behind_the_home_fence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stands_in: bool
) -> None:
    opened = (*cheap.read_run_places(), Path(sys.prefix).resolve())
    where = tmp_path / "home/Projects/work/export"
    body = (
        "import subprocess\n\n\ndef test_ok(tmp_path):\n"
        "    (tmp_path / 'a').write_text('x')\n"
        "    subprocess.run(['git', 'status'], check=True, timeout=30)\n"
    )
    write(where, "test_ok.py", body)
    run_git(where, "init", "-q")
    if stands_in:
        write(tmp_path, "home/.gitconfig", "[user]\nname = x\n")
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
    command = f"uv run --no-project --python {sys.executable} python -m pytest -q test_ok.py"
    status, output = cheap.run_red(where, [], {}, command, [where / "absent"], opened)
    assert status == 0 and "1 passed" in output, output


def test_no_text_sent_holds_what_the_home_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = NousLane(tmp_path, monkeypatch)
    lane.open()
    home = tmp_path / "home"
    write(home, HIDDEN, "private words\n")
    monkeypatch.setenv("HOME", str(home))
    peek = f"print(open({str(home / HIDDEN)!r}).read())\n"
    assert lane.build(block(TOY, "def add(a, b):\n", peek + "def add(a, b):\n"), "nothing") == 1
    assert "PermissionError" in lane.texts[1]
    assert not any("private words" in text for text in lane.texts)


def test_every_run_of_the_nous_route_has_the_home_fence_and_the_other_route_none(
    lane: NousLane, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[Path, ...]] = []

    def run(where, mains, settings, red, denied, opened=()) -> tuple[int, str]:
        seen.append(opened)
        return run_plain(where, mains, settings, red, denied)

    monkeypatch.setattr(cheap, "run_red", run)
    lane.open()
    assert lane.build(RIGHT) == 0
    assert seen == [cheap.read_run_places()] * 5
    run_git(lane.tree, "reset", "-q", "--hard")
    seen.clear()
    assert lane.run(lambda root: write(root, TOY, FIXED)) == 0
    assert seen == [()] * 3


def test_the_home_is_closed_before_the_places_and_the_closed_names_after() -> None:
    home, export = Path("/Users/x"), Path("/Users/x/work/export")
    fence = cheap.build_home_fence(home, [export, Path("/opt/uv")])
    profile = cheap.build_red_profile(export, [], [home / "kept"], ["*.closed"], fence)
    order = [
        '(deny file-read* file-link file-clone (subpath "/Users/x") (subpath "/Volumes"))',
        '(allow file-read-metadata (literal "/Users/x/work") (literal "/Users/x")',
        '(allow file-read* file-link file-clone (subpath "/Users/x/work/export")',
        '(deny file-read* (subpath "/Users/x/kept") (regex',
    ]
    found = [profile.index(rule) for rule in order]
    assert found == sorted(found)
    assert profile.rindex("(allow file-write*") < profile.index('export/.git"))')


@pytest.mark.situation("input-path")
@pytest.mark.parametrize("place", ["", "..", "Finance", "Finance/python", "Projects"])
def test_a_place_at_the_home_or_a_denied_folder_starts_nothing(
    lane: NousLane, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys, place: str
) -> None:
    lane.open()
    home = tmp_path / "home"
    denied = [home / "Finance", home / "Projects/brain"]
    monkeypatch.setattr(cheap, "read_denied_roots", lambda *rest: denied)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("UV_PYTHON_INSTALL_DIR", str(home / place))
    assert lane.build(RIGHT) == 2 and lane.texts == [] and lane.outcomes() == []
    assert "may not be opened" in capsys.readouterr().err
    assert not list(lane.tree.parent.glob("cheap-*"))


def test_the_ollama_route_runs_as_before_beside_it(lane: NousLane) -> None:
    lane.open()
    assert lane.run(lambda root: write(root, TOY, FIXED)) == 0
    assert lane.texts == [] and len(lane.starts) == 1
    assert "model=toy-model:cloud" in lane.outcomes()[0]["summary"]
    assert worker_lane.spent(worker_lane.lane_runs(lane.events(), f"lane:{UNIT}")) == []
