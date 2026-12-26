import ast
from collections.abc import Iterable, Mapping, Sequence

from kgme.checks import syntax
from kgme.checks.change import Change, Finding, Spot, scan_python, spot
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "outcome-intent"
BUILDER = "make_event"
UNNAMED = "an outcome that names no intent in ref"
NOT_AN_INTENT = "an outcome whose ref is not an intent"


def check_events(events: Sequence[Mapping[str, object]], path: str = "ledger") -> list[Finding]:
    kinds = {event.get("id"): event.get("kind") for event in events}
    found = []
    for line, event in enumerate(events, start=1):
        if event.get("kind") != "outcome":
            continue
        where = str(event.get("id") or "no id")
        ref = event.get("ref")
        if not ref:
            found.append(Finding(CHECK, path, line, where, UNNAMED))
        elif kinds.get(ref, "intent") != "intent":
            found.append(Finding(CHECK, path, line, where, NOT_AN_INTENT))
    return found


def check_outcome_calls(
    diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED
) -> list[Finding]:
    code = [change for change in diff if not change.is_test]
    found = [f for change in code for f in scan_python(change, CHECK, scan)]
    return without_allowed(found, allowed)


def scan(tree: syntax.Tree) -> list[Spot]:
    found = []
    for call in syntax.calls(tree.root):
        given = syntax.keywords(call)
        kind = given.get("kind")
        if syntax.last_name(call) != BUILDER or not isinstance(kind, ast.Constant):
            continue
        ref = given.get("ref")
        unnamed = syntax.is_constant(ref, None) or (ref is None and None not in given)
        if kind.value == "outcome" and unnamed:
            found.append(spot(tree, call, UNNAMED))
    return found
