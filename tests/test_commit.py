from datetime import datetime, timedelta
from pathlib import Path

import pytest

from kgme import cli, commit_io, events, land, ledger, paths, yes
from tests.committools import (
    ACCEPTED_ADR,
    PROPOSAL,
    SEED_PROPOSAL,
    SETTINGS,
    adr,
    behind,
    broken_note,
    commit_events,
    committed_then,
    git,
    make_repo,
    merging,
    payload_of,
    planted_secret,
    proposal,
    run,
    scratch_then,
    snapshot,
    write,
    zero_width,
)

pytestmark = pytest.mark.blocking


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    return make_repo(tmp_path, monkeypatch)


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


TOP = "docs/handoff/2026-12-13-top.md"
ADOPTED = "docs/handoff/2026-12-01-seed.md"
ADOPTABLE = "docs/adr/ADR-002-seed.md"
SPLIT = "a\rdiff --git a/x b/x"
HIDDEN = "hidden" + chr(0x200B)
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
    "superseded": (committed_then(ADOPTABLE, adr("superseded", "002"),
                                  adr("superseded", "002") + "\nan edit\n"), [ADOPTABLE], "(e)"),
    "unparsed": (committed_then(ADOPTABLE, "no frontmatter\n", adr("proposed", "002")),
                 [ADOPTABLE], "(e)"),
    "split": (committed_then(SEED_PROPOSAL, proposal("HANDOFF-0899", body=SPLIT),
                             proposal("HANDOFF-0899", body=HIDDEN)), [SEED_PROPOSAL], "(d)"),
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


@pytest.mark.parametrize(("rel", "identifier"), [(SEED_PROPOSAL, "HANDOFF-0899"),
                                                 (PROPOSAL, "HANDOFF-0900")])  # fmt: skip
def test_a_hidden_character_on_a_plus_line_blocks_on_d(repo, capsys, rel, identifier) -> None:
    write(repo, rel, proposal(identifier, body="++ hidden" + chr(0x200B)))
    code, out = run(repo, capsys, "--check", rel)
    assert code == 1, out
    assert any(line.startswith("(d)") for line in out.splitlines()), out


@pytest.mark.parametrize("brk", ["\r", chr(0x2028), chr(0x85)])
def test_a_hidden_character_after_a_line_boundary_blocks_on_d(repo, capsys, brk) -> None:
    write(repo, SEED_PROPOSAL, proposal("HANDOFF-0899", body=f"a{brk}hidden" + chr(0x200B)))
    code, out = run(repo, capsys, "--check", SEED_PROPOSAL)
    assert code == 1, out
    assert any(line.startswith("(d)") for line in out.splitlines()), out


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


def test_a_proposed_adr_still_commits(repo, capsys) -> None:
    write(repo, ADOPTABLE, adr("proposed", "002"))
    code, out = run(repo, capsys, "-m", "adr: propose a seed", ADOPTABLE)
    assert (code, out.splitlines()[0]) == (0, "PASS"), out
    assert git(repo, "show", "--name-only", "--format=", "HEAD") == ADOPTABLE


DONE = "docs/handoff/done/2026-12-13-toy.md"


def record(repo: Path, kind: str, actor: str, job: str, summary: str) -> None:
    event = events.make_event(
        source="kgme", actor=actor, kind=kind, job=job, key=job, summary=summary
    )
    ledger.append(event, ledger.read_base_dirs(SETTINGS, repo))


def said_yes(
    repo: Path, act: str = "accept", target: str = "ADR-002", at: datetime | None = None
) -> None:
    said = at or datetime.now().astimezone() + timedelta(hours=1)
    stamp = said.isoformat(timespec="seconds")
    summary = yes.summary_of(act, target, "default/1", stamp, "yes")
    record(repo, "approval", yes.ACTOR, yes.key_for(act, target), summary)


def said_yes_before_the_commit(repo: Path) -> None:
    said_yes(repo, at=datetime.now().astimezone() - timedelta(hours=1))


def said_yes_with_no_time(repo: Path) -> None:
    record(repo, "approval", yes.ACTOR, yes.key_for("accept", "ADR-002"), "yes")


def applied_by(repo: Path, title: str = "(applies ADR-002)", land_it: bool = True) -> None:
    closing = f"status: done\ncompleted: 2026-12-13T11:00:00-08:00\nreport: {ACCEPTED_ADR}"
    text = proposal("HANDOFF-0900", "michou").replace("status: proposed", closing)
    write(repo, DONE, text.replace("# Proposal", f"# Proposal 0900: a toy {title}"))
    git(repo, "add", "--", DONE)
    git(repo, "commit", "--quiet", "--message", "test: a done handoff")
    git(repo, "push", "--quiet")
    if land_it:
        words = land.merged_note("a" * 40, "crew/x")
        record(repo, "note", land.ACTOR, "land:HANDOFF-0900", words)


def undone(repo: Path) -> None:
    applied_by(repo)
    record(repo, "note", land.ACTOR, "land:HANDOFF-0900", land.undone_note("a" * 40, "b" * 40))


ACCEPTING = {
    "a yes": (said_yes, 0),
    "a landed handoff": (applied_by, 0),
    "a landed handoff that names two": (
        lambda r: applied_by(r, "(applies ADR-036 and ADR-002 §1)"), 0),
    "nothing": (lambda r: None, 1),
    "a yes older than the text": (said_yes_before_the_commit, 1),
    "a yes with no time": (said_yes_with_no_time, 1),
    "a yes for another": (lambda r: said_yes(r, target="ADR-003"), 1),
    "a yes to another act": (lambda r: said_yes(r, act="land"), 1),
    "a handoff not landed": (lambda r: applied_by(r, land_it=False), 1),
    "a handoff undone": (undone, 1),
    "a handoff that applies another": (lambda r: applied_by(r, "(applies ADR-003)"), 1),
    "a handoff that only mentions it": (lambda r: applied_by(r, "after ADR-002"), 1),
}  # fmt: skip


@pytest.mark.parametrize("case", sorted(ACCEPTING))
def test_an_adr_is_accepted_on_his_yes_or_with_the_handoff_that_applies_it(
    repo: Path, capsys, case: str
) -> None:
    arrange, expected = ACCEPTING[case]
    committed_then(ADOPTABLE, adr("proposed", "002"), adr("accepted", "002"))(repo)
    arrange(repo)
    before = snapshot(repo)
    code, out = run(repo, capsys, "-m", "adr: accept ADR-002", ADOPTABLE)
    assert code == expected, out
    if expected:
        assert any(line.startswith("(e)") for line in out.splitlines()), out
        assert snapshot(repo) == before
    else:
        assert "status: accepted" in git(repo, "show", f"HEAD:{ADOPTABLE}")


NOON = datetime.fromisoformat("2026-12-13T12:00:00-08:00")


def commit_at(repo: Path, monkeypatch: pytest.MonkeyPatch, hours: int, *args: str) -> None:
    with monkeypatch.context() as patched:
        patched.setenv("GIT_COMMITTER_DATE", (NOON + timedelta(hours=hours)).isoformat())
        git(repo, *args)


@pytest.mark.parametrize("merged", [False, True])
def test_an_edit_after_his_yes_needs_a_new_yes(
    repo: Path, capsys, monkeypatch: pytest.MonkeyPatch, merged: bool
) -> None:
    edited = adr("proposed", "002") + "\nanother decision\n"
    write(repo, ADOPTABLE, adr("proposed", "002"))
    git(repo, "add", "--", ADOPTABLE)
    commit_at(repo, monkeypatch, 0, "commit", "--quiet", "-m", "test: a proposal")
    if merged:
        git(repo, "checkout", "--quiet", "-b", "side")
    write(repo, ADOPTABLE, edited)
    git(repo, "add", "--", ADOPTABLE)
    commit_at(repo, monkeypatch, 1 if merged else 3, "commit", "--quiet", "-m", "test: an edit")
    if merged:
        git(repo, "checkout", "--quiet", "main")
        merge = ("merge", "--quiet", "--no-ff", "-m", "test: merge", "side")
        commit_at(repo, monkeypatch, 3, *merge)
    git(repo, "push", "--quiet", "origin", "main")
    write(repo, ADOPTABLE, edited.replace("status: proposed", "status: accepted"))
    for hours, expected in ((2, 1), (3, 1), (4, 0)):
        said_yes(repo, at=NOON + timedelta(hours=hours))
        code, out = run(repo, capsys, "--check", ADOPTABLE)
        assert code == expected, out


@pytest.mark.parametrize("first", [None, adr("proposed", "002")])
def test_an_acceptance_changes_the_status_line_of_a_committed_proposal_and_nothing_else(
    repo: Path, capsys, first: str | None
) -> None:
    edited = adr("accepted", "002") + "\nanother decision\n"
    if first is None:
        write(repo, ADOPTABLE, adr("accepted", "002"))
    else:
        committed_then(ADOPTABLE, first, edited)(repo)
    said_yes(repo)
    before = snapshot(repo)
    code, out = run(repo, capsys, "-m", "adr: accept ADR-002", ADOPTABLE)
    assert code == 1, out
    assert "commit it as proposed first" in out
    assert snapshot(repo) == before


def test_a_yes_never_edits_an_accepted_adr_or_gives_another_status(repo: Path, capsys) -> None:
    said_yes(repo, target="ADR-001")
    said_yes(repo)
    write(repo, ACCEPTED_ADR, adr("accepted") + "\nan edit\n")
    assert run(repo, capsys, "--check", ACCEPTED_ADR)[0] == 1
    write(repo, ADOPTABLE, adr("superseded", "002"))
    assert run(repo, capsys, "--check", ADOPTABLE)[0] == 1
    write(repo, "docs/adr/ADR-003-new.md", adr("accepted", "002"))
    assert run(repo, capsys, "--check", "docs/adr/ADR-003-new.md")[0] == 1


def raise_after_the_commit(*_args, **_kwargs):
    raise OSError("the push wait broke")


def test_a_failed_push_wait_after_the_commit_is_ok_with_the_sha(repo, capsys, monkeypatch) -> None:
    monkeypatch.setattr(commit_io, "read_pushed", raise_after_the_commit)
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    code, out = run(repo, capsys, "-m", "handoff: propose a scratch", PROPOSAL)
    assert code == 0, out
    _, outcome = commit_events(repo)
    assert outcome["status"] == "ok"
    record = payload_of(repo, outcome)
    assert record["commit"] == git(repo, "rev-parse", "--short", "HEAD")
    assert record["pushed"] is None and "the push wait broke" in record["push_error"]


def refusing(times: int):
    real, calls = ledger.append, []

    def append(event: dict, dirs=None) -> str:
        if event["kind"] == "outcome" and len(calls) < times:
            calls.append(event)
            raise ValueError("summary is too long after redaction")
        return real(event, dirs)

    return append


def test_a_refused_outcome_falls_back_to_one_naming_the_sha(repo, capsys, monkeypatch) -> None:
    monkeypatch.setattr(ledger, "append", refusing(1))
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    code, out = run(repo, capsys, "-m", "handoff: propose a scratch", PROPOSAL)
    assert code == 0, out
    found = commit_events(repo)
    assert [e["kind"] for e in found] == ["intent", "outcome"]
    sha = git(repo, "rev-parse", "--short", "HEAD")
    assert sha in found[1]["summary"] and found[1]["payload_ref"] is None


def test_a_refused_fallback_puts_the_sha_on_stderr_and_exits_2(repo, capsys, monkeypatch) -> None:
    monkeypatch.setattr(ledger, "append", refusing(2))
    write(repo, PROPOSAL, proposal("HANDOFF-0900"))
    code, out = run(repo, capsys, "-m", "handoff: propose a scratch", PROPOSAL)
    assert code == 2, out
    assert git(repo, "rev-parse", "--short", "HEAD") in out
    assert [e["kind"] for e in commit_events(repo)] == ["intent"]
