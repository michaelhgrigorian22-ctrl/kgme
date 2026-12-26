import ast
from collections.abc import Iterable

from kgme.checks import syntax
from kgme.checks.change import Change, Finding, Spot, scan_python, spot
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed
from kgme.checks.places import Places, joined

CHECK = "live-state"
LIVE_FILES = ("kgme.toml",)
LIVE_FOLDERS = ("logs/ledger", "docs/readers")
OPENS = ("read_text", "read_bytes", "open", "iterdir")
GLOBS = ("glob", "rglob")
READERS = ("read", "load", "copy", "open")
LEDGER_DIRS_POSITION = {
    "kgme.ledger.read": 0,
    "kgme.ledger.read_page": 0,
    "kgme.ledger.append": 1,
    "kgme.ledger.open_intents": 1,
    "kgme.ledger.read_ok_intents": 1,
}
TEXT = "a test that opens live state: "


def check_live_state(diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED) -> list[Finding]:
    found = [
        finding
        for change in diff
        if change.is_test
        for finding in scan_python(change, CHECK, lambda tree, p=change.path: scan(tree, p))
    ]
    return without_allowed(found, allowed)


def is_live(place: str) -> bool:
    folder = any(place == f or place.startswith(f + "/") for f in LIVE_FOLDERS)
    return folder or place in LIVE_FILES


def scan(tree: syntax.Tree, path: str) -> list[Spot]:
    places = Places(tree, path)
    found = []
    for node in ast.walk(tree.root):
        if isinstance(node, ast.Call):
            opened = opened_by(tree, places, node)
        elif isinstance(node, ast.Lambda):
            opened = places.of(node.body)
        else:
            continue
        live = sorted(place for place in opened if is_live(place))
        if live:
            found.append(spot(tree, node, TEXT + ", ".join(live)))
    return sorted(found, key=lambda s: s.start)


def opened_by(tree: syntax.Tree, places: Places, call: ast.Call) -> set[str]:
    name = syntax.called(tree, call)
    if name in LEDGER_DIRS_POSITION:
        position = LEDGER_DIRS_POSITION[name]
        given = syntax.keywords(call)
        if len(call.args) <= position and "dirs" not in given and None not in given:
            return {"logs/ledger"}
    method = syntax.last_name(call)
    found: set[str] = set()
    if isinstance(call.func, ast.Attribute):
        held = places.of(call.func.value)
        if method in OPENS:
            found |= held
        elif method in GLOBS and call.args:
            found |= joined(held, places.words(call.args[0]))
    if method.startswith(READERS):
        values = [*call.args, *(item.value for item in call.keywords)]
        found |= set().union(*(places.of(value) for value in values))
        if method == "open" and call.args and isinstance(call.func, ast.Name):
            found |= places.relative(call.args[0])
    return found
