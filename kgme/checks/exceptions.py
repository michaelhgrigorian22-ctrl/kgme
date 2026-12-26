from collections.abc import Iterable
from dataclasses import dataclass

from kgme.checks.change import Finding

WHOLE_FILE = "*"


@dataclass(frozen=True)
class Allowed:
    name: str
    check: str
    path: str
    where: str
    reason: str

    def covers(self, finding: Finding) -> bool:
        same = self.check == finding.check and self.path == finding.path
        return same and self.where in (WHOLE_FILE, finding.where)


ALLOWED = (
    Allowed(
        "live-config-module",
        "live-state",
        "tests/test_live_config.py",
        WHOLE_FILE,
        "the one module that checks the real kgme.toml and its reader page",
    ),
)


def without_allowed(
    findings: Iterable[Finding], allowed: Iterable[Allowed] = ALLOWED
) -> list[Finding]:
    entries = tuple(allowed)
    return [f for f in findings if not any(entry.covers(f) for entry in entries)]
