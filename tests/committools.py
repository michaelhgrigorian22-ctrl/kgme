import json
import subprocess
from pathlib import Path

import pytest

from kgme import cli, config, ledger

SETTINGS = config.read_config()
GIT_ENV = {
    "GIT_AUTHOR_NAME": "kgme-test",
    "GIT_AUTHOR_EMAIL": "test@kgme.local",
    "GIT_COMMITTER_NAME": "kgme-test",
    "GIT_COMMITTER_EMAIL": "test@kgme.local",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_TERMINAL_PROMPT": "0",
}
PROPOSAL = "docs/handoff/proposed/2026-12-13-scratch.md"
SEED_PROPOSAL = "docs/handoff/proposed/2026-12-01-seed.md"
ACCEPTED_ADR = "docs/adr/ADR-001-seed.md"
PUSH_HOOK = "#!/bin/sh\ngit push --quiet\n"


def git(repo: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check)
    return done.stdout.strip()


def proposal(identifier: str, sender: str = "claude-code", body: str = "A scratch.") -> str:
    return (
        f"---\nid: {identifier}\ntype: handoff\ncreated: 2026-12-13T10:00:00-08:00\n"
        f"from: {sender}\nto: claude-code\nstatus: proposed\ntier: 2\ndepends_on: []\n---\n\n"
        f"# Proposal\n\n{body}\n"
    )


def adr(status: str, number: str = "001") -> str:
    return (
        f"---\nid: ADR-{number}\ntype: decision\nstatus: {status}\n"
        "created: 2026-12-13T10:00:00-08:00\nauthor: claude-code\nsource: stated\ntier: 2\n"
        f"supersedes: null\n---\n\n# ADR-{number}: seed\n"
    )


def write(repo: Path, rel: str, text: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def make_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, value in GIT_ENV.items():
        monkeypatch.setenv(name, value)
    bare = tmp_path / "origin.git"
    checkout = tmp_path / "repo"
    checkout.mkdir()
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch=main", str(bare))
    for root in SETTINGS["lint"]["roots"]:
        (checkout / root).mkdir(parents=True, exist_ok=True)
    write(checkout, ACCEPTED_ADR, adr("accepted"))
    write(checkout, SEED_PROPOSAL, proposal("HANDOFF-0899"))
    git(checkout, "init", "--quiet", "--initial-branch=main")
    git(checkout, "add", "--all")
    git(checkout, "commit", "--quiet", "--message", "seed")
    git(checkout, "remote", "add", "origin", str(bare))
    git(checkout, "push", "--quiet", "--set-upstream", "origin", "main")
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "post-commit").write_text(PUSH_HOOK)
    (hooks / "post-commit").chmod(0o755)
    git(checkout, "config", "core.hooksPath", str(hooks))
    return checkout


def run(repo: Path, capsys: pytest.CaptureFixture, *argv: str) -> tuple[int, str]:
    capsys.readouterr()
    code = cli.main(["commit", "--base", str(repo), *argv])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def snapshot(repo: Path) -> tuple[str, str, str]:
    return (
        git(repo, "rev-parse", "HEAD"),
        git(repo, "diff", "--cached", "--name-status"),
        git(repo, "diff", "--name-status"),
    )


def commit_events(repo: Path) -> list[dict]:
    dirs = ledger.read_base_dirs(SETTINGS, repo)
    return [e for e in ledger.read(dirs, stream="ledger") if e["job"] == "commit"]


def payload_of(repo: Path, outcome: dict) -> dict:
    text = (ledger.read_record_root(repo) / outcome["payload_ref"]).read_text(encoding="utf-8")
    return json.loads(text)


def behind(repo: Path) -> None:
    other = repo.parent / "other"
    git(repo.parent, "clone", "--quiet", str(repo.parent / "origin.git"), str(other))
    write(other, "elsewhere.txt", "x\n")
    git(other, "add", "--", "elsewhere.txt")
    git(other, "commit", "--quiet", "--message", "test: elsewhere")
    git(other, "push", "--quiet")
    git(repo, "fetch", "--quiet")


def merging(repo: Path) -> None:
    git(repo, "checkout", "--quiet", "-b", "side")
    write(repo, "conflict.txt", "side\n")
    git(repo, "add", "--", "conflict.txt")
    git(repo, "commit", "--quiet", "--message", "test: side")
    git(repo, "checkout", "--quiet", "main")
    write(repo, "conflict.txt", "main\n")
    git(repo, "add", "--", "conflict.txt")
    git(repo, "commit", "--quiet", "--message", "test: main")
    git(repo, "merge", "--quiet", "side", check=False)


def broken_note(repo: Path) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    root = str(SETTINGS["lint"]["roots"][0])
    write(repo, f"{root}/kgme-commit-broken.md", "---\nid: [\n---\nbroken\n")


def zero_width() -> str:
    return proposal("HANDOFF-0900", body="hidden" + chr(0x200B) + "here")


def planted_secret() -> str:
    return proposal("HANDOFF-0900", body="key " + "AKIA" + "Q" * 16)


def scratch_then(step):
    def arrange(repo: Path) -> None:
        write(repo, PROPOSAL, proposal("HANDOFF-0900"))
        step(repo)

    return arrange


def committed_then(rel: str, first: str, then: str):
    def arrange(repo: Path) -> None:
        write(repo, rel, first)
        git(repo, "add", "--", rel)
        git(repo, "commit", "--quiet", "--message", "test: plain commit")
        git(repo, "push", "--quiet")
        write(repo, rel, then)

    return arrange
