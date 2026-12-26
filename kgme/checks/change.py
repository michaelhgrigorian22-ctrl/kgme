import ast
import difflib
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import cached_property

from kgme.checks import syntax


@dataclass(frozen=True)
class Finding:
    check: str
    path: str
    line: int
    where: str
    text: str
    cls: str = "blocking"

    def row(self) -> str:
        return f"{self.path}:{self.line}: {self.check}: {self.where}: {self.text}"


@dataclass(frozen=True)
class Spot:
    start: int
    end: int
    where: str
    text: str
    source: str


@dataclass(frozen=True)
class Change:
    path: str
    before: str | None
    after: str | None

    @property
    def is_python(self) -> bool:
        return self.after is not None and self.path.endswith(".py")

    @property
    def is_test(self) -> bool:
        return self.path.startswith("tests/")

    @cached_property
    def added(self) -> frozenset[int]:
        new = syntax.split_lines(self.after or "")
        if self.before is None:
            return frozenset(range(1, len(new) + 1))
        old = syntax.split_lines(self.before)
        matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
        found: set[int] = set()
        for tag, _, _, start, end in matcher.get_opcodes():
            if tag in ("insert", "replace"):
                found.update(range(start + 1, end + 1))
        return frozenset(found)

    def touches(self, start: int, end: int) -> bool:
        return any(line in self.added for line in range(start, end + 1))


Scan = Callable[[syntax.Tree], list[Spot]]


def spot(tree: syntax.Tree, node: ast.expr | ast.stmt, text: str) -> Spot:
    return Spot(
        node.lineno,
        node.end_lineno or node.lineno,
        syntax.qualname(tree, node),
        text,
        syntax.shape(node),
    )


def new_spots(change: Change, after: Iterable[Spot], before: Iterable[Spot]) -> list[Spot]:
    held = Counter((s.text, s.source) for s in before)
    found = []
    for item in after:
        key = (item.text, item.source)
        if change.touches(item.start, item.end):
            found.append(item)
        elif held[key]:
            held[key] -= 1
        else:
            found.append(item)
    return found


def scan_python(change: Change, check: str, scan: Scan) -> list[Finding]:
    if not change.is_python:
        return []
    try:
        after = scan(syntax.parse(change.after or ""))
    except (SyntaxError, ValueError) as error:
        return [Finding(check, change.path, 1, "<module>", f"not readable as Python: {error}")]
    try:
        before = [] if change.before is None else scan(syntax.parse(change.before))
    except (SyntaxError, ValueError):
        before = []
    return [
        Finding(check, change.path, s.start, s.where, s.text, class_of(change, s))
        for s in new_spots(change, after, before)
    ]


def class_of(change: Change, found: Spot) -> str:
    return "blocking" if change.touches(found.start, found.end) else "advisory"
