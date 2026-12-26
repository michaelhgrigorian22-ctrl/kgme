import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from kgme import cli, cli_parser, commands

REPO = Path(__file__).resolve().parents[1]
GIT = ("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
       "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false")  # fmt: skip

LISTED = """def add_parser(subcommands):
    parser = subcommands.add_parser("{name}", help="says {name}")
    parser.add_argument("word")


def run(args):
    print("{name} ran on", args.word)
    return {code}
"""

DIRECT = """import argparse

EPILOG = "kgme {name} WORD says {name}"


def build_parser():
    parser = argparse.ArgumentParser(prog="kgme {name}")
    parser.add_argument("word")
    return parser


def run(argv):
    print("{name} ran on", build_parser().parse_args(argv).word)
    return {code}
"""

Add = Callable[[str, str], None]


def git(folder: Path, *words: str) -> None:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env |= {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    subprocess.run([*GIT, *words], cwd=folder, check=True, capture_output=True, env=env)


def forget(folder: Path) -> None:
    for path in folder.glob("*.py"):
        sys.modules.pop(f"{commands.__name__}.{path.stem}", None)
        vars(commands).pop(path.stem, None)


@pytest.fixture
def extra(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    folder = tmp_path / "extra"
    folder.mkdir()
    monkeypatch.setattr(commands, "__path__", [*commands.__path__, str(folder)])
    yield folder
    forget(folder)


@pytest.fixture
def add(extra: Path) -> Add:
    def write(name: str, text: str) -> None:
        (extra / f"{name}.py").write_text(text)

    return write


def read_help(capsys: pytest.CaptureFixture) -> str:
    with pytest.MonkeyPatch.context() as wide, pytest.raises(SystemExit) as stopped:
        wide.setenv("COLUMNS", "100000")
        cli.main(["--help"])
    assert stopped.value.code == 0
    return " ".join(capsys.readouterr().out.split())


@pytest.mark.blocking
@pytest.mark.parametrize("order", [("one", "two"), ("two", "one")])
def test_two_branches_that_each_add_a_command_merge_in_either_order(
    extra: Path, capsys: pytest.CaptureFixture, order: tuple[str, str]
) -> None:
    git(extra, "init", "-q", "-b", "main")
    git(extra, "commit", "-q", "--allow-empty", "-m", "base")
    texts = {
        "one": ("zz_one.py", LISTED.format(name="zz-one", code=5)),
        "two": ("zz_two.py", DIRECT.format(name="zz-two", code=6)),
    }
    for branch, (name, text) in texts.items():
        git(extra, "checkout", "-q", "-b", branch, "main")
        (extra / name).write_text(text)
        git(extra, "add", "--", name)
        git(extra, "commit", "-q", "-m", branch)
    git(extra, "checkout", "-q", "main")
    for branch in order:
        git(extra, "merge", "-q", "--no-ff", "-m", f"merge {branch}", branch)

    assert cli.main(["zz-one", "a"]) == 5
    assert capsys.readouterr().out == "zz-one ran on a\n"
    assert cli.main(["zz-two", "b"]) == 6
    assert capsys.readouterr().out == "zz-two ran on b\n"
    shown = read_help(capsys)
    assert "zz-one says zz-one" in shown
    assert "kgme zz-two WORD says zz-two" in shown
    assert "lint validate every note" in shown


@pytest.mark.blocking
def test_a_direct_command_without_an_epilog_still_shows_in_the_help(
    add: Add, capsys: pytest.CaptureFixture
) -> None:
    text = DIRECT.format(name="zz-quiet", code=0)
    add("zz_quiet", "\n".join(x for x in text.splitlines() if not x.startswith("EPILOG")))
    assert "kgme zz-quiet" in read_help(capsys)


@pytest.mark.blocking
def test_a_hyphenated_name_is_whole_in_the_help_whatever_comes_before_it(
    add: Add, capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("COLUMNS", "80")
    add("zz_before", DIRECT.format(name="zz-before", code=0))
    add("zz_quiet", DIRECT.format(name="zz-quiet", code=0))
    before = commands.read_module("zz_before")
    for length in range(1, 79):
        monkeypatch.setattr(before, "EPILOG", "x" * length)
        shown = read_help(capsys)
        assert f"{'x' * length}; kgme zz-quiet WORD says zz-quiet" in shown
    assert os.environ["COLUMNS"] == "80"


BROKEN = {
    "import": "import no_such_module_anywhere\n",
    "syntax": "def run(:\n",
    "exit": "raise SystemExit(9)\n",
    "no run": "def add_parser(subcommands):\n    subcommands.add_parser('zz-bad')\n",
    "no parser": "def run(args):\n    return 0\n",
    "half": LISTED.format(name="zz-bad", code=0).replace(
        'parser.add_argument("word")', 'raise ValueError("half way")'
    ),
    "another's name": LISTED.format(name="lint", code=0),
    "order": "ORDER = 'first'\n" + LISTED.format(name="zz-bad", code=0),
}


@pytest.mark.blocking
@pytest.mark.parametrize("fault", BROKEN)
def test_a_broken_module_breaks_only_its_own_command(
    add: Add, capsys: pytest.CaptureFixture, fault: str
) -> None:
    add("zz_bad", BROKEN[fault])
    add("zz_good", LISTED.format(name="zz-good", code=5))

    assert cli.main(["zz-good", "a"]) == 5
    said = capsys.readouterr()
    assert said.out == "zz-good ran on a\n"
    assert len([x for x in said.err.splitlines() if x.startswith("kgme zz-bad: ")]) == 1
    assert cli.build_parser().parse_args(["lint", "--all"]).command == "lint"
    capsys.readouterr()

    assert cli.main(["zz-bad", "a"]) == 2
    assert capsys.readouterr().err.startswith("kgme zz-bad: ")


@pytest.mark.blocking
def test_a_direct_command_runs_beside_a_broken_module_and_says_nothing_of_it(
    add: Add, capsys: pytest.CaptureFixture
) -> None:
    add("zz_bad", BROKEN["import"])
    add("zz_direct", DIRECT.format(name="zz-direct", code=6))
    assert cli.main(["zz-direct", "a"]) == 6
    assert capsys.readouterr().err == ""


@pytest.mark.blocking
def test_a_two_word_command_goes_before_the_one_word_command(
    add: Add, capsys: pytest.CaptureFixture
) -> None:
    add("zz_pair", DIRECT.format(name="zz-pair", code=1))
    add("zz_pair__undo", DIRECT.format(name="zz-pair undo", code=2))
    assert cli.main(["zz-pair", "undo", "x"]) == 2
    assert capsys.readouterr().out == "zz-pair undo ran on x\n"
    assert cli.main(["zz-pair", "x"]) == 1


@pytest.mark.blocking
@pytest.mark.parametrize(
    "argv", [["hook_errors"], ["hook", "errors"], ["land undo"], ["land__undo"], ["__init__"], []]
)
def test_only_the_spoken_name_reaches_a_command(
    argv: list[str], capsys: pytest.CaptureFixture
) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(argv)
    assert stopped.value.code == 2
    assert "usage: kgme " in capsys.readouterr().err


@pytest.mark.blocking
def test_every_command_kept_its_place_and_its_kind() -> None:
    parser = cli_parser.build_parser()
    assert list(parser._subparsers._group_actions[0].choices)[:18] == [
        "brief", "capture", "daily", "session", "atlas", "merge", "approve", "clean", "lint",
        "review", "loop", "workspace", "crew", "skills", "agent", "cockpit", "ledger", "sync",
    ]  # fmt: skip
    assert parser.epilog.startswith(
        "also: kgme fence status|install|upgrade-wrapper (HANDOFF-0079); "
        "kgme yes ACT ID --words QUOTE; kgme land undo HANDOFF-NNNN (HANDOFF-0144); "
        "kgme commit --check|-m MESSAGE PATH... (HANDOFF-0102); "
        "kgme status [--write] [--base DIR] (HANDOFF-0121); "
        "kgme hook-errors [--since INSTANT] [--base DIR] (HANDOFF-0126)"
    )
    for words in (["fence"], ["yes"], ["land", "undo"], ["commit"], ["status"], ["land"],
                  ["picker"], ["hook-errors"], ["handoff"]):  # fmt: skip
        name, rest = commands.read_command([*words, "--x"])
        assert rest == ["--x"]
        assert hasattr(commands.read_module(name), "build_parser"), words


@pytest.mark.blocking
@pytest.mark.parametrize("words", [["commit"], ["hook-errors"], ["land", "undo"], ["fence"]])
def test_a_direct_command_loads_no_other_command(words: list[str]) -> None:
    code = (
        "import sys\nfrom kgme import cli\n"
        "try:\n    cli.main(sys.argv[1:])\nexcept SystemExit:\n    pass\n"
        "print(*sorted(m for m in sys.modules if m.startswith('kgme.commands.')))\n"
        "print(*sorted(m for m in sys.modules if m in ('kgme.crew_io', 'kgme.loop')))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, *words, "--help"],
        cwd=REPO, capture_output=True, text=True, check=True,
    )  # fmt: skip
    loaded = "__".join(w.replace("-", "_") for w in words)
    assert done.stdout.splitlines()[-2:] == [f"kgme.commands.{loaded}", ""]
