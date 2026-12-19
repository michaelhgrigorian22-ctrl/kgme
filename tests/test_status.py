import os
import subprocess
from pathlib import Path

import pytest

from kgme import cli, config, events, ledger, lint, status
from kgme.caps import read_caps

FRONT = (
    "---\nid: STATUS\ntype: note\nstatus: active\ncreated: 2026-09-10T09:50:00-07:00\n"
    "modified: 2026-12-01T18:14:00-08:00\nauthor: cowork\nsource: stated\ntier: 2\n---\n"
)
TOML = (
    '[paths]\nledger_dir = "logs/ledger"\ntrace_dir = "logs/trace"\n'
    'handoff_dir = "docs/handoff"\n'
    '[hooks]\nread_only_tools = ["Read"]\n'
    '[lint]\nroots = ["docs"]\nexempt = []\nskip_dirs = []\n'
)


def handoff(number: int, state: str) -> str:
    return (
        f"---\nid: HANDOFF-{number:04d}\ntype: handoff\ncreated: 2026-12-11T11:25:00-08:00\n"
        f"from: michou\nto: claude-code\ntier: 2\nstatus: {state}\ndepends_on: []\n---\n\n# x\n"
    )


def write_tree(tmp_path: Path) -> Path:
    base = tmp_path / "repo"
    (base / "docs" / "handoff" / "done").mkdir(parents=True)
    (base / "kgme.toml").write_text(TOML)
    (base / "docs" / "STATUS.md").write_text(FRONT + "\n# old\n\n" + "history " * 2000 + "\n")
    (base / "docs" / "handoff" / "2026-12-11-alpha.md").write_text(handoff(901, "open"))
    (base / "docs" / "handoff" / "2026-12-11-beta.md").write_text(handoff(902, "open"))
    (base / "docs" / "handoff" / "done" / "2026-12-01-gamma.md").write_text(handoff(903, "done"))
    return base


class Clock:
    def __init__(self, start: int = 0) -> None:
        self.n = start

    def event(self, kind: str, job: str, key: str, summary: str, **more) -> dict:
        self.n += 1
        ident = f"01KC{self.n:022d}"
        stamp = f"2026-12-12T{10 + self.n // 60:02d}:{self.n % 60:02d}:00.000-08:00"
        return events.make_event(
            source="kgme", actor="test", kind=kind, job=job, key=key, summary=summary,
            ts=stamp, id=ident, run_id=ident, **more,
        )  # fmt: skip


def dirs_of(base: Path) -> ledger.Dirs:
    return ledger.Dirs(base / "logs" / "ledger", base / "logs" / "trace", ("Read",))


def review_events(clock: Clock) -> list[dict]:
    alpha, beta = "review:HANDOFF-0901:build", "review:HANDOFF-0902"
    return [
        clock.event("note", alpha, "gate:HANDOFF-0901:build:1", f"{alpha} gate green failing=0"),
        clock.event(
            "outcome", alpha, "cycle:1",
            f"{alpha} cycle 1 PASS sha=abcdef0123456789 blocking=- transient=0 cosmetic=0 "
            "advisory=1 audit=AUDIT-0901", status="ok",
        ),
        clock.event(
            "note", beta, "gate:HANDOFF-0902:1", f"{beta} gate red failing=4", class_="blocking"
        ),
        clock.event(
            "outcome", beta, "cycle:1",
            f"{beta} cycle 1 BLOCK sha=1111111111111111 blocking=F1 transient=0 cosmetic=0 "
            "advisory=0 audit=AUDIT-0902", status="ok", class_="blocking",
        ),
        clock.event(
            "note", beta, "halt:HANDOFF-0902:cycle-1",
            f"{beta} HALT after cycle 1: diff 1111 was reviewed before", class_="blocking",
        ),
    ]  # fmt: skip


def crew_events(clock: Clock) -> list[dict]:
    found = []
    for number, sha in ((901, "0123456789ab"), (903, "9999999999ab")):
        found.append(
            clock.event(
                "outcome", f"crew:HANDOFF-0{number}", f"crew:HANDOFF-0{number}:r1",
                f"crew HANDOFF-0{number} awaiting approval: commit {sha} on "
                f"crew/HANDOFF-0{number}/integration; `kgme approve --what code --sha {sha}`",
                status="ok",
            )
        )  # fmt: skip
    found.append(clock.event("approval", "approve", "approve:code:9999999999ab" + "0" * 28, "ok"))
    return found


def write_ledger(base: Path, landings: int = 6) -> None:
    clock = Clock()
    written = review_events(clock) + crew_events(clock)
    for n in range(landings):
        summary = f"merge design: merged as {n:012d}; green"
        written.append(clock.event("outcome", "merge", f"merge:design:{n}", summary, status="ok"))
    written.append(
        clock.event(
            "outcome", "merge", "merge:design:x", "merge design: refused", status="error",
            class_="blocking",
        )
    )  # fmt: skip
    for event in written:
        ledger.append(event, dirs_of(base))


def run_cli(base: Path, monkeypatch, capsys, *extra: str) -> tuple[int, str]:
    real = config.read_config
    monkeypatch.setattr(config, "read_config", lambda path=None: real(base / "kgme.toml"))
    code = cli.main(["status", "--base", str(base), *extra])
    return code, capsys.readouterr().out


def row(out: str, handoff_id: str) -> str:
    return next(line for line in out.splitlines() if line.startswith(f"- {handoff_id} "))


@pytest.mark.blocking
def test_status_prints_the_pass_and_the_halt_twice_with_the_same_bytes(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base)
    code, first = run_cli(base, monkeypatch, capsys)
    again, second = run_cli(base, monkeypatch, capsys)
    assert code == again == 0 and first == second
    alpha, beta = row(first, "HANDOFF-0901"), row(first, "HANDOFF-0902")
    assert "gate green" in alpha and "PASS cycle 1 AUDIT-0901" in alpha
    assert "gate red failing=4" in beta and "BLOCK cycle 1 AUDIT-0902" in beta
    assert "- HANDOFF-0903 " not in first
    assert len(first.splitlines()) < status.MAX_LINES


@pytest.mark.blocking
def test_what_waits_names_the_halt_and_the_approval_with_their_commands(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base)
    _, out = run_cli(base, monkeypatch, capsys)
    waits = out.split("## Waits on Michou\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in waits.splitlines() if line.startswith("- ")]
    assert len(rows) == 2
    assert "HANDOFF-0902" in rows[0] and "kgme review override --handoff HANDOFF-0902" in rows[0]
    assert "HANDOFF-0901" in rows[1] and "kgme approve --what code --sha 0123456789ab" in rows[1]
    assert "9999999999ab" not in waits


@pytest.mark.blocking
def test_an_approval_after_awaiting_approval_clears_the_wait(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base)
    given = Clock(500).event("approval", "approve", "approve:code:0123456789ab" + "0" * 28, "ok")
    ledger.append(given, dirs_of(base))
    _, out = run_cli(base, monkeypatch, capsys)
    waits = out.split("## Waits on Michou\n", 1)[1].split("\n## ", 1)[0]
    assert "kgme approve" not in waits and "HANDOFF-0902" in waits


@pytest.mark.blocking
def test_a_code_approval_is_a_landing_beside_the_merges(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base, landings=2)
    _, out = run_cli(base, monkeypatch, capsys)
    landed = out.split("## Last landings\n", 1)[1]
    rows = [line for line in landed.splitlines() if line.startswith("- ")]
    assert len(rows) == 3
    assert f"{1:012d}" in rows[0] and f"{0:012d}" in rows[1]
    assert "code 9999999999ab" in rows[2] and "HANDOFF-0903" in rows[2]


@pytest.mark.blocking
def test_an_override_after_the_halt_clears_the_wait(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path)
    write_ledger(base)
    override = Clock(500).event("approval", "review:HANDOFF-0902", "override:HANDOFF-0902", "go")
    ledger.append(override, dirs_of(base))
    _, out = run_cli(base, monkeypatch, capsys)
    assert "kgme review override" not in out


@pytest.mark.blocking
def test_the_last_five_landings_newest_first_and_no_failed_merge(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base, landings=7)
    _, out = run_cli(base, monkeypatch, capsys)
    landed = out.split("## Last landings\n", 1)[1]
    rows = [line for line in landed.splitlines() if line.startswith("- ")]
    assert len(rows) == status.LANDINGS
    assert f"{6:012d}" in rows[0] and f"{7 - status.LANDINGS:012d}" in rows[-1]
    assert "refused" not in landed


def git(base: Path, *args: str) -> str:
    when = "2026-12-12T10:00:00-08:00"
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    env |= {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid"}
    env |= {"GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    command = ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false", *args]
    done = subprocess.run(command, cwd=base, env=env, capture_output=True, text=True, check=True)
    return done.stdout.strip()


@pytest.mark.blocking
def test_the_branch_head_comes_from_the_crew_branch(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path)
    git(base, "init", "-q", "-b", "main")
    git(base, "add", "kgme.toml")
    git(base, "commit", "-q", "-m", "one")
    git(base, "branch", "crew/HANDOFF-0901/build")
    head = git(base, "rev-parse", "HEAD")
    write_ledger(base)
    _, out = run_cli(base, monkeypatch, capsys)
    assert f"head crew/HANDOFF-0901/build {head[:12]}" in row(out, "HANDOFF-0901")
    assert row(out, "HANDOFF-0902").endswith("head -")
    git(base, "branch", "crew/HANDOFF-0902/integration")
    git(base, "commit", "-q", "--allow-empty", "-m", "two")
    git(base, "branch", "crew/HANDOFF-0902/build")
    _, out = run_cli(base, monkeypatch, capsys)
    assert row(out, "HANDOFF-0902").endswith(f"head crew/HANDOFF-0902/integration {head[:12]}")


@pytest.mark.blocking
def test_many_open_handoffs_stay_under_the_line_cap(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path)
    for number in range(100):
        name = f"2026-12-12-h{number:03d}.md"
        (base / "docs" / "handoff" / name).write_text(handoff(1000 + number, "open"))
    write_ledger(base)
    _, out = run_cli(base, monkeypatch, capsys)
    assert len(out.splitlines()) < status.MAX_LINES
    assert "more open" in out


@pytest.mark.blocking
def test_write_keeps_the_frontmatter_passes_lint_and_is_under_the_reader_cap(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_ledger(base)
    _, shown = run_cli(base, monkeypatch, capsys)
    code, _ = run_cli(base, monkeypatch, capsys, "--write")
    assert code == 0
    text = (base / "docs" / "STATUS.md").read_text()
    assert text.startswith(FRONT) and shown in text and "history" not in text
    settings = config.read_config(base / "kgme.toml")
    assert len(text) < read_caps(settings).limits["reader"]
    found = lint.lint_files([("docs/STATUS.md", text)], lint.read_tracks(settings))
    assert [f for f in found if f.cls == "blocking"] == []
    again, _ = run_cli(base, monkeypatch, capsys, "--write")
    assert again == 0 and (base / "docs" / "STATUS.md").read_text() == text


@pytest.mark.blocking
def test_write_refuses_a_status_without_frontmatter(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path)
    (base / "docs" / "STATUS.md").write_text("# no frontmatter\n")
    code, _ = run_cli(base, monkeypatch, capsys, "--write")
    assert code == 2
    assert (base / "docs" / "STATUS.md").read_text() == "# no frontmatter\n"


def halted(clock: Clock, number: int, unit: str) -> list[dict]:
    job = f"review:HANDOFF-{number:04d}:{unit}"
    outcome = f"{job} cycle 1 BLOCK blocking=F1 audit=AUDIT-{number:04d}"
    halt = f"{job} HALT after cycle 1: {'the same diff again ' * 2}"
    return [
        clock.event("outcome", job, "cycle:1", outcome, status="ok", class_="blocking"),
        clock.event("note", job, f"halt:HANDOFF-{number:04d}:1", halt, class_="blocking"),
    ]


def write_halts(base: Path, numbers: range, unit: str) -> None:
    clock = Clock()
    for number in numbers:
        name = f"2026-12-12-h{number:04d}.md"
        (base / "docs" / "handoff" / name).write_text(handoff(number, "open"))
        for event in halted(clock, number, unit):
            ledger.append(event, dirs_of(base))


@pytest.mark.blocking
def test_a_hundred_open_handoffs_with_long_units_stay_under_the_reader_cap(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    write_halts(base, range(1000, 1100), "u" * 100)
    _, out = run_cli(base, monkeypatch, capsys)
    reader = read_caps(config.read_config(base / "kgme.toml")).limits["reader"]
    assert len(out) < reader
    assert len(out) <= status.WORST_CHARS < reader
    assert len(out.splitlines()) < status.MAX_LINES


@pytest.mark.blocking
def test_eleven_waits_print_ten_and_a_count_line(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path)
    write_halts(base, range(1000, 1011), "build")
    _, out = run_cli(base, monkeypatch, capsys)
    waits = out.split("## Waits on Michou\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in waits.splitlines() if line.startswith("- ")]
    assert len(rows) == status.WAITS_SHOWN + 1
    assert all("kgme review override" in line for line in rows[:-1])
    assert rows[-1] == "- and 1 more waiting"


@pytest.mark.blocking
def test_a_hand_merge_is_a_landing_and_a_kgme_land_is_listed_once(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    git(base, "init", "-q", "-b", "main")
    git(base, "add", "kgme.toml")
    git(base, "commit", "-q", "-m", "one")
    heads = {}
    for name in ("crew/HANDOFF-0905/build", "crew/HANDOFF-0906/integration"):
        git(base, "checkout", "-q", "-b", name, "main")
        git(base, "commit", "-q", "--allow-empty", "-m", f"work on {name}")
        heads[name] = git(base, "rev-parse", "HEAD")
        git(base, "checkout", "-q", "main")
    by_hand = "Merge crew/HANDOFF-0905/build (HANDOFF-0905)"
    git(base, "merge", "-q", "--no-ff", "-m", by_hand, "crew/HANDOFF-0905/build")
    landed = heads["crew/HANDOFF-0906/integration"][:12]
    by_land = f"land: merge crew/HANDOFF-0906/integration at {landed} (HANDOFF-0906)"
    git(base, "merge", "-q", "--no-ff", "-m", by_land, "crew/HANDOFF-0906/integration")
    hand_sha = git(base, "rev-parse", "HEAD~1")
    note = f"proven={landed} merged crew/HANDOFF-0906/integration; the close follows"
    event = Clock().event("note", "land:HANDOFF-0906", "land:HANDOFF-0906", note)
    ledger.append(event, dirs_of(base))
    _, out = run_cli(base, monkeypatch, capsys)
    landings = out.split("## Last landings\n", 1)[1]
    rows = [line for line in landings.splitlines() if line.startswith("- ")]
    assert len(rows) == 2
    assert "HANDOFF-0906" in rows[0] and f"proven={landed} merged" in rows[0]
    assert "HANDOFF-0905" in rows[1] and hand_sha[:12] in rows[1]


@pytest.mark.blocking
def test_an_unreadable_handoff_and_a_failed_git_call_each_say_one_line(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    (base / "docs" / "handoff" / "2026-12-12-broken.md").write_text("---\nid: [\n---\n")
    real = config.read_config
    monkeypatch.setattr(config, "read_config", lambda path=None: real(base / "kgme.toml"))
    assert cli.main(["status", "--base", str(base)]) == 0
    said = capsys.readouterr().err.splitlines()
    assert len([line for line in said if "2026-12-12-broken.md" in line]) == 1
    assert len([line for line in said if "git for-each-ref failed" in line]) == 1
    assert len([line for line in said if "git log failed" in line]) == 1


@pytest.mark.blocking
def test_the_help_lists_status_and_commit(capsys) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    out = " ".join(capsys.readouterr().out.split())
    assert "kgme status" in out and "kgme commit" in out


@pytest.mark.blocking
def test_a_halt_row_for_an_integration_unit_keeps_its_whole_command(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path)
    (base / "docs" / "handoff" / "2026-12-12-h0130.md").write_text(handoff(130, "open"))
    job = "review:HANDOFF-0130:integration"
    reason = "cycle 3: F1 has stood blocking for three cycles now"
    assert len(reason) > status.WHY_CHARS
    clock = Clock()
    outcome = f"{job} cycle 3 BLOCK blocking=F1 audit=AUDIT-0130"
    said = f"{job} HALT after {reason}"
    first = clock.event("outcome", job, "cycle:3", outcome, status="ok", class_="blocking")
    second = clock.event("note", job, "halt:HANDOFF-0130:3", said, class_="blocking")
    for event in (first, second):
        ledger.append(event, dirs_of(base))
    _, out = run_cli(base, monkeypatch, capsys)
    waits = out.split("## Waits on Michou\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in waits.splitlines() if "HANDOFF-0130:integration" in line]
    command = 'kgme review override --handoff HANDOFF-0130:integration --reason "<why>"'
    assert len(rows) == 1 and rows[0].endswith(f"`{command}`")
    assert len(rows[0]) <= status.WAIT_CHARS
    assert rows[0].startswith("- HANDOFF-0130:integration halted after cycle 3: F1")
