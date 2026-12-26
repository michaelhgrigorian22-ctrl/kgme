import ast
import posixpath
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from itertools import product

from kgme.checks import syntax

ROOT_NAMES = ("ROOT", "REPO")
SAME = ("resolve", "absolute", "expanduser", "as_posix")
MANY = 50
UNKNOWN = "*"


@dataclass
class Places:
    tree: syntax.Tree
    path: str
    open_names: set[tuple[int, str]] = field(default_factory=set)

    @cached_property
    def held(self) -> dict[tuple[int, str], list[ast.AST]]:
        return bindings(self.tree)

    def of(self, node: ast.AST) -> set[str]:
        found = self.find(node)
        return {posixpath.normpath(p) if p else "" for p in found}

    def find(self, node: ast.AST) -> set[str]:
        match node:
            case ast.Name(id="__file__"):
                return {self.path}
            case ast.Name():
                return self.named(node, self.find) or self.imported_root(node)
            case ast.BinOp(op=ast.Div(), left=left, right=right):
                return joined(self.find(left), self.words(right))
            case ast.BinOp(op=ast.Add(), left=left, right=right):
                heads = self.find(left)
                return {head + word for head, word in product(heads, self.words(right))}
            case ast.Attribute(value=inner, attr="parent"):
                return {posixpath.dirname(p) for p in self.find(inner)}
            case ast.Subscript(
                value=ast.Attribute(value=inner, attr="parents"), slice=ast.Constant(value=int(n))
            ):
                return {climb(p, n + 1) for p in self.find(inner)}
            case ast.JoinedStr(values=[ast.FormattedValue(value=head), *rest]):
                tail = "".join(self.piece(part) for part in rest)
                return {p + tail if p else tail.lstrip("/") for p in self.find(head)}
            case ast.Call():
                return self.called(node)
        return set()

    def called(self, node: ast.Call) -> set[str]:
        name = syntax.called(self.tree, node)
        method = syntax.last_name(node)
        inner = node.func.value if isinstance(node.func, ast.Attribute) else None
        if name == "kgme.paths.root" or name.endswith("Path.cwd") or name == "os.getcwd":
            return {""}
        if name == "kgme.paths.resolve" and len(node.args) == 1:
            return self.words(node.args[0])
        if name == "kgme.ledger.read_default_dirs" and not node.args and not node.keywords:
            return {"logs/ledger"}
        if name == "kgme.ledger.read_base_dirs" and len(node.args) == 2:
            return joined(self.find(node.args[1]), {"logs/ledger"})
        if name in ("pathlib.Path", "os.path.join", "str", "os.fspath") and node.args:
            return self.extended(self.first(node.args[0], name), node.args[1:])
        if inner is not None and method == "joinpath":
            return self.extended(self.find(inner), node.args)
        if inner is not None and method in SAME:
            return self.find(inner)
        return set()

    def first(self, node: ast.AST, name: str) -> set[str]:
        found = self.find(node)
        if found or name != "pathlib.Path":
            return found
        return self.relative(node)

    def relative(self, node: ast.AST) -> set[str]:
        moved = any(
            syntax.last_name(call) == "chdir"
            for call in syntax.calls(syntax.scope(self.tree, node))
        )
        words = set() if moved else self.words(node)
        return {w for w in words if w and not w.startswith(("/", "~", UNKNOWN))}

    def extended(self, heads: set[str], rest: list[ast.expr]) -> set[str]:
        for item in rest:
            heads = joined(heads, self.words(item))
        return heads

    def words(self, node: ast.AST) -> set[str]:
        match node:
            case ast.Constant(value=str(text)):
                return {text}
            case ast.Name():
                return self.named(node, self.words) or {UNKNOWN}
            case ast.JoinedStr(values=parts):
                return {"".join(self.piece(part) for part in parts)}
        return {UNKNOWN}

    def piece(self, node: ast.AST) -> str:
        return node.value if isinstance(node, ast.Constant) else UNKNOWN

    def named(self, node: ast.Name, read: Callable[[ast.AST], set[str]]) -> set[str]:
        for holder in self.holders(node):
            if node.id in parameters(holder):
                return set()
            key = (id(holder), node.id)
            values = self.held.get(key, [])
            if not values or key in self.open_names:
                continue
            self.open_names.add(key)
            found = set().union(*(read(value) for value in values))
            self.open_names.discard(key)
            return set(sorted(found)[:MANY])
        return set()

    def holders(self, node: ast.AST) -> list[ast.AST]:
        above = syntax.ancestors(self.tree, node)
        return [a for a in above if isinstance(a, (*syntax.FUNCTIONS, ast.Module))]

    def imported_root(self, node: ast.Name) -> set[str]:
        source = self.tree.names.get(node.id, "")
        return {""} if source.split(".")[-1] in ROOT_NAMES else set()


def joined(heads: set[str], tails: set[str]) -> set[str]:
    pairs = product(sorted(heads), sorted(tails))
    return {posixpath.join(head, tail) for head, tail in pairs}


def climb(path: str, levels: int) -> str:
    for _ in range(levels):
        path = posixpath.dirname(path)
    return path


def parameters(holder: ast.AST) -> set[str]:
    if not isinstance(holder, syntax.FUNCTIONS):
        return set()
    held = holder.args
    named = [*held.posonlyargs, *held.args, *held.kwonlyargs, held.vararg, held.kwarg]
    return {item.arg for item in named if item is not None}


def bindings(tree: syntax.Tree) -> dict[tuple[int, str], list[ast.AST]]:
    found: dict[tuple[int, str], list[ast.AST]] = {}
    loops = []
    for node in ast.walk(tree.root):
        targets, value = [], None
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        elif isinstance(node, ast.For | ast.comprehension):
            loops.append(node)
        for target in targets:
            if isinstance(target, ast.Name) and value is not None:
                key = (id(syntax.scope(tree, node)), target.id)
                found.setdefault(key, []).append(value)
    lists = dict(found)
    for node in loops:
        if isinstance(node.target, ast.Name):
            key = (id(syntax.scope(tree, node)), node.target.id)
            found[key] = [*found.get(key, []), *elements(tree, lists, node.iter)]
    return found


def elements(
    tree: syntax.Tree, held: dict[tuple[int, str], list[ast.AST]], source: ast.AST
) -> list[ast.AST]:
    if not isinstance(source, ast.Name):
        return listed(source)
    for holder in (syntax.scope(tree, source), tree.root):
        values = held.get((id(holder), source.id))
        if values:
            return [item for value in values for item in listed(value)]
    return []


def listed(node: ast.AST) -> list[ast.AST]:
    return list(node.elts) if isinstance(node, ast.Tuple | ast.List | ast.Set) else []
