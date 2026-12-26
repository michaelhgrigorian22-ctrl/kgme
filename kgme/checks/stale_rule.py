import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath

from kgme.checks.change import Finding
from kgme.frontmatter import parse_frontmatter

CHECK = "stale-rule"
BOOT_FILES = ("CLAUDE.md", "AGENTS.md", "README.md", "kgme.toml")
BOOT_FOLDERS = ("docs/readers/", "skills/", "roles/", "agents/", "control/hermes/")
HANDOFFS = "docs/handoff/"
CLOSED_FOLDERS = ("done", "archive", "proposed")
TEXT_SUFFIXES = (".md", ".toml", ".txt", ".yaml", ".yml")
GAP = r"(?:[\s#>])+"
MIN_CHARS = 4


@dataclass(frozen=True)
class Replaced:
    key: str
    pattern: str


def compiled(pattern: str) -> re.Pattern[str]:
    return re.compile(GAP.join(pattern.split()), re.IGNORECASE | re.MULTILINE)


def pattern_problem(pattern: str) -> str:
    if len(pattern.strip()) < MIN_CHARS:
        return f"the pattern is under {MIN_CHARS} characters"
    if "`" in pattern or not pattern.isprintable():
        return "the pattern is one printable line with no backtick; write . for a backtick"
    try:
        found = compiled(pattern)
    except (re.error, RecursionError, OverflowError) as error:
        return f"the pattern is not a regular expression: {error}"
    return "the pattern matches an empty line" if found.search("") else ""


def is_open(text: str) -> bool:
    try:
        return parse_frontmatter(text)[0].get("status") == "open"
    except ValueError:
        return True


def is_booted(path: str) -> bool:
    if path in BOOT_FILES:
        return True
    if PurePosixPath(path).suffix not in TEXT_SUFFIXES:
        return False
    if path.startswith(HANDOFFS):
        return not set(PurePosixPath(path).parts[2:-1]) & set(CLOSED_FOLDERS)
    return path.startswith(BOOT_FOLDERS)


def is_searched(path: str, text: str) -> bool:
    return is_booted(path) and (not path.startswith(HANDOFFS) or is_open(text))


def check_stale_rules(
    files: Iterable[tuple[str, str]], replaced: Iterable[Replaced]
) -> list[Finding]:
    patterns = [(item.key, compiled(item.pattern)) for item in replaced]
    found = []
    for path, text in files:
        if not patterns or not is_searched(path, text):
            continue
        for key, pattern in patterns:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                said = " ".join(match[0].split())[:80]
                found.append(Finding(CHECK, path, line, key, f"replaced wording: {said}"))
    return sorted(found, key=lambda f: (f.path, f.line, f.where))
