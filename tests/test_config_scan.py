import ast
import tomllib
from pathlib import Path

import pytest

from kgme import config

TESTS = Path(__file__).resolve().parent
FIXTURE = TESTS / "fixtures" / "config.toml"
EXEMPT = ("test_live_config.py", "test_config_scan.py")
NAME = "kgme.toml"


def is_root(node: ast.AST, names: set[str]) -> bool:
    match node:
        case ast.Name(id=name):
            return name in names or name == "__file__"
        case ast.Call(func=ast.Attribute(attr="root")):
            return True
        case ast.Call(func=ast.Attribute(value=inner, attr="resolve" | "absolute"), args=[]):
            return is_root(inner, names)
        case ast.Call(func=ast.Name(id="Path"), args=[first, *_]):
            return is_root(first, names)
        case ast.Attribute(value=inner, attr="parent"):
            return is_root(inner, names)
        case ast.Subscript(value=ast.Attribute(value=inner, attr="parents")):
            return is_root(inner, names)
    return False


def holds_name(node: ast.AST, names: set[str]) -> bool:
    match node:
        case ast.Constant(value=value):
            return value == NAME
        case ast.Name(id=name):
            return name in names
        case ast.Tuple(elts=items) | ast.List(elts=items) | ast.Set(elts=items):
            return any(holds_name(item, names) for item in items)
    return False


def bound(node: ast.AST) -> list[tuple[ast.AST, ast.AST]]:
    match node:
        case ast.Assign(targets=targets, value=value):
            return [(target, value) for target in targets]
        case ast.For(target=target, iter=source) | ast.comprehension(target=target, iter=source):
            return [(target, source)]
    return []


def grow(tree: ast.AST, names: set[str], test) -> set[str]:
    while True:
        found = {
            target.id
            for node in ast.walk(tree)
            for target, value in bound(node)
            if isinstance(target, ast.Name) and test(value, names)
        }
        if found <= names:
            return names
        names = names | found


def imported_roots(tree: ast.AST, places: tuple[Path, ...], seen: frozenset[Path]) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        for place in places:
            source = (place / f"{node.module.replace('.', '/')}.py").resolve()
            if source.is_file() and source not in seen:
                roots = file_roots(source, places, seen | {source})
                found |= {a.asname or a.name for a in node.names if a.name in roots}
                break
    return found


def file_roots(path: Path, places: tuple[Path, ...], seen: frozenset[Path]) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return grow(tree, imported_roots(tree, (path.parent, *places), seen), is_root)


def reaches_live(node: ast.AST, roots: set[str], names: set[str]) -> bool:
    match node:
        case ast.BinOp(op=ast.Div(), left=left, right=right):
            return holds_name(right, names) and is_root(left, roots)
        case ast.Call(func=ast.Name(id="Path") | ast.Attribute(attr="join"), args=args):
            return any(holds_name(a, names) for a in args) and any(is_root(a, roots) for a in args)
        case ast.Call(func=ast.Attribute(value=base, attr="joinpath"), args=args):
            return any(holds_name(a, names) for a in args) and is_root(base, roots)
        case ast.Call(func=ast.Attribute(value=ast.Name(id="paths"), attr="resolve"), args=args):
            return any(holds_name(a, names) for a in args)
    return False


def scan_file(path: Path, tests: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots = grow(tree, imported_roots(tree, (path.parent, tests), frozenset({path})), is_root)
    names = grow(tree, set(), holds_name)
    return sorted({node.lineno for node in ast.walk(tree) if reaches_live(node, roots, names)})


def read_scan(tests: Path) -> list[str]:
    found = []
    for path in sorted(tests.rglob("*.py")):
        if path.name in EXEMPT:
            continue
        for line in scan_file(path.resolve(), tests):
            found.append(f"{path.relative_to(tests).as_posix()}:{line}")
    return found


@pytest.mark.blocking
def test_a_read_with_no_path_inside_a_test_is_the_fixture() -> None:
    assert config.config_path() == FIXTURE
    assert config.read_config() == tomllib.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.blocking
def test_no_test_outside_the_live_module_reaches_the_real_file() -> None:
    assert read_scan(TESTS) == []


@pytest.mark.blocking
@pytest.mark.parametrize(
    "line",
    [
        'ROOT = paths.root()\ntext = (ROOT / "kgme.toml").read_text()',
        'REPO = Path(__file__).resolve().parents[1]\nwhere = REPO / "kgme.toml"',
        'BASE = Path(__file__).resolve().parent.parent\nTOP = BASE\nopen(TOP / "kgme.toml")',
        'text = Path(paths.root(), "kgme.toml").read_text()',
        'config.read_config(paths.root() / "kgme.toml")',
        'os.path.join(paths.root(), "kgme.toml")',
        'paths.root().joinpath("kgme.toml").read_bytes()',
        'paths.resolve("kgme.toml").read_text()',
        'for name in ("kgme", "kgme.toml"):\n    (paths.root() / name).read_text()',
        'COPIED = ("kgme", "kgme.toml")\nfor name in COPIED:\n    shutil.copy(ROOT / name, x)',
        '[(paths.root() / n).read_text() for n in ("uv.lock", "kgme.toml")]',
    ],
)
def test_the_scan_fails_on_a_planted_test_that_opens_the_real_file(
    tmp_path: Path, line: str
) -> None:
    planted = tmp_path / "test_planted.py"
    body = "\n".join(f"    {row}" for row in line.splitlines())
    head = "from kgme import paths\nROOT = paths.root()\n\n\ndef test_planted():\n"
    planted.write_text(f"{head}{body}\n")
    found = read_scan(tmp_path)
    assert found and all(f.startswith("test_planted.py:") for f in found)


@pytest.mark.blocking
@pytest.mark.parametrize("place", ["", "policy/"])
def test_the_scan_fails_on_a_root_imported_from_a_tools_module(tmp_path: Path, place: str) -> None:
    (tmp_path / "policy").mkdir()
    (tmp_path / "roottools.py").write_text("from kgme import paths\n\nROOT = paths.root()\n")
    (tmp_path / "policy" / "chained.py").write_text("from roottools import ROOT as TOP\n")
    planted = tmp_path / place / "test_planted.py"
    planted.write_text(
        "from chained import TOP\nfrom roottools import ROOT as BASE\n\n\ndef test_planted():\n"
        '    (BASE / "kgme.toml").read_text()\n'
        '    (TOP / "kgme.toml").read_text()\n'
    )
    found = read_scan(tmp_path)
    expected = [6, 7] if place else [6]
    assert found == [f"{place}test_planted.py:{line}" for line in expected]


@pytest.mark.blocking
def test_the_scan_passes_a_test_that_names_a_copy_or_the_fixture(tmp_path: Path) -> None:
    planted = tmp_path / "test_planted.py"
    planted.write_text(
        "from kgme import config, paths\nROOT = paths.root()\nCOPIED = ('kgme', 'uv.lock')\n\n\n"
        "def test_planted(tmp_path):\n"
        '    (tmp_path / "kgme.toml").write_text(config.config_path().read_text())\n'
        "    for name in COPIED:\n"
        "        (ROOT / name).read_text()\n"
        '    ROOT2 = "/repo"\n'
        '    assert ROOT2 + "/kgme.toml"\n'
        '    assert ROOT.resolve() / "kgme"\n'
    )
    assert read_scan(tmp_path) == []
