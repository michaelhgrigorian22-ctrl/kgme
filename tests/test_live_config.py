import copy
import json
import re
import tomllib
from pathlib import Path

import pytest

from kgme import classes, cli, coherence, config, lint, paths, policy, toolbox, vault

ROOT = paths.root()
COMPLETED = "coherence-completed"
LIVE = ROOT / "kgme.toml"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "config.toml"
SETTINGS_FILE = ROOT / ".claude" / "settings.json"
GUARDED = ("control", ".claude", "kgme.toml")
CODEX_BUILDER = ROOT / "control" / "policy" / "profiles" / "codex-builder.toml"
SERVED = re.compile(r"served by \S.*? \(response \d{4}-\d{2}-\d{2}\)")
POLICY = re.compile(r"Nous policy (\d{4}-\d{2}-\d{2})")


def read_toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def kind(value: object) -> str:
    number = isinstance(value, int | float) and not isinstance(value, bool)
    return "number" if number else type(value).__name__


def shape_findings(live: dict, fixture: dict, where: str = "") -> list[str]:
    found = []
    for key, value in fixture.items():
        name = f"{where}{key}"
        if key not in live:
            found.append(f"{name} is missing")
        elif isinstance(value, dict) and isinstance(live[key], dict):
            found += shape_findings(live[key], value, f"{name}.")
        elif kind(live[key]) != kind(value):
            found.append(f"{name} is {kind(live[key])}, not {kind(value)}")
    return found


def leaves(table: dict, where: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
    found = []
    for key, value in table.items():
        found += leaves(value, (*where, key)) if isinstance(value, dict) else [(*where, key)]
    return found


def parent_of(table: dict, keys: tuple[str, ...]) -> dict:
    for key in keys[:-1]:
        table = table[key]
    return table


def edit_rule(entry: str) -> str:
    """The `Edit(...)` deny a human path needs: a file or glob as written, a folder with `/**`."""
    is_file = "*" in entry or Path(entry).suffix != ""  # `.claude` is a folder: no suffix
    return f"Edit(/{entry})" if is_file else f"Edit(/{entry}/**)"


def live_candidates(settings: dict, rows: list) -> set[str]:
    providers = settings.get("providers", {})
    models = settings.get("models", {})
    found = {str(m) for m in providers.get("nous_tier2") or [] if isinstance(m, str)}
    found |= {r.name for r in rows if r.cells["kind"] == "model"}
    for key, value in models.items():
        stem = key.removesuffix("_provider")
        if key.endswith("_provider") and value == "nous" and isinstance(models.get(stem), str):
            found.add(models[stem])
    return found


@pytest.mark.blocking
def test_the_live_file_has_every_table_and_key_of_the_fixture_each_of_its_type() -> None:
    assert LIVE.is_file()
    assert shape_findings(read_toml(LIVE), read_toml(FIXTURE)) == []


@pytest.mark.blocking
def test_a_copy_with_any_one_key_removed_fails_and_names_the_key() -> None:
    live = read_toml(LIVE)
    fixture = read_toml(FIXTURE)
    for keys in leaves(fixture):
        bad = copy.deepcopy(live)
        del parent_of(bad, keys)[keys[-1]]
        assert shape_findings(bad, fixture) == [f"{'.'.join(keys)} is missing"]
    for table in fixture:
        bad = {k: v for k, v in live.items() if k != table}
        assert shape_findings(bad, fixture) == [f"{table} is missing"]


@pytest.mark.blocking
def test_a_copy_with_any_one_value_of_another_type_fails_and_names_the_key() -> None:
    live = read_toml(LIVE)
    fixture = read_toml(FIXTURE)
    for keys in leaves(fixture):
        bad = copy.deepcopy(live)
        held = parent_of(bad, keys)
        held[keys[-1]] = "" if isinstance(held[keys[-1]], list) else []
        found = shape_findings(bad, fixture)
        assert len(found) == 1 and found[0].startswith(f"{'.'.join(keys)} is ")


@pytest.mark.blocking
def test_a_copy_with_the_reviewer_changed_and_closed_set_passes() -> None:
    live = read_toml(LIVE)
    live["models"]["reviewer"] = "another-reviewer-model"
    live["tracks"]["design"]["closed"] = "ADR-033"
    assert shape_findings(live, read_toml(FIXTURE)) == []


@pytest.mark.blocking
def test_a_copy_with_any_number_written_as_the_other_kind_of_number_passes() -> None:
    live = read_toml(LIVE)
    fixture = read_toml(FIXTURE)
    numbers = 0
    for keys in leaves(fixture):
        held = parent_of(live, keys)
        value = held[keys[-1]]
        if isinstance(value, int | float) and not isinstance(value, bool):
            held[keys[-1]] = value + 0.5 if isinstance(value, int) else int(value)
            numbers += 1
    assert numbers and shape_findings(live, fixture) == []
    held = parent_of(live, ("sessions", "max_turns"))
    held["max_turns"] = True
    assert shape_findings(live, fixture) == ["sessions.max_turns is bool, not number"]


@pytest.mark.advisory
def test_models_table_in_reader_matches_config() -> None:
    """The reader and kgme.toml are kept in sync by hand; this notices drift (advisory)."""
    reader = Path(ROOT, "docs", "readers", "review-loop.md").read_text()
    models = read_toml(LIVE)["models"]
    for key in ("reviewer_alternate", "arbiter"):
        assert f"`{models[key]}`" in reader


@pytest.mark.blocking
def test_no_secret_shaped_values_in_config() -> None:
    text = LIVE.read_text()
    for needle in ("sk-", "Bearer ", "password", "token="):
        assert needle not in text


@pytest.mark.blocking
def test_every_live_human_path_has_its_edit_deny() -> None:
    deny = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))["permissions"]["deny"]
    human = read_toml(LIVE)["hooks"]["human_paths"]
    missing = [edit_rule(entry) for entry in human if edit_rule(entry) not in deny]
    assert missing == [], missing
    assert [entry for entry in GUARDED if entry not in human] == []


@pytest.mark.blocking
def test_the_codex_builder_profile_is_the_design_lanes() -> None:
    """HANDOFF-0042 §3: the builder's read paths are `kgme.toml [tracks.design] lanes` and its
    write paths the lanes plus `logs/scratch/`, so the profile and the merge gate cannot drift."""
    lanes = list(read_toml(LIVE)["tracks"]["design"]["lanes"])
    builder = policy.read_manifest(CODEX_BUILDER)
    assert list(builder.read_paths) == lanes
    assert list(builder.write_paths) == [*lanes, "logs/scratch/"]


@pytest.mark.blocking
def test_the_real_vault_and_docs_carry_no_blocking_finding() -> None:
    """With the registered tracks (schema v1.6, HANDOFF-0042): every current file under the
    track folders passes unchanged."""
    full = read_toml(LIVE)
    settings = full["lint"]
    # the commit's files, as `kgme lint` reads them by default: an untracked file on this
    # machine must not turn `make check` red (HANDOFF-0042 review cycle 1 F1)
    notes, _ = vault.read_commit_notes(
        [paths.resolve(r) for r in settings["roots"]],
        [paths.resolve(p) for p in settings["exempt"]],
        tuple(settings["skip_dirs"]),
        paths.root(),
    )
    findings = lint.lint_files(notes, lint.read_tracks(full))
    blocking = [f.line() for f in findings if f.cls == "blocking"]
    assert blocking == [], "\n".join(blocking)
    assert len(notes) > 50


@pytest.fixture
def live_settings(monkeypatch: pytest.MonkeyPatch) -> dict:
    monkeypatch.setattr(config, "config_path", lambda: LIVE)
    return config.read_config()


@pytest.mark.blocking
def test_kgme_lint_passes_on_the_real_tree_under_the_live_file(live_settings: dict) -> None:
    assert live_settings == read_toml(LIVE)
    assert cli.main(["lint"]) == 0


@pytest.mark.advisory
def test_the_whole_tree_is_coherent(live_settings: dict) -> None:
    """Review cycle 1 F6: the full scope, open handoffs included, with no exclusion."""
    found = coherence.check_tree(*vault.read_coherence_inputs(ROOT))
    assert [f.line() for f in found if f.rule != COMPLETED] == []
    # `completed:` against the PASS review is advisory by design: history differs (HANDOFF-0060 §4)
    assert {f.cls for f in found if f.rule == COMPLETED} <= {"advisory"}


@pytest.mark.blocking
def test_live_file_every_tier2_nous_id_carries_the_full_evidence() -> None:
    settings = read_toml(LIVE)
    rows = toolbox.parse_rows((ROOT / toolbox.REGISTRY).read_text(encoding="utf-8"))[0]
    providers = settings.get("providers", {})
    listed = providers.get("nous_tier2") or []
    for model in sorted(live_candidates(settings, rows)):
        if classes.read_class(settings, "nous", model, rows) != "tier2":
            continue
        assert model in listed
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(providers.get("nous_privacy_mode", "")))
        matching = [r for r in rows if r.name == model and r.cells["kind"] == "model"]
        assert matching
        cell = matching[0].cells["for"]
        assert SERVED.search(cell)
        dated = POLICY.search(cell)
        assert dated and dated.group(1) == providers.get("nous_policy")
