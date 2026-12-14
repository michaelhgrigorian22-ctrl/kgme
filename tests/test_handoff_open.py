import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from kgme import cli, commit_io, config, events, handoff_open, ledger
from kgme.cli_parser import build_handoff_parser

pytestmark = pytest.mark.blocking

HANDOFF = "HANDOFF-0950"
NAME = "2026-12-14-toy-open.md"
PROPOSED = f"docs/handoff/proposed/{NAME}"
OPENED = f"docs/handoff/{NAME}"
WORDS = "go on the toy, land it when green"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "kgme-test",
    "GIT_AUTHOR_EMAIL": "test@kgme.local",
    "GIT_COMMITTER_NAME": "kgme-test",
    "GIT_COMMITTER_EMAIL": "test@kgme.local",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_TERMINAL_PROMPT": "0",
}
TOY = (
    f"---\nid: {HANDOFF}\ntype: handoff\ncreated: 2026-12-14T09:00:00-08:00\n"
    "from: claude-code\nto: claude-code\ntier: 2\nstatus: proposed\ndepends_on: []\n---\n\n"
    "# A toy\n\nstatus: proposed stays in the body.\n"
)


@dataclass
class Fixture:
    main: Path
    origin: Path
    settings: dict


def git(repo: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check)
    return done.stdout.strip()


def write(repo: Path, rel: str, text: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def make_settings() -> dict:
    return {
        "paths": {
            "ledger_dir": "logs/ledger",
            "trace_dir": "logs/trace",
            "scratch_dir": "logs/scratch",
            "payloads_dir": "logs/scratch/payloads",
            "audit_dir": "docs/audit",
            "handoff_dir": "docs/handoff",
        },
        "hooks": {"read_only_tools": []},
        "sync": {"git_timeout_seconds": 30},
    }


@pytest.fixture
def fx(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fixture:
    for name, value in GIT_ENV.items():
        monkeypatch.setenv(name, value)
    origin, main = tmp_path / "origin.git", tmp_path / "brain"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch=main", str(origin))
    main.mkdir()
    write(main, ".gitignore", "logs/scratch/\nlogs/trace/\n")
    write(main, "README.md", "seed\n")
    write(main, PROPOSED, TOY)
    git(main, "init", "--quiet", "--initial-branch=main")
    git(main, "add", "--all")
    git(main, "commit", "--quiet", "--message", "seed")
    git(main, "remote", "add", "origin", str(origin))
    git(main, "push", "--quiet", "--set-upstream", "origin", "main")
    return Fixture(main, origin, make_settings())


def green(repo: Path) -> tuple[int, list[str]]:
    return 0, ["0 blocking"]


def red(repo: Path) -> tuple[int, list[str]]:
    assert (repo / OPENED).exists()
    return 1, ["docs/handoff/x.md: blocking: a red lint"]


def open_now(fx: Fixture, capsys, words: str = WORDS, lint=green, handoff=HANDOFF):
    capsys.readouterr()
    code = handoff_open.run_open(fx.main, fx.settings, handoff, words, lint)
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def recorded(fx: Fixture) -> list[dict]:
    found = ledger.read(ledger.read_base_dirs(fx.settings, fx.main), stream="ledger")
    return [e for e in found if (e.get("job") or "").startswith("handoff")]


def snapshot(fx: Fixture) -> tuple[str, str, bytes]:
    status = git(fx.main, "status", "--porcelain", "--untracked-files=all", "--", "docs")
    return git(fx.main, "rev-parse", "HEAD"), status, (fx.main / PROPOSED).read_bytes()


def test_his_go_opens_the_proposal_in_one_commit_and_one_event(fx: Fixture, capsys) -> None:
    before = git(fx.main, "rev-parse", "HEAD")
    code, out = open_now(fx, capsys)
    assert code == 0, out
    assert not (fx.main / PROPOSED).exists()
    text = (fx.main / OPENED).read_text()
    assert "from: michou\n" in text and "status: open\n" in text
    assert "from: claude-code" not in text
    assert text.endswith("status: proposed stays in the body.\n")
    assert git(fx.main, "rev-parse", "HEAD~1") == before
    changed = git(fx.main, "show", "--name-status", "--no-renames", "--format=", "HEAD")
    assert sorted(changed.split("\n")) == [f"A\t{OPENED}", f"D\t{PROPOSED}"]
    assert git(fx.main, "status", "--porcelain", "--", "docs") == ""
    holding = [e for e in recorded(fx) if WORDS in (e.get("summary") or "")]
    assert len(holding) == 1
    assert holding[0]["kind"] == "outcome" and holding[0]["status"] == "ok"


def test_red_lint_leaves_the_proposal_where_it_was(fx: Fixture, capsys) -> None:
    before = snapshot(fx)
    code, out = open_now(fx, capsys, lint=red)
    assert code == 1, out
    assert "a red lint" in out
    assert snapshot(fx) == before
    assert not (fx.main / OPENED).exists()
    assert (fx.main / PROPOSED).read_text() == TOY


def test_a_failed_commit_leaves_the_proposal_where_it_was(fx: Fixture, capsys) -> None:
    hooks = fx.main.parent / "hooks"
    write(hooks, "pre-commit", "#!/bin/sh\nexit 1\n")
    (hooks / "pre-commit").chmod(0o755)
    git(fx.main, "config", "core.hooksPath", str(hooks))
    before = snapshot(fx)
    code, out = open_now(fx, capsys)
    assert code == 1, out
    assert snapshot(fx) == before
    assert not (fx.main / OPENED).exists()
    assert not any(WORDS in (e.get("summary") or "") for e in recorded(fx))


@pytest.mark.parametrize("words", ["", "   ", "\t", "two\nlines", "x" * 400])
def test_words_that_cannot_be_kept_verbatim_are_refused(fx: Fixture, capsys, words: str) -> None:
    before = snapshot(fx)
    code, out = open_now(fx, capsys, words=words)
    assert code == 2, out
    assert snapshot(fx) == before


def test_a_handoff_outside_the_proposed_folder_is_refused(fx: Fixture, capsys) -> None:
    other = TOY.replace(HANDOFF, "HANDOFF-0951").replace("status: proposed\n", "status: open\n")
    write(fx.main, "docs/handoff/2026-12-14-open.md", other)
    write(fx.main, "docs/handoff/archive/2026-12-14-old.md", TOY.replace(HANDOFF, "HANDOFF-0952"))
    git(fx.main, "add", "--all")
    git(fx.main, "commit", "--quiet", "--message", "more")
    for handoff in ("HANDOFF-0951", "HANDOFF-0952", "HANDOFF-0953"):
        before = snapshot(fx)
        code, out = open_now(fx, capsys, handoff=handoff)
        assert code == 2, (handoff, out)
        assert "proposed" in out
        assert snapshot(fx) == before


@pytest.mark.parametrize("status", ["open", "done", "superseded"])
def test_a_proposal_whose_status_is_not_proposed_is_refused(
    fx: Fixture, capsys, status: str
) -> None:
    write(fx.main, PROPOSED, TOY.replace("status: proposed\n", f"status: {status}\n", 1))
    git(fx.main, "commit", "--quiet", "--all", "--message", "status")
    before = snapshot(fx)
    code, out = open_now(fx, capsys)
    assert code == 2, out
    assert "status" in out
    assert snapshot(fx) == before


def test_a_proposal_changed_since_its_commit_is_refused(fx: Fixture, capsys) -> None:
    write(fx.main, PROPOSED, TOY + "\nAn edit nobody reviewed.\n")
    before = snapshot(fx)
    code, out = open_now(fx, capsys)
    assert code == 2, out
    assert snapshot(fx) == before


def test_lint_is_a_parameter_never_an_option(
    fx: Fixture, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(SystemExit):
        build_handoff_parser().parse_args(["open", HANDOFF, "--word", WORDS, "--lint", "true"])
    seen: list[Path] = []

    def linted(repo: Path) -> tuple[int, list[str]]:
        seen.append(repo)
        return green(repo)

    monkeypatch.setattr(config, "read_config", lambda *a, **k: fx.settings)
    monkeypatch.setattr(commit_io, "read_lint", linted)
    capsys.readouterr()
    code = cli.main(["handoff", "open", HANDOFF, "--word", WORDS, "--base", str(fx.main)])
    assert code == 0, capsys.readouterr()
    assert seen == [fx.main.resolve()]
    assert (fx.main / OPENED).exists()


def test_the_summary_holds_his_words_unchanged() -> None:
    assert handoff_open.word_problem(WORDS, HANDOFF) == ""
    summary = handoff_open.opened_summary(HANDOFF, WORDS)
    assert events.clip(events.redact(summary)) == summary and summary.endswith(WORDS)
