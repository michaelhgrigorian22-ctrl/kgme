import ast
import io
import re
import tokenize
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import replace

from kgme.checks import syntax
from kgme.checks.change import Change, Finding, Spot, scan_python, spot
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "no-comment"
HIS_FOLDERS = ("docs/", "memory/")
VENDORED = "vendor"
CODES = r"[A-Z]+[0-9]+(?:\s*,\s*[A-Z]+[0-9]+)*"
TOOL_LINE = re.compile(
    rf"#\s*(?:noqa(?::\s*{CODES})?"
    rf"|ruff:\s*noqa(?::\s*{CODES})?"
    r"|type:\s*ignore(?:\[[\w\s,-]+\])?"
    r"|fmt:\s*(?:skip|off|on)"
    r"|pragma:\s*no cover)\s*"
)
SLASHES = ("//", "/*")
MARKS = {
    ".sh": ("#",),
    ".css": ("/*",),
    **dict.fromkeys((".js", ".mjs", ".ts", ".jsx", ".tsx"), SLASHES),
}
COMMENT = "a comment"
DOCSTRING = "a docstring"
LOOSE_STRING = "a string that stands as a comment"
MOVED = "moved word for word"


def check_comments(diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED) -> list[Finding]:
    found: list[Finding] = []
    judged = [c for c in diff if is_judged(c.path)]
    for change in judged:
        if change.after is None:
            continue
        if change.is_python:
            found += check_python(change)
        else:
            found += check_other(change)
    return without_allowed(mark_moved(judged, found), allowed)


def is_judged(path: str) -> bool:
    return VENDORED not in path.split("/") and not path.startswith(HIS_FOLDERS)


def mark_moved(diff: Iterable[Change], found: Iterable[Finding]) -> list[Finding]:
    gone: Counter[tuple[bool, str]] = Counter()
    written: dict[tuple[str, int, str], list[str]] = defaultdict(list)
    for change in diff:
        gone.update((s.text == COMMENT, s.source) for s in spoken(change.path, change.before))
        for item in spoken(change.path, change.after):
            if change.touches(item.start, item.end):
                written[(change.path, item.start, item.text)].append(item.source)
            else:
                gone[(item.text == COMMENT, item.source)] -= 1
    marked = []
    for finding in found:
        words = written[(finding.path, finding.line, finding.text)]
        said = words.pop(0) if finding.cls == "blocking" and words else ""
        key = (finding.text == COMMENT, said)
        if said and gone[key] > 0:
            gone[key] -= 1
            finding = replace(finding, cls="advisory", text=f"{finding.text}, {MOVED}")
        marked.append(finding)
    return marked


def spoken(path: str, text: str | None) -> list[Spot]:
    if text is None:
        return []
    lines = syntax.split_lines(text)
    if not path.endswith(".py"):
        return [Spot(n, n, "", COMMENT, same_words(lines[n - 1])) for n in other_lines(path, text)]
    try:
        tree = syntax.parse(text)
        comments = [Spot(n, n, "", COMMENT, same_words(said)) for n, said in comment_lines(text)]
    except (tokenize.TokenError, SyntaxError, ValueError):
        return []
    return [*scan_strings(tree), *comments]


def same_words(text: str) -> str:
    return " ".join(text.split())


def check_python(change: Change) -> list[Finding]:
    strings = scan_python(change, CHECK, scan_strings)
    try:
        lines = comment_lines(change.after or "")
        tree = syntax.parse(change.after or "")
    except (tokenize.TokenError, SyntaxError, ValueError):
        return strings
    comments = [
        Finding(CHECK, change.path, line, syntax.where_line(tree, line), COMMENT)
        for line, _ in lines
        if line in change.added
    ]
    return sorted([*strings, *comments], key=lambda f: f.line)


def comment_lines(text: str) -> list[tuple[int, str]]:
    found = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        shebang = token.start == (1, 0) and token.string.startswith("#!")
        if not shebang and not is_tool_line(token.string):
            found.append((token.start[0], token.string))
    return found


def is_tool_line(comment: str) -> bool:
    return all(TOOL_LINE.fullmatch(f"#{part}") for part in comment.split("#")[1:])


def scan_strings(tree: syntax.Tree) -> list[Spot]:
    found = []
    for node in ast.walk(tree.root):
        if not isinstance(node, ast.Expr) or not is_text(node.value):
            continue
        holder = tree.parents[node]
        documented = isinstance(holder, (ast.Module, *syntax.SCOPES))
        first = documented and holder.body[0] is node
        item = spot(tree, node, DOCSTRING if first else LOOSE_STRING)
        if isinstance(node.value, ast.Constant):
            item = replace(item, source=same_words(node.value.value))
        found.append(item)
    return sorted(found, key=lambda s: s.start)


def is_text(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    return isinstance(node, ast.JoinedStr)


def check_other(change: Change) -> list[Finding]:
    return [
        Finding(CHECK, change.path, number, "<file>", COMMENT)
        for number in other_lines(change.path, change.after or "")
        if number in change.added
    ]


def other_lines(path: str, text: str) -> list[int]:
    marks = next((m for suffix, m in MARKS.items() if path.endswith(suffix)), ())
    if not marks:
        return []
    found = []
    for number, line in enumerate(syntax.split_lines(text), start=1):
        shebang = number == 1 and line.startswith("#!")
        if line.lstrip().startswith(marks) and not shebang:
            found.append(number)
    return found
