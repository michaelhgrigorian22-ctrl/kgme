import ast
from collections.abc import Iterable

from kgme.checks import syntax
from kgme.checks.change import Change, Finding, Spot, scan_python, spot
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "unsafe-call"
RAISING = ("subprocess.check_call", "subprocess.check_output")
RUNS = ("subprocess.run", "subprocess.call", *RAISING)
STARTS = "subprocess.Popen"
SHELLS = ("os.system", "os.popen", "subprocess.getoutput", "subprocess.getstatusoutput")
WALKS = ("os.walk", "os.fwalk")
ONERROR_POSITION = 2
WAITS = {"wait": 0, "communicate": 1}
READS = ("returncode", "check_returncode")

SHELL = "runs a shell"
NO_TIMEOUT = "a subprocess call with no timeout"
UNREAD = "an exit code nobody reads"
NO_ONERROR = "os.walk with no onerror"


def check_unsafe_calls(
    diff: Iterable[Change], allowed: Iterable[Allowed] = ALLOWED
) -> list[Finding]:
    found = [f for change in diff for f in scan_python(change, CHECK, scan)]
    return without_allowed(found, allowed)


def scan(tree: syntax.Tree) -> list[Spot]:
    found: list[Spot] = []
    for call in syntax.calls(tree.root):
        name = syntax.called(tree, call)
        given = syntax.keywords(call)
        if name in SHELLS:
            found.append(spot(tree, call, SHELL))
        if name in (*RUNS, STARTS) and not syntax.is_off(given.get("shell")):
            found.append(spot(tree, call, SHELL))
        if name in RUNS:
            if not has_value(call, "timeout") and not syntax.forwards(tree, call):
                found.append(spot(tree, call, NO_TIMEOUT))
            if name not in RAISING and not raises(given) and not is_exit_read(tree, call):
                found.append(spot(tree, call, UNREAD))
        if name == STARTS:
            found += started(tree, call)
        if name in WALKS and not has_value(call, "onerror", ONERROR_POSITION):
            found.append(spot(tree, call, NO_ONERROR))
    return found


def has_value(call: ast.Call, name: str, position: int | None = None) -> bool:
    given = syntax.keywords(call).get(name)
    if given is None and position is not None and len(call.args) > position:
        given = call.args[position]
    return given is not None and not syntax.is_constant(given, None)


def raises(given: dict[str | None, ast.expr]) -> bool:
    return None in given or not syntax.is_off(given.get("check"))


def bound_name(tree: syntax.Tree, call: ast.Call) -> str | None:
    match tree.parents[call]:
        case ast.Assign(targets=[ast.Name(id=name)]):
            return name
        case ast.AnnAssign(target=ast.Name(id=name)) | ast.NamedExpr(target=ast.Name(id=name)):
            return name
        case ast.withitem(optional_vars=ast.Name(id=name)):
            return name
    return None


def is_exit_read(tree: syntax.Tree, call: ast.Call) -> bool:
    parent = tree.parents[call]
    if isinstance(parent, ast.NamedExpr) and isinstance(tree.parents[parent], ast.Attribute):
        parent = tree.parents[parent]
        if parent.attr in READS:
            return True
    elif isinstance(parent, ast.Attribute):
        return parent.attr in READS
    if isinstance(parent, ast.Expr):
        return False
    name = bound_name(tree, call)
    if name is None:
        return True
    return any(is_read(tree, use) for use in uses(tree, call, name))


def uses(tree: syntax.Tree, call: ast.Call, name: str) -> list[ast.Name]:
    until = replaced_at(tree, call, name)
    return [
        node
        for node in ast.walk(syntax.scope(tree, call))
        if isinstance(node, ast.Name)
        and node.id == name
        and isinstance(node.ctx, ast.Load)
        and (until is None or call.lineno <= node.lineno <= until)
    ]


def replaced_at(tree: syntax.Tree, call: ast.Call, name: str) -> int | None:
    statement = next(a for a in syntax.ancestors(tree, call) if isinstance(a, ast.stmt))
    holder = tree.parents[statement]
    for _, block in ast.iter_fields(holder):
        if isinstance(block, list) and statement in block:
            for later in block[block.index(statement) + 1 :]:
                if isinstance(later, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == name for t in later.targets
                ):
                    return later.end_lineno
    return None


def is_read(tree: syntax.Tree, use: ast.Name) -> bool:
    parent = tree.parents[use]
    return parent.attr in READS if isinstance(parent, ast.Attribute) else True


def started(tree: syntax.Tree, call: ast.Call) -> list[Spot]:
    parent = tree.parents[call]
    name = bound_name(tree, call)
    if name is None:
        dropped = isinstance(parent, ast.Expr | ast.withitem)
        return [spot(tree, call, UNREAD)] if dropped else []
    found, read = [], False
    for use in uses(tree, call, name):
        holder = tree.parents[use]
        if not isinstance(holder, ast.Attribute):
            read = True
            continue
        asked = tree.parents[holder]
        is_call = isinstance(asked, ast.Call) and asked.func is holder
        if is_call and holder.attr in WAITS and not has_value(asked, "timeout", WAITS[holder.attr]):
            found.append(spot(tree, asked, NO_TIMEOUT))
        if holder.attr == "returncode":
            read = True
        elif is_call and holder.attr in ("wait", "poll"):
            read = read or not isinstance(tree.parents[asked], ast.Expr)
    return found if read else [*found, spot(tree, call, UNREAD)]
