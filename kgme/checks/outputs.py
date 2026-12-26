from collections.abc import Collection, Iterable, Mapping
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from kgme import loop_outputs
from kgme.checks.change import Finding
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "outputs-delivered"
SECTION = "Outputs"
MAY_BE_EMPTY = "__init__.py"
NEVER_TRACKED = "logs/scratch/"


def check_outputs(
    handoff: str,
    files: Mapping[str, bytes],
    changed: Collection[str],
    allowed: Iterable[Allowed] = ALLOWED,
) -> list[Finding]:
    entries = loop_outputs.parse_outputs(handoff)
    if not entries:
        return [Finding(CHECK, "", 1, SECTION, "the handoff names no Outputs")]
    found: list[Finding] = []
    for entry in entries:
        if f"{entry.rstrip('/')}/".startswith(NEVER_TRACKED):
            continue
        if "*" in entry or is_folder(entry, files):
            found += check_folder(entry, files, changed)
        elif entry not in files:
            found.append(Finding(CHECK, entry, 1, SECTION, "missing"))
        elif is_empty(entry, files):
            found.append(Finding(CHECK, entry, 1, SECTION, "empty"))
    return without_allowed(dict.fromkeys(found), allowed)


def is_folder(entry: str, files: Mapping[str, bytes]) -> bool:
    if entry in files:
        return False
    prefix = entry.rstrip("/") + "/"
    return entry.endswith("/") or any(path.startswith(prefix) for path in files)


def is_empty(path: str, files: Mapping[str, bytes]) -> bool:
    return not files[path].strip() and PurePosixPath(path).name != MAY_BE_EMPTY


def check_folder(entry: str, files: Mapping[str, bytes], changed: Collection[str]) -> list[Finding]:
    prefix = entry.rstrip("/") + "/"
    held = [
        path
        for path in sorted(changed)
        if path in files and (path.startswith(prefix) or fnmatchcase(path, entry))
    ]
    found = [Finding(CHECK, p, 1, SECTION, "empty") for p in held if is_empty(p, files)]
    if not any(files[path].strip() for path in held):
        found.append(Finding(CHECK, entry, 1, SECTION, "the diff puts no file with content here"))
    return found
