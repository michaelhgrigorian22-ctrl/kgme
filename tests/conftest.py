"""Shared pytest setup.

Purpose: a suite run from under a conductor (a `kgme` command Hermes started, HANDOFF-0073)
inherits `KGME_CONDUCTOR`, which marks the summaries the event writers produce; every test
starts without it, and the tests of the mark set it themselves.
Inputs: the process environment.
Outputs: none.
Side effects: `KGME_CONDUCTOR` unset for each test, restored after it.
"""

from pathlib import Path

import pytest

from kgme import config as kgme_config
from kgme import crew_cost, crew_io

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "config.toml"


def pytest_configure(config: pytest.Config) -> None:
    kgme_config.config_path = lambda: FIXTURE


@pytest.fixture(autouse=True)
def _no_conductor(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KGME_CONDUCTOR", raising=False)


@pytest.fixture(autouse=True)
def _mains_power(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(crew_io, "read_power", lambda: crew_cost.Power(False, None))
