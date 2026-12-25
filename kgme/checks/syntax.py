import ast
from dataclasses import dataclass
from functools import cached_property

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)


@dataclass(frozen=True)
class Tree:
    root: ast.Module
    parents: dict[ast.AST, ast.AST]
    names: dict[str, str]

    @cached_property
    def aliases(self) -> dict[tuple[int, str], str]:
        found: dict[tuple[int, str], str] = {}
        for node in ast.walk(self.root):
            if isinstance(node, ast.Assign):
                holder, value = id(scope(self, node)), dotted(node.value, self.names)
                named = [t.id for t in node.targets if isinstance(t, ast.Name)]
                found.update({(holder, name): value for name in named})
        return found


def split_lines(text: str) -> list[str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return lines[:-1] if lines[-1] == "" else lines


def parse(text: str) -> Tree:
    root = ast.parse(text)
    parents = {child: node for node in ast.walk(root) for child in ast.iter_child_nodes(node)}
    return Tree(root, parents, imported(root))


def imported(root: ast.Module) -> dict[str, str]:
    names: dict[str, str] = {}
    for node in ast.walk(root):
        if isinstance(node, ast.Import):
            for item in node.names:
                top = item.name.split(".")[0]
                names[item.asname or top] = item.name if item.asname else top
        elif isinstance(node, ast.ImportFrom):
            head = "." * node.level + (node.module or "")
            for item in node.names:
                names[item.asname or item.name] = f"{head}.{item.name}"
    return names


def assigned_name(tree: Tree, name: ast.Name) -> str:
    for holder in ancestors(tree, name):
        found = tree.aliases.get((id(holder), name.id))
        if found is not None:
            return found
    return ""


def dotted(node: ast.AST, names: dict[str, str]) -> str:
    if isinstance(node, ast.Name):
        return names.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        head = dotted(node.value, names)
        return f"{head}.{node.attr}" if head else ""
    return ""


def called(tree: Tree, node: ast.Call) -> str:
    if isinstance(node.func, ast.Name) and node.func.id not in tree.names:
        return assigned_name(tree, node.func) or node.func.id
    return dotted(node.func, tree.names)


def forwards(tree: Tree, node: ast.Call) -> bool:
    holder = scope(tree, node)
    given = keywords(node).get(None)
    if not isinstance(holder, FUNCTIONS) or holder.args.kwarg is None:
        return False
    return isinstance(given, ast.Name) and given.id == holder.args.kwarg.arg


def last_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return node.func.id if isinstance(node.func, ast.Name) else ""


def calls(node: ast.AST) -> list[ast.Call]:
    found = [n for n in ast.walk(node) if isinstance(n, ast.Call)]
    return sorted(found, key=lambda n: (n.lineno, n.col_offset))


def ancestors(tree: Tree, node: ast.AST) -> list[ast.AST]:
    found = []
    while node in tree.parents:
        node = tree.parents[node]
        found.append(node)
    return found


def scope(tree: Tree, node: ast.AST) -> ast.AST:
    held = (a for a in ancestors(tree, node) if isinstance(a, FUNCTIONS))
    return next(held, tree.root)


def qualname(tree: Tree, node: ast.AST) -> str:
    chain = [node, *ancestors(tree, node)]
    return ".".join(n.name for n in reversed(chain) if isinstance(n, SCOPES)) or "<module>"


def where_line(tree: Tree, line: int) -> str:
    held = [n for n in ast.walk(tree.root) if isinstance(n, SCOPES)]
    around = [n for n in held if n.lineno <= line <= (n.end_lineno or n.lineno)]
    return qualname(tree, max(around, key=lambda n: n.lineno)) if around else "<module>"


def keywords(node: ast.Call) -> dict[str | None, ast.expr]:
    return {item.arg: item.value for item in node.keywords}


def is_constant(node: ast.AST | None, value: object) -> bool:
    return isinstance(node, ast.Constant) and node.value is value


def is_off(node: ast.AST | None) -> bool:
    return node is None or (isinstance(node, ast.Constant) and not node.value)


def shape(node: ast.AST) -> str:
    return ast.dump(node)
