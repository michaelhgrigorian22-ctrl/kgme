import json
import subprocess
from pathlib import Path

import pytest

from kgme import cli, commit, config, ledger, paths

pytestmark = pytest.mark.blocking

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


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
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


def test_a_proposal_commits_alone_while_another_file_is_staged(repo: Path, capsys) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    write(repo, "other.txt", "staged elsewhere\n")
    git(repo, "add", "--", "other.txt")
    code, out = run(repo, capsys, "-m", "handoff: propose a scratch", PROPOSAL)
    assert code == 0, out
    assert out.splitlines()[0] == "PASS"
    assert git(repo, "show", "--name-only", "--format=", "HEAD").splitlines() == [PROPOSAL]
    assert git(repo, "log", "-1", "--format=%s") == "handoff: propose a scratch"
    assert git(repo, "diff", "--cached", "--name-only") == "other.txt"
    assert git(repo, "rev-parse", "HEAD") == git(repo, "rev-parse", "@{u}")


def test_a_deletion_under_the_allowlist_commits(repo: Path, capsys) -> None:
    (repo / SEED_PROPOSAL).unlink()
    code, out = run(repo, capsys, "-m", "handoff: drop the seed", SEED_PROPOSAL)
    assert code == 0, out
    assert git(repo, "show", "--name-status", "--format=", "HEAD") == f"D\t{SEED_PROPOSAL}"


def test_check_on_an_unchanged_allowed_path_passes_and_changes_nothing(repo, capsys) -> None:
    before = snapshot(repo)
    code, out = run(repo, capsys, "--check", SEED_PROPOSAL)
    assert (code, out.splitlines()[0]) == (0, "PASS")
    assert snapshot(repo) == before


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


TOP = "docs/handoff/2026-12-13-top.md"
ADOPTED = "docs/handoff/2026-12-01-seed.md"
BLOCKS = {
    "code": (lambda r: write(r, "kgme/x.py", "x = 1\n"), ["kgme/x.py"], "(a)"),
    "ledger": (lambda r: write(r, "logs/ledger/2026-11.jsonl", "{}\n"),
               ["logs/ledger/2026-11.jsonl"], "(a)"),
    "plan": (lambda r: write(r, "docs/plans/new.md", "# plan\n"), ["docs/plans/new.md"], "(a)"),
    "top": (lambda r: write(r, TOP, proposal("HANDOFF-0901")), [TOP], "(a)"),
    "adoption": (lambda r: git(r, "mv", SEED_PROPOSAL, ADOPTED), [SEED_PROPOSAL, ADOPTED], "(a)"),
    "escape": (lambda r: None, ["docs/adr/../../kgme/x.py"], "(a)"),
    "folder": (lambda r: write(r, "docs/adr/sub/x.md", adr("proposed")), ["docs/adr/sub"], "(b)"),
    "accepted": (lambda r: write(r, ACCEPTED_ADR, adr("accepted") + "\nan edit\n"),
                 [ACCEPTED_ADR], "(e)"),
    "self-accept": (lambda r: write(r, "docs/adr/ADR-002-new.md", adr("accepted", "002")),
                    ["docs/adr/ADR-002-new.md"], "(e)"),
    "michou": (lambda r: write(r, PROPOSAL, proposal("HANDOFF-0900", "michou")), [PROPOSAL],
               "(e)"),
    "lint": (broken_note, [PROPOSAL], "(c)"),
    "hidden": (lambda r: write(r, PROPOSAL, zero_width()), [PROPOSAL], "(d)"),
    "secret": (lambda r: write(r, PROPOSAL, planted_secret()), [PROPOSAL], "(d)"),
    "behind": (scratch_then(behind), [PROPOSAL], "(f)"),
    "merging": (scratch_then(merging), [PROPOSAL], "(f)"),
    "branch": (scratch_then(lambda r: git(r, "checkout", "-q", "-b", "x")), [PROPOSAL], "(f)"),
}  # fmt: skip


@pytest.mark.parametrize("case", sorted(BLOCKS))
def test_each_block_names_its_check_and_leaves_the_tree_unchanged(repo, capsys, case) -> None:
    arrange, named, label = BLOCKS[case]
    arrange(repo)
    before = snapshot(repo)
    code, out = run(repo, capsys, "-m", "handoff: propose a scratch", *named)
    assert code == 1, out
    lines = out.splitlines()
    assert lines[0] == "BLOCK"
    assert any(line.startswith(label) for line in lines[1:]), out
    assert snapshot(repo) == before


@pytest.mark.parametrize("message", ["propose a scratch", "Handoff: x", "handoff: x\nmore", ""])
def test_a_message_without_its_area_blocks_on_g(repo, capsys, message: str) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    before = snapshot(repo)
    code, out = run(repo, capsys, "-m", message, PROPOSAL)
    assert code == 1, out
    assert any(line.startswith("(g)") for line in out.splitlines()), out
    assert snapshot(repo) == before


def test_the_check_takes_no_message_and_never_fails_g(repo, capsys) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    code, out = run(repo, capsys, "--check", PROPOSAL)
    assert (code, out.splitlines()[0]) == (0, "PASS")


def test_a_commit_with_nothing_changed_blocks_on_b(repo, capsys) -> None:
    code, out = run(repo, capsys, "-m", "handoff: nothing", SEED_PROPOSAL)
    assert code == 1
    assert any(line.startswith("(b)") for line in out.splitlines()), out


def test_check_writes_one_intent_and_one_outcome_and_no_commit(repo, capsys) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    head = git(repo, "rev-parse", "HEAD")
    code, _ = run(repo, capsys, "--check", PROPOSAL)
    assert code == 0
    found = commit_events(repo)
    assert [e["kind"] for e in found] == ["intent", "outcome"]
    intent, outcome = found
    assert intent["key"] == outcome["key"] == f"commit:{intent['run_id']}"
    assert outcome["parent"] == intent["id"] and outcome["status"] == "ok"
    record = payload_of(repo, outcome)
    assert record["verdict"] == "PASS" and record["failed"] == []
    assert [p["path"] for p in record["paths"]] == [PROPOSAL]
    assert len(record["paths"][0]["sha256"]) == 64
    assert record["commit"] is None
    assert git(repo, "rev-parse", "HEAD") == head


def test_the_commit_writes_the_pair_with_the_commit_and_its_push(repo, capsys) -> None:
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    code, _ = run(repo, capsys, "-m", "handoff: propose a scratch", PROPOSAL)
    assert code == 0
    intent, outcome = commit_events(repo)
    assert intent["kind"] == "intent" and outcome["kind"] == "outcome"
    record = payload_of(repo, outcome)
    assert record["commit"] == git(repo, "rev-parse", "--short", "HEAD")
    assert record["pushed"] is True


def test_a_block_writes_the_pair_with_each_failed_check(repo, capsys) -> None:
    write(repo, "kgme/x.py", "x = 1\n")
    code, _ = run(repo, capsys, "--check", "kgme/x.py")
    assert code == 1
    _, outcome = commit_events(repo)
    assert outcome["status"] == "refused" and outcome["class"] == "blocking"
    record = payload_of(repo, outcome)
    assert record["verdict"] == "BLOCK"
    assert record["failed"] and record["failed"][0].startswith("(a)")
    assert record["paths"] == [{"path": "kgme/x.py", "sha256": None}]


def test_a_folder_that_is_not_a_checkout_cannot_run(tmp_path: Path) -> None:
    assert cli.main(["commit", "--base", str(tmp_path), "--check", "docs/STATUS.md"]) == 2


def test_the_allowlist_is_the_conductors_paths_minus_the_top_of_handoff() -> None:
    for allowed in ("docs/STATUS.md", "docs/adr/ADR-099-x.md", "docs/readers/x.md",
                    "docs/handoff/proposed/x.md"):  # fmt: skip
        assert commit.allowed(allowed), allowed
    for refused in ("docs/handoff/x.md", "docs/handoff/done/x.md", "docs/adr", "docs/adr/",
                    "/docs/adr/x.md", "docs/adr/../../kgme/x.py", "docs/STATUS.md/x",
                    "logs/ledger/2026-11.jsonl", "memory/notes/x.md", "CLAUDE.md"):  # fmt: skip
        assert not commit.allowed(refused), refused


def test_the_scans_read_only_added_lines() -> None:
    hidden = "hidden" + chr(0x200B)
    diff = f"--- a/x\n+++ b/x\n@@ -1 +1 @@\n-{hidden}\n+clean\n"
    assert commit.check_scans(diff) == []
    assert commit.check_scans(diff.replace("+clean", "+" + hidden))[0].startswith("(d)")


def test_the_scans_read_lines_beginning_with_plus_after_the_hunk_header() -> None:
    hidden = "x" + chr(0x200B)
    tracked = f"diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+++ {hidden}\n"
    assert commit.check_scans(tracked)[0].startswith("(d)")
    assert commit.check_scans(commit.untracked_diff("x", f"++ {hidden}\n"))[0].startswith("(d)")


@pytest.mark.parametrize(("rel", "identifier"), [(SEED_PROPOSAL, "HANDOFF-0899"),
                                                 (PROPOSAL, "HANDOFF-0900")])  # fmt: skip
def test_a_hidden_character_on_a_plus_line_blocks_on_d(repo, capsys, rel, identifier) -> None:
    write(repo, rel, proposal(identifier, body="++ hidden" + chr(0x200B)))
    code, out = run(repo, capsys, "--check", rel)
    assert code == 1, out
    assert any(line.startswith("(d)") for line in out.splitlines()), out


def test_the_scans_split_lines_on_newline_only() -> None:
    hidden = "x" + chr(0x200B)
    diff = f"diff --git a/x b/x\n@@ -1 +1 @@\n+a{chr(0x2028)}{hidden}\n"
    assert commit.check_scans(diff)[0].startswith("(d)")
    assert commit.line_breaks("a\r\nb\n") == ()
    assert commit.line_breaks(f"a\rb{chr(0x2028)}") == ("U+000D", "U+2028")


@pytest.mark.parametrize("brk", ["\r", chr(0x2028), chr(0x85)])
def test_a_hidden_character_after_a_line_boundary_blocks_on_d(repo, capsys, brk) -> None:
    write(repo, SEED_PROPOSAL, proposal("HANDOFF-0899", body=f"a{brk}hidden" + chr(0x200B)))
    code, out = run(repo, capsys, "--check", SEED_PROPOSAL)
    assert code == 1, out
    assert any(line.startswith("(d)") for line in out.splitlines()), out


def test_a_path_spelled_unlike_its_name_in_the_repository_blocks_on_b() -> None:
    tracked = {"docs/adr/ADR-001.md"}
    assert commit.respelled("docs/adr/adr-001.md", tracked) == "docs/adr/ADR-001.md"
    assert commit.respelled("docs/adr/ADR-001.md", tracked) is None
    assert commit.respelled("docs/adr/new.md", tracked) is None
    entry = commit.Entry("docs/adr/adr-001.md", False, True, False, True, {}, {}, None,
                         "docs/adr/ADR-001.md")  # fmt: skip
    assert commit.check_pathspec((entry,), False)[0].startswith("(b)")


def test_an_accepted_adr_named_in_another_case_blocks(repo, capsys) -> None:
    folded = ACCEPTED_ADR.lower()
    if not (repo / folded).exists():
        pytest.skip("the filesystem is case-sensitive")
    write(repo, ACCEPTED_ADR, adr("proposed") + "\nan edit\n")
    before = snapshot(repo)
    code, out = run(repo, capsys, "-m", "adr: edit", folded)
    assert code == 1, out
    assert any(line.startswith("(b)") for line in out.splitlines()), out
    assert snapshot(repo) == before


def test_a_proposal_whose_frontmatter_no_longer_parses_blocks_on_e(repo, capsys) -> None:
    write(repo, SEED_PROPOSAL, "no frontmatter\n")
    code, out = run(repo, capsys, "--check", SEED_PROPOSAL)
    assert code == 1, out
    assert any(line.startswith("(e)") for line in out.splitlines()), out


def test_the_payloads_go_under_scratch(repo, capsys) -> None:
    run(repo, capsys, "--check", SEED_PROPOSAL)
    _, outcome = commit_events(repo)
    record_root = ledger.read_record_root(repo)
    target = (record_root / outcome["payload_ref"]).resolve()
    assert target.is_relative_to(paths.payloads_dir(SETTINGS, record_root).resolve())
