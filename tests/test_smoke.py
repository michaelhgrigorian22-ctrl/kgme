"""Smoke tests for HANDOFF-0025: the package imports, paths derive from the root, the CLI maps.

Purpose: keep `make check` meaningful before the first real module lands. Every test carries
an ADR-016 class marker, as ADR-016 requires of every test under `tests/`.
Inputs: the repository as checked out.
Outputs: pytest assertions.
Side effects: none. `read_config` reads `kgme.toml`; nothing is written.
"""

from pathlib import Path

import pytest

from kgme import cli, config, paths

SETTINGS = config.read_config()
CHECK_LINE = (
    "\tuv run python -P -m kgme.gate_run $(if $(GATE_SCOPE),--scope $(GATE_SCOPE)) "
    '-- pytest -q tests -m "not agents" --ignore-glob="tests/test_design_*.py"'
)


@pytest.mark.blocking
def test_root_holds_config_and_package() -> None:
    root = paths.root()
    assert config.config_path().is_file()
    assert (root / "kgme" / "__init__.py").is_file()


@pytest.mark.blocking
def test_make_check_runs_the_tests_by_this_exact_line() -> None:
    text = (paths.root() / "Makefile").read_text(encoding="utf-8")
    recipe = text.partition("\ncheck:\n")[2].partition("\n\n")[0]
    assert [ln for ln in recipe.splitlines() if "pytest" in ln] == [CHECK_LINE]


@pytest.mark.blocking
def test_paths_are_absolute_and_under_root() -> None:
    for path in (
        paths.vault(SETTINGS),
        paths.ledger_dir(SETTINGS),
        paths.trace_dir(SETTINGS),
        paths.scratch_dir(SETTINGS),
    ):
        assert path.is_absolute()
        assert path.is_relative_to(paths.root())


@pytest.mark.blocking
def test_paths_module_is_pure() -> None:
    """ADR-015: logic imports nothing from the effects layer."""
    source = Path(paths.__file__).read_text()
    assert "import tomllib" not in source
    assert "open(" not in source
    assert "from kgme import config" not in source


def check_config_sections(settings: dict) -> None:
    assert set(settings) >= {"paths", "cockpit", "clean", "hooks", "models"}
    reviewer = settings["models"].get("reviewer")
    assert isinstance(reviewer, str) and reviewer.strip()
    assert "Read" in settings["hooks"]["read_only_tools"]


def settings_with_reviewer(reviewer: str | None) -> dict:
    models = {key: value for key, value in SETTINGS["models"].items() if key != "reviewer"}
    if reviewer is not None:
        models["reviewer"] = reviewer
    return {**SETTINGS, "models": models}


@pytest.mark.blocking
def test_config_has_every_section_phase_1_reads() -> None:
    check_config_sections(SETTINGS)


@pytest.mark.blocking
def test_config_check_takes_any_reviewer_and_refuses_none() -> None:
    check_config_sections(settings_with_reviewer("claude-some-other-model"))
    for reviewer in ("", "  ", None):
        settings = settings_with_reviewer(reviewer)
        with pytest.raises(AssertionError):
            check_config_sections(settings)


@pytest.mark.blocking
def test_tier1_paths_are_absolute_after_resolution() -> None:
    for path in paths.tier1_paths(SETTINGS):
        assert path.is_absolute()


@pytest.mark.blocking
def test_cli_lists_eighteen_subcommands() -> None:
    names = set(cli.build_parser()._subparsers._group_actions[0].choices)
    assert names == {
        "atlas",
        "merge",
        "approve",
        "session",
        "brief",
        "capture",
        "clean",
        "daily",
        "lint",
        "review",
        "cockpit",
        "ledger",
        "sync",
        "loop",  # HANDOFF-0043
        "workspace",  # HANDOFF-0048
        "crew",  # HANDOFF-0048
        "skills",  # HANDOFF-0048
        "agent",  # HANDOFF-0071
    }
    assert cli.NOT_BUILT == {}, "every declared subcommand is built (HANDOFF-0037 the last)"
