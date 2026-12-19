import os
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from kgme import cli, config, lint, vault
from kgme.caps import CAPS_DEFAULT, Caps, check_caps, counted_length, read_caps

SINCE = date(2026, 12, 1)
AFTER = (SINCE + timedelta(days=10)).isoformat() + "T09:00:00-08:00"
BEFORE = (SINCE - timedelta(days=10)).isoformat() + "T09:00:00-08:00"


def adr(created: str | None, length: int) -> str:
    head = "---\nid: ADR-099\ntype: decision\n"
    if created is not None:
        head += f"created: {created}\n"
    head += "---\n"
    return head + "x" * (length - 1) + "\n"


def cap_findings(files: list[tuple[str, str]], caps: Caps) -> list[tuple[str, str]]:
    return [(f.path, f.cls) for f in check_caps(files, caps) if f.rule == "cap"]


def cap_findings_at(
    files: list[tuple[str, str]], caps: Caps, created: dict[str, datetime], now: datetime
) -> list[tuple[str, str]]:
    found = check_caps(files, caps, created, now)
    return [(f.path, f.cls) for f in found if f.rule == "cap"]


@pytest.mark.blocking
def test_one_over_the_cap_after_since_blocks_before_is_advisory_at_is_clean() -> None:
    caps = read_caps({"caps": {"since": SINCE}})
    limit = caps.limits["adr"]
    rel = "docs/adr/ADR-099-x.md"
    assert counted_length(adr(AFTER, limit + 1)) == limit + 1
    assert cap_findings([(rel, adr(AFTER, limit + 1))], caps) == [(rel, "blocking")]
    assert cap_findings([(rel, adr(BEFORE, limit + 1))], caps) == [(rel, "advisory")]
    assert cap_findings([(rel, adr(AFTER, limit))], caps) == []


@pytest.mark.blocking
def test_no_caps_table_applies_the_defaults_and_nothing_blocks() -> None:
    caps = read_caps({})
    assert caps.limits == CAPS_DEFAULT and caps.since is None
    files = [
        ("docs/adr/ADR-099-x.md", adr(AFTER, caps.limits["adr"] + 1)),
        ("docs/handoff/done/x.md", adr(AFTER, caps.limits["handoff"] + 1)),
        ("docs/readers/x.md", adr(AFTER, caps.limits["reader"] + 1)),
        ("skills/x/SKILL.md", adr(AFTER, caps.limits["skill"] + 1)),
    ]
    assert cap_findings(files, caps) == [(rel, "advisory") for rel, _ in files]


@pytest.mark.blocking
def test_keys_override_the_defaults_and_bad_values_are_loud() -> None:
    caps = read_caps({"caps": {"adr": 10, "since": "2026-12-01T00:00:00-08:00"}})
    assert caps.limits == {**CAPS_DEFAULT, "adr": 10}
    bad = ({"adrs": 10}, {"adr": "10"}, {"adr": True}, {"adr": 0}, {"since": "2026-12-01T00:00"})
    for table in bad:
        with pytest.raises(ValueError):
            read_caps({"caps": table})


@pytest.mark.blocking
def test_a_since_day_is_inclusive_and_a_since_instant_is_strict() -> None:
    rel = "docs/adr/ADR-099-x.md"
    day = read_caps({"caps": {"since": SINCE}})
    on_the_day = SINCE.isoformat() + "T00:30:00-08:00"
    over = adr(on_the_day, day.limits["adr"] + 1)
    assert cap_findings([(rel, over)], day) == [(rel, "blocking")]
    instant = read_caps({"caps": {"since": on_the_day}})
    later = SINCE.isoformat() + "T00:30:01-08:00"
    at = adr(on_the_day, instant.limits["adr"] + 1)
    after = adr(later, instant.limits["adr"] + 1)
    assert cap_findings([(rel, at)], instant) == [(rel, "advisory")]
    assert cap_findings([(rel, after)], instant) == [(rel, "blocking")]


@pytest.mark.blocking
def test_a_caps_key_that_is_not_a_table_is_a_value_error() -> None:
    for value in (3, "x", [1]):
        with pytest.raises(ValueError):
            read_caps({"caps": value})


@pytest.mark.blocking
def test_a_skill_counts_from_its_first_commit_and_other_paths_are_not_measured() -> None:
    caps = read_caps({"caps": {"since": SINCE}})
    long = adr(None, max(caps.limits.values()) + 1)
    files = [
        ("skills/x/SKILL.md", long),
        ("skills/y/SKILL.md", long),
        ("skills/z/SKILL.md", long),
        ("docs/adr/ADR-099-x.md", long),
        ("memory/notes/x.md", long),
        ("docs/plans/x.md", long),
    ]
    created = {
        "skills/x/SKILL.md": datetime.fromisoformat(AFTER),
        "skills/y/SKILL.md": datetime.fromisoformat(BEFORE),
    }
    now = datetime.fromisoformat(AFTER)
    assert cap_findings_at(files, caps, created, now) == [
        ("skills/x/SKILL.md", "blocking"),
        ("skills/y/SKILL.md", "advisory"),
        ("skills/z/SKILL.md", "blocking"),
        ("docs/adr/ADR-099-x.md", "advisory"),
    ]


def git(base: Path, *args: str, when: str | None = None) -> None:
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(base),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    if when is not None:
        env["GIT_AUTHOR_DATE"] = when
        env["GIT_COMMITTER_DATE"] = when
    command = ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false", *args]
    subprocess.run(command, cwd=base, env=env, check=True, capture_output=True)


@pytest.mark.blocking
def test_a_skill_one_over_blocks_after_since_and_uncommitted_and_not_before(
    tmp_path: Path,
) -> None:
    caps = read_caps({"caps": {"since": SINCE}})
    text = "s" * (caps.limits["skill"] + 1)
    for name in ("old", "new", "loose"):
        (tmp_path / "skills" / name).mkdir(parents=True)
        (tmp_path / "skills" / name / "SKILL.md").write_text(text)
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "skills/old/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "old", when=BEFORE)
    git(tmp_path, "add", "skills/new/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "new", when=AFTER)
    (tmp_path / "skills" / "old" / "SKILL.md").write_text(text + "\n")
    git(tmp_path, "commit", "-q", "-am", "touch", when=AFTER)
    created = vault.read_skill_created(tmp_path)
    assert created == {
        "skills/old/SKILL.md": datetime.fromisoformat(BEFORE),
        "skills/new/SKILL.md": datetime.fromisoformat(AFTER),
    }
    files = [
        ("skills/old/SKILL.md", text),
        ("skills/new/SKILL.md", text),
        ("skills/loose/SKILL.md", text),
    ]
    now = datetime.now(UTC)
    assert cap_findings_at(files, caps, created, now) == [
        ("skills/old/SKILL.md", "advisory"),
        ("skills/new/SKILL.md", "blocking"),
        ("skills/loose/SKILL.md", "blocking"),
    ]
    assert vault.read_skill_created(tmp_path.parent / "nowhere") == {}


@pytest.mark.blocking
def test_lint_files_without_caps_reports_no_cap() -> None:
    long = adr(AFTER, max(CAPS_DEFAULT.values()) + 1)
    assert not [f for f in lint.lint_files([("docs/adr/ADR-099-x.md", long)]) if f.rule == "cap"]


@pytest.mark.blocking
def test_skills_are_read_from_the_skills_folder(tmp_path: Path) -> None:
    (tmp_path / "skills" / "a" / "references").mkdir(parents=True)
    (tmp_path / "skills" / "a" / "SKILL.md").write_text("one\n")
    (tmp_path / "skills" / "a" / "references" / "r.md").write_text("two\n")
    (tmp_path / "skills" / "a" / "LICENSE").write_text("three\n")
    found = vault.read_skills(tmp_path, index=False)
    assert found == [("skills/a/SKILL.md", "one\n"), ("skills/a/references/r.md", "two\n")]
    assert vault.read_skills(tmp_path / "missing", index=False) == []


def write_tree(tmp_path: Path, since: str | None) -> Path:
    base = tmp_path / "repo"
    (base / "docs" / "adr").mkdir(parents=True)
    (base / "skills" / "a").mkdir(parents=True)
    table = "" if since is None else f'[caps]\nsince = "{since}"\n'
    lint_table = '[lint]\nroots = ["docs"]\nexempt = []\nskip_dirs = []\n'
    (base / "kgme.toml").write_text(lint_table + table)
    return base


def run_cli(base: Path, monkeypatch, capsys, *extra: str) -> tuple[int, list[str]]:
    real = config.read_config
    monkeypatch.setattr(config, "read_config", lambda path=None: real(base / "kgme.toml"))
    code = cli.main(["lint", "--base", str(base), "--all", *extra])
    return code, capsys.readouterr().out.splitlines()


@pytest.mark.blocking
def test_the_cli_blocks_an_adr_and_an_uncommitted_skill(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path, SINCE.isoformat())
    caps = read_caps(config.read_config(base / "kgme.toml"))
    fields = "status: accepted\ntier: 2\nsource: stated\nauthor: human\nsupersedes: []\n"
    text = adr(AFTER, caps.limits["adr"] + 1).replace("---\nx", fields + "---\nx")
    assert counted_length(text) == caps.limits["adr"] + 1
    (base / "docs" / "adr" / "ADR-099-x.md").write_text(text)
    (base / "skills" / "a" / "SKILL.md").write_text("s" * (caps.limits["skill"] + 1))
    code, out = run_cli(base, monkeypatch, capsys)
    assert code == 1
    blocking = [line for line in out if "[blocking]" in line]
    assert len(blocking) == 2 and blocking[0].startswith("docs/adr/ADR-099-x.md: cap [blocking]")
    assert blocking[1].startswith("skills/a/SKILL.md: cap [blocking]")
    code, quiet = run_cli(base, monkeypatch, capsys, "--quiet")
    assert code == 1 and quiet[-1] == out[-1]
    assert "docs/adr/ADR-099-x.md: cap [blocking]" in "\n".join(quiet)
    assert all("[blocking]" in line for line in quiet[:-1])


@pytest.mark.blocking
def test_the_cli_without_a_table_never_blocks_on_a_cap(tmp_path: Path, monkeypatch, capsys) -> None:
    base = write_tree(tmp_path, None)
    (base / "skills" / "a" / "SKILL.md").write_text("s" * (CAPS_DEFAULT["skill"] + 1))
    code, out = run_cli(base, monkeypatch, capsys)
    assert code == 0 and not [line for line in out if ": cap [blocking]" in line]
    assert any(line.startswith("skills/a/SKILL.md: cap [advisory]") for line in out)
    code, quiet = run_cli(base, monkeypatch, capsys, "--quiet")
    assert quiet == [out[-1]]


@pytest.mark.blocking
def test_a_skill_moved_after_since_keeps_its_first_date(tmp_path: Path) -> None:
    caps = read_caps({"caps": {"since": SINCE}})
    text = "s" * (caps.limits["skill"] + 1)
    (tmp_path / "skills" / "old").mkdir(parents=True)
    (tmp_path / "skills" / "old" / "SKILL.md").write_text(text)
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "skills/old/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "old", when=BEFORE)
    (tmp_path / "skills" / "moved").mkdir()
    git(tmp_path, "mv", "skills/old/SKILL.md", "skills/moved/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "move", when=AFTER)
    created = vault.read_skill_created(tmp_path)
    assert created.get("skills/moved/SKILL.md") == datetime.fromisoformat(BEFORE)
    files = [("skills/moved/SKILL.md", text)]
    now = datetime.now(UTC)
    assert cap_findings_at(files, caps, created, now) == [("skills/moved/SKILL.md", "advisory")]


@pytest.mark.blocking
def test_a_failed_dating_call_in_a_checkout_exits_2_with_gits_message(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path, SINCE.isoformat())
    (base / "skills" / "a" / "SKILL.md").write_text("s" * (CAPS_DEFAULT["skill"] + 1))
    git(base, "init", "-q")
    git(base, "add", "kgme.toml", "skills/a/SKILL.md")
    git(base, "commit", "-q", "-m", "one", when=BEFORE)
    said = "fatal: bad object refs/heads/main"
    real = subprocess.run

    def failing(command, *args, **kwargs):
        if isinstance(command, list) and "log" in command and "skills" in command:
            return subprocess.CompletedProcess(command, 128, b"", said.encode() + b"\n")
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", failing)
    read = config.read_config
    monkeypatch.setattr(config, "read_config", lambda path=None: read(base / "kgme.toml"))
    code = cli.main(["lint", "--base", str(base), "--all"])
    assert code == 2
    assert said in capsys.readouterr().err


def handoff_text(body: int) -> str:
    head = (
        "---\nid: HANDOFF-0999\ntype: handoff\ncreated: " + AFTER + "\nfrom: michou\n"
        "to: claude-code\ntier: 2\nstatus: done\ndepends_on: []\n"
        "completed: " + AFTER + "\nreport: docs/audit/2026-12-14-x.md\n---\n"
    )
    return head + "x" * (body - 1) + "\n"


@pytest.mark.blocking
def test_a_handoff_cap_counts_the_body_and_a_file_without_frontmatter_counts_whole(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    base = write_tree(tmp_path, SINCE.isoformat())
    (base / "docs" / "handoff").mkdir()
    limit = read_caps(config.read_config(base / "kgme.toml")).limits["handoff"]
    target = base / "docs" / "handoff" / "2026-12-11-x.md"
    target.write_text(handoff_text(limit))
    assert len(target.read_text()) > limit
    _, out = run_cli(base, monkeypatch, capsys)
    assert not [line for line in out if ": cap [" in line]
    target.write_text(handoff_text(limit + 1))
    _, out = run_cli(base, monkeypatch, capsys)
    caps = [line for line in out if ": cap [" in line]
    assert caps == [
        f"docs/handoff/2026-12-11-x.md: cap [blocking] {limit + 1} characters, "
        f"over the handoff cap of {limit}"
    ]
    target.write_text("x" * limit + "\n")
    _, out = run_cli(base, monkeypatch, capsys)
    assert [line for line in out if ": cap [" in line] == [
        f"docs/handoff/2026-12-11-x.md: cap [advisory] {limit + 1} characters, "
        f"over the handoff cap of {limit}"
    ]


@pytest.mark.blocking
def test_a_half_similar_skill_added_as_another_is_deleted_keeps_its_own_date(
    tmp_path: Path,
) -> None:
    lines = [f"line {n:02d} " + "s" * 60 for n in range(20)]
    (tmp_path / "skills" / "old").mkdir(parents=True)
    (tmp_path / "skills" / "old" / "SKILL.md").write_text("\n".join(lines) + "\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "skills/old/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "old", when=BEFORE)
    half = lines[:12] + [f"other {n:02d} " + "t" * 60 for n in range(8)]
    (tmp_path / "skills" / "other").mkdir()
    (tmp_path / "skills" / "other" / "SKILL.md").write_text("\n".join(half) + "\n")
    git(tmp_path, "rm", "-q", "skills/old/SKILL.md")
    git(tmp_path, "add", "skills/other/SKILL.md")
    git(tmp_path, "commit", "-q", "-m", "swap", when=AFTER)
    created = vault.read_skill_created(tmp_path)
    assert created["skills/other/SKILL.md"] == datetime.fromisoformat(AFTER)
    assert vault.RENAME_SIMILARITY == 90
    (tmp_path / "skills" / "kept").mkdir()
    git(tmp_path, "mv", "skills/other/SKILL.md", "skills/kept/SKILL.md")
    near = half[:19] + ["moved " + "u" * 60]
    (tmp_path / "skills" / "kept" / "SKILL.md").write_text("\n".join(near) + "\n")
    git(tmp_path, "add", "skills/kept/SKILL.md")
    later = (SINCE + timedelta(days=12)).isoformat() + "T09:00:00-08:00"
    git(tmp_path, "commit", "-q", "-m", "near move", when=later)
    created = vault.read_skill_created(tmp_path)
    assert created["skills/kept/SKILL.md"] == datetime.fromisoformat(AFTER)
