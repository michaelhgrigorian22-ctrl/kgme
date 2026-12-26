import ast
import io
import re
import tokenize
from collections.abc import Iterable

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


def check_comments(diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED) -> list[Finding]:
    found: list[Finding] = []
    for change in diff:
        written_elsewhere = VENDORED in change.path.split("/")
        if change.after is None or written_elsewhere or change.path.startswith(HIS_FOLDERS):
            continue
        if change.is_python:
            found += check_python(change)
        else:
            found += check_other(change)
    return without_allowed(found, allowed)


def check_python(change: Change) -> list[Finding]:
    strings = scan_python(change, CHECK, scan_strings)
    try:
        lines = comment_lines(change.after or "")
        tree = syntax.parse(change.after or "")
    except (tokenize.TokenError, SyntaxError, ValueError):
        return strings
    comments = [
        Finding(CHECK, change.path, line, syntax.where_line(tree, line), COMMENT)
        for line in lines
        if line in change.added
    ]
    return sorted([*strings, *comments], key=lambda f: f.line)


def comment_lines(text: str) -> list[int]:
    found = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        shebang = token.start == (1, 0) and token.string.startswith("#!")
        if not shebang and not is_tool_line(token.string):
            found.append(token.start[0])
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
        found.append(spot(tree, node, DOCSTRING if first else LOOSE_STRING))
    return sorted(found, key=lambda s: s.start)


def is_text(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    return isinstance(node, ast.JoinedStr)


def check_other(change: Change) -> list[Finding]:
    marks = next((m for suffix, m in MARKS.items() if change.path.endswith(suffix)), ())
    if not marks:
        return []
    found = []
    for number, line in enumerate(syntax.split_lines(change.after or ""), start=1):
        shebang = number == 1 and line.startswith("#!")
        if number in change.added and line.lstrip().startswith(marks) and not shebang:
            found.append(Finding(CHECK, change.path, number, "<file>", COMMENT))
    return found
