import ast
import re
from collections.abc import Iterable, Iterator
from itertools import takewhile

from kgme.checks import syntax
from kgme.checks.change import Change, Finding, Spot, scan_python, spot
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "situation"
MARKER = "situation"
STEPS = "several-steps"
MALFORMED = "malformed-input"
INPUT_PATH = "input-path"
FOLDER = "current-folder"
LONGEST = "longest-names"
ASKS = {
    STEPS: "a write in several steps: fail between two steps, then rerun",
    MALFORMED: "a parser: null, a wrong type, a duplicate, empty",
    INPUT_PATH: "a path from input: `..`, absolute, a linked parent",
    FOLDER: "a use of the current folder: a subfolder, a worktree",
    LONGEST: "a ledger summary: the longest names",
}
WRITES = ("write_text", "write_bytes", "unlink", "symlink_to", "hardlink_to", "rmdir", "touch")
MOVES = ("rename", "replace")
OPENING = ("gzip", "bz2", "lzma", "codecs", "io", "tarfile", "wave", "tokenize")
NAMED_OPENS = tuple(f"{module}.open" for module in OPENING)
MODE = re.compile(r"[rwaxbtU+]{1,4}(?:[:|]\w*)?")
SCREEN = ("_stderr", "_stdout")
WRITE_CALLS = (
    "os.replace",
    "os.rename",
    "os.remove",
    "os.unlink",
    "os.rmdir",
    "shutil.move",
    "shutil.copy",
    "shutil.copy2",
    "shutil.copyfile",
    "shutil.copytree",
    "shutil.rmtree",
    "kgme.ledger.append",
)
PARSERS = (
    "json.loads",
    "json.load",
    "tomllib.loads",
    "tomllib.load",
    "yaml.safe_load",
    "yaml.load",
    "ast.parse",
    "csv.reader",
    "csv.DictReader",
)
CURRENT = ("os.getcwd", "os.chdir", "pathlib.Path.cwd")
JOINS = ("pathlib.Path", "os.path.join")
LOOPS = (ast.For, ast.AsyncFor, ast.While)


def check_situations(diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED) -> list[Finding]:
    changes = list(diff)
    held = set().union(*(marked(change) for change in changes))
    found = []
    for name, find in FINDERS.items():
        if name in held:
            continue
        for change in changes:
            if not change.is_test:
                found += scan_python(change, CHECK, lambda t, n=name, f=find: asked(t, n, f(t)))
    first = {(f.path, f.where, f.text): f for f in reversed(found)}
    return without_allowed([f for f in found if f in first.values()], allowed)


def asked(tree: syntax.Tree, name: str, nodes: Iterable[ast.AST]) -> list[Spot]:
    text = f"{ASKS[name]}; no added test is marked {name}"
    return [
        Spot(node.lineno, node.lineno, syntax.qualname(tree, node), text, node.name)
        if isinstance(node, syntax.FUNCTIONS)
        else spot(tree, node, text)
        for node in nodes
    ]


def marked(change: Change) -> set[str]:
    if not change.is_test or not change.is_python:
        return set()
    try:
        tree = syntax.parse(change.after or "")
    except (SyntaxError, ValueError):
        return set()
    found: set[str] = set()
    for node in ast.walk(tree.root):
        if not isinstance(node, syntax.FUNCTIONS) or not node.name.startswith("test"):
            continue
        if change.touches(node.lineno, node.end_lineno or node.lineno):
            found |= {name for item in node.decorator_list for name in marks(item)}
    return found


def marks(decorator: ast.AST) -> list[str]:
    if not isinstance(decorator, ast.Call) or syntax.last_name(decorator) != MARKER:
        return []
    return [a.value for a in decorator.args if isinstance(a, ast.Constant)]


def writes(tree: syntax.Tree, call: ast.Call) -> bool:
    method = syntax.last_name(call)
    if syntax.called(tree, call) in WRITE_CALLS or method in WRITES:
        return True
    if isinstance(call.func, ast.Attribute) and method in MOVES:
        return len(call.args) == 1 and not call.keywords
    if method == "open":
        return opens_to_write(call, syntax.called(tree, call) in NAMED_OPENS)
    return method.startswith("write_") and not method.endswith(SCREEN)


def opens_to_write(call: ast.Call, named: bool) -> bool:
    position = 1 if named or not isinstance(call.func, ast.Attribute) else 0
    given = [*call.args[position : position + 1], syntax.keywords(call).get("mode")]
    modes = [m.value for m in given if isinstance(m, ast.Constant) and isinstance(m.value, str)]
    return any(MODE.fullmatch(mode) and set(mode) & set("wax+") for mode in modes)


def in_steps(tree: syntax.Tree) -> Iterator[ast.AST]:
    held: dict[ast.AST, list[ast.Call]] = {}
    for call in syntax.calls(tree.root):
        if writes(tree, call):
            held.setdefault(syntax.scope(tree, call), []).append(call)
    for holder, found in held.items():
        inside = takewhile(lambda a, h=holder: a is not h, syntax.ancestors(tree, found[0]))
        if len(found) > 1 or any(isinstance(a, LOOPS) for a in inside):
            yield from found


def parsers(tree: syntax.Tree) -> Iterator[ast.AST]:
    for node in ast.walk(tree.root):
        if isinstance(node, syntax.FUNCTIONS) and node.name.startswith("parse"):
            yield node
    for call in syntax.calls(tree.root):
        if syntax.called(tree, call) in PARSERS:
            yield call


def input_paths(tree: syntax.Tree) -> Iterator[ast.AST]:
    for node in ast.walk(tree.root):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            if is_input(tree, node.right):
                yield node
        elif isinstance(node, ast.Call):
            joins = syntax.called(tree, node) in JOINS or syntax.last_name(node) == "joinpath"
            if joins and any(is_input(tree, item) for item in node.args):
                yield node


def is_input(tree: syntax.Tree, node: ast.AST) -> bool:
    if isinstance(node, ast.Attribute):
        return isinstance(node.value, ast.Name) and node.value.id == "args"
    holder = syntax.scope(tree, node)
    if not isinstance(node, ast.Name) or not isinstance(holder, syntax.FUNCTIONS):
        return False
    held = [*holder.args.posonlyargs, *holder.args.args, *holder.args.kwonlyargs]
    return any(
        item.arg == node.id
        and isinstance(item.annotation, ast.Name)
        and item.annotation.id == "str"
        for item in held
    )


def current_folder(tree: syntax.Tree) -> Iterator[ast.AST]:
    for call in syntax.calls(tree.root):
        name = syntax.called(tree, call)
        words = [a.value if isinstance(a, ast.Constant) else None for a in call.args]
        if name in CURRENT or (name == "pathlib.Path" and words in ([], ["."])):
            yield call


def summaries(tree: syntax.Tree) -> Iterator[ast.AST]:
    for call in syntax.calls(tree.root):
        summary = syntax.keywords(call).get("summary")
        built = summary is not None and not isinstance(summary, ast.Constant)
        if syntax.last_name(call) == "make_event" and built:
            yield call


FINDERS = {
    STEPS: in_steps,
    MALFORMED: parsers,
    INPUT_PATH: input_paths,
    FOLDER: current_folder,
    LONGEST: summaries,
}
