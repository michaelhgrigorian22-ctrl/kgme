import subprocess
from pathlib import Path

import pytest
from linttools import note
from test_live_config import LIVE, read_toml

from kgme import cli, config, paths

TREE = Path(__file__).resolve().parent.parent
LAYOUT = '\n[layout]\nhome = ["brain", "work"]\nbrain = [".shown", "docs", "gone", "memory"]\n'
TIMEOUT = 60


def run_git(where: Path, *args: str) -> str:
    identity = ["-c", "user.name=t", "-c", "user.email=t@localhost"]
    done = subprocess.run(
        ["git", *identity, "-c", "core.hooksPath=/dev/null", *args],
        cwd=where,
        capture_output=True,
        text=True,
        check=True,
        timeout=TIMEOUT,
    )
    return done.stdout


def write_file(path: Path, text: str = "x\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def write_main(home: Path, name: str = "brain", layout: str = LAYOUT) -> Path:
    main = home / name
    write_file(main / "memory" / "notes" / "kept.md", note())
    write_file(main / "docs" / "kept.txt")
    write_file(main / ".shown" / "kept.txt")
    write_file(main / ".gitignore", "ignored/\n")
    write_file(main / "kgme.toml", config.config_path().read_text() + layout)
    (home / "work").mkdir()
    run_git(main, "init", "-q")
    run_git(main, "add", "-A")
    run_git(main, "commit", "-q", "-m", "start")
    return main


@pytest.fixture
def home(tmp_path: Path) -> Path:
    where = tmp_path / "home"
    where.mkdir()
    return where


@pytest.fixture
def lint(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture):
    def run(checkout: Path, *args: str) -> tuple[int, list[str]]:
        with monkeypatch.context() as patch:
            patch.setattr(paths, "root", lambda: checkout.resolve())
            patch.setattr(config, "config_path", lambda: checkout / "kgme.toml")
            code = cli.main(["lint", *args])
        lines = capsys.readouterr().out.splitlines()
        return code, [line for line in lines if "layout-folder" in line]

    return run


@pytest.mark.blocking
def test_a_new_folder_in_the_repository_blocks_untracked_and_tracked(home: Path, lint) -> None:
    main = write_main(home)
    assert lint(main) == (0, [])
    write_file(main / "extra" / "new.txt")
    for step in ("untracked", "tracked"):
        if step == "tracked":
            run_git(main, "add", "extra")
        code, found = lint(main)
        assert code == 1 and len(found) == 1, step
        assert found[0].startswith("extra: layout-folder [blocking]")
        for part in ("`extra/`", "move or remove", "[layout]", "Michou's word"):
            assert part in found[0]
    assert (main / "extra" / "new.txt").is_file()


@pytest.mark.blocking
def test_a_tracked_folder_blocks_when_it_is_hidden_ignored_or_off_the_disk(
    home: Path, lint
) -> None:
    main = write_main(home)
    for name in (".secret", "ignored", "away"):
        write_file(main / name / "kept.txt")
    run_git(main, "add", "-f", ".secret", "ignored", "away")
    (main / "away" / "kept.txt").unlink()
    (main / "away").rmdir()
    code, found = lint(main)
    assert code == 1
    assert [line.split(":")[0] for line in found] == [".secret", "away", "ignored"]


@pytest.mark.blocking
def test_an_ignored_folder_and_an_untracked_hidden_one_are_no_finding(home: Path, lint) -> None:
    main = write_main(home)
    write_file(main / "ignored" / "new.txt")
    write_file(main / ".hidden" / "new.txt")
    assert lint(main) == (0, [])


@pytest.mark.blocking
def test_a_third_folder_beside_the_main_checkout_blocks_there_and_not_from_a_workspace(
    home: Path, lint
) -> None:
    main = write_main(home)
    workspace = home / "work" / "task"
    run_git(main, "worktree", "add", "-q", "-b", "task", str(workspace))
    (home / "design").mkdir()
    code, found = lint(main)
    assert code == 1 and len(found) == 1
    assert found[0].startswith("../design: layout-folder [blocking]")
    for part in ("`design/`", "move or remove", "[layout]", "Michou's word"):
        assert part in found[0]
    assert lint(workspace) == (0, [])
    write_file(workspace / "extra" / "new.txt")
    code, found = lint(workspace)
    assert code == 1 and [line.split(":")[0] for line in found] == ["extra"]


@pytest.mark.blocking
def test_beside_it_a_link_to_a_folder_counts_and_a_file_or_a_hidden_folder_does_not(
    home: Path, tmp_path: Path, lint
) -> None:
    main = write_main(home)
    write_file(home / "notes.txt")
    (home / "file-link").symlink_to(home / "notes.txt")
    (home / ".hidden").mkdir()
    assert lint(main) == (0, [])
    (tmp_path / "elsewhere").mkdir()
    (home / "linked").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    code, found = lint(main)
    assert code == 1 and [line.split(":")[0] for line in found] == ["../linked"]


@pytest.mark.blocking
def test_a_listed_folder_that_is_absent_is_no_finding(home: Path, lint) -> None:
    main = write_main(home)
    (home / "work").rmdir()
    assert not (main / "gone").exists()
    assert lint(main) == (0, [])


@pytest.mark.blocking
def test_with_no_layout_there_is_no_finding(home: Path, lint) -> None:
    main = write_main(home, layout="")
    write_file(main / "extra" / "new.txt")
    (home / "design").mkdir()
    assert lint(main) == (0, [])


@pytest.mark.blocking
def test_a_trial_clone_is_not_judged_by_what_sits_beside_it(home: Path, lint) -> None:
    clone = write_main(home, name="trial")
    (home / "design").mkdir()
    assert lint(clone) == (0, [])
    write_file(clone / "extra" / "new.txt")
    assert lint(clone)[0] == 1


@pytest.mark.blocking
def test_a_root_or_the_base_of_a_fixture_is_not_checked(home: Path, tmp_path: Path, lint) -> None:
    main = write_main(home)
    write_file(main / "extra" / "new.txt")
    other = tmp_path / "other"
    other.mkdir()
    fixture = write_main(other)
    write_file(fixture / "extra" / "new.txt")
    assert lint(main)[0] == 1
    assert lint(main, "--root", str(main / "memory")) == (0, [])
    (main / "extra" / "new.txt").unlink()
    (main / "extra").rmdir()
    assert lint(main, "--base", str(fixture)) == (0, [])


@pytest.mark.blocking
def test_the_real_file_lists_every_top_level_folder_git_tracks() -> None:
    tracked = run_git(TREE, "ls-files", "-z", "--cached").split("\0")
    folders = {name.split("/", 1)[0] for name in tracked if "/" in name}
    layout = read_toml(LIVE)["layout"]
    assert len(folders) > 5 and folders - set(layout["brain"]) == set()
    assert layout["home"] == ["brain", "work"]
