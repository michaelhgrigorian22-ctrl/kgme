import re

import pytest

from kgme import merge, merge_rules, paths

pytestmark = pytest.mark.blocking

ROOT = paths.root()
SUITES = (
    "tests/test_design_precision.py",
    "tests/test_design_sprites.py",
    "tests/test_design_contrast.py",
    "tests/test_design_station.py",
)
LANES = ["docs/design/", "tests/test_design_*.py"]


def read_target(name: str) -> list[str]:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    found = re.search(rf"(?m)^{re.escape(name)}:.*\n((?:\t.*\n?)*)", text)
    assert found, f"the Makefile has no {name} target"
    return [ln.strip() for ln in found.group(1).splitlines()]


def test_check_leaves_the_design_suites_out():
    lines = [ln for ln in read_target("check") if "pytest" in ln]
    assert len(lines) == 1
    assert '--ignore-glob="tests/test_design_*.py"' in lines[0]


def test_check_design_runs_the_four_suites_and_nothing_else():
    lines = [ln for ln in read_target("check-design") if "pytest" in ln]
    assert len(lines) == 1
    named = sorted(w for w in lines[0].split() if w.startswith("tests/"))
    assert named == sorted(SUITES)


def test_read_closed():
    assert merge_rules.read_closed({}, "design") == ""
    assert merge_rules.read_closed({"tracks": {"design": {"lanes": LANES}}}, "design") == ""
    closed = {"tracks": {"design": {"lanes": LANES, "closed": "ADR-033"}}}
    assert merge_rules.read_closed(closed, "design") == "ADR-033"


def write_tripwires(monkeypatch, calls: list[str]) -> None:
    def tripped(name):
        def record(*_args, **_kwargs):
            calls.append(name)
            raise AssertionError(f"{name} ran on a closed track")

        return record

    monkeypatch.setattr(merge.ledger, "read_main_checkout", tripped("read_main_checkout"))
    monkeypatch.setattr(merge, "read_heads", tripped("read_heads"))
    monkeypatch.setattr(merge, "run_trial", tripped("run_trial"))


def test_merge_refuses_a_closed_track(tmp_path, monkeypatch, capsys):
    calls: list[str] = []
    write_tripwires(monkeypatch, calls)
    settings = {"tracks": {"design": {"lanes": LANES, "closed": "ADR-033"}}}
    assert merge.run_merge(tmp_path, settings, "design") == 2
    assert merge.run_merge(tmp_path, settings, "design", dry_run=True) == 2
    out, err = capsys.readouterr()
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 2 and lines[0] == lines[1]
    assert "closed" in lines[0] and "ADR-033" in lines[0]
    assert calls == []


def test_merge_path_unchanged_without_closed(tmp_path, monkeypatch, capsys):
    calls: list[str] = []

    def heads(main, track):
        calls.append(track)
        return "", "", 0

    monkeypatch.setattr(merge.ledger, "read_main_checkout", lambda base: base)
    monkeypatch.setattr(merge, "read_heads", heads)
    monkeypatch.setattr(merge.ledger, "read_base_dirs", lambda settings, main: None)
    monkeypatch.setattr(merge.ledger, "open_intents", lambda job, dirs: [])
    settings = {"tracks": {"design": {"lanes": LANES}}}
    assert merge.run_merge(tmp_path, settings, "design") == 0
    assert calls == ["design"]
    assert "nothing to do" in capsys.readouterr().out
