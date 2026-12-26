from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from kgme.checks import comments, intents, live_state, patch_io, situations, unsafe_calls
from kgme.checks.change import Change, Finding

REFUSED = 2
CHECKS: tuple[tuple[str, Callable[[Sequence[Change]], list[Finding]]], ...] = (
    (unsafe_calls.CHECK, unsafe_calls.check_unsafe_calls),
    (live_state.CHECK, live_state.check_live_state),
    (intents.CHECK, intents.check_outcome_calls),
    (comments.CHECK, comments.check_comments),
    (situations.CHECK, situations.check_situations),
)
ADVISORY: tuple[str, ...] = (comments.CHECK, situations.CHECK)


@dataclass(frozen=True)
class Checked:
    refusals: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def lines(self) -> list[str]:
        found = [*self.refusals, *(f"advisory: {line}" for line in self.warnings)]
        if self.refusals:
            found.append(
                f"kgme review: refused by the checks, {len(self.refusals)} finding(s); "
                "no reviewer starts, and no cycle is counted"
            )
        return found


def check_changes(changes: Sequence[Change]) -> Checked:
    refusals: list[str] = []
    warnings: list[str] = []
    for name, check in CHECKS:
        try:
            found = check(changes)
        except Exception as error:
            refusals.append(f"{name} could not run: {type(error).__name__}: {error}")
            continue
        for finding in found:
            advisory = name in ADVISORY or finding.cls != "blocking"
            (warnings if advisory else refusals).append(finding.row())
    return Checked(tuple(refusals), tuple(warnings))


def read_checked(text: str, tree: Path) -> Checked:
    try:
        changes = patch_io.read_changes(text, tree)
    except Exception as error:
        return Checked((f"the diff could not be read: {type(error).__name__}: {error}",))
    return check_changes(changes)
