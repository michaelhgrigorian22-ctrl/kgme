import argparse
import importlib
import pkgutil
from types import ModuleType

LAST = 1000
WORDS_IN_A_NAME = (2, 1)


def spoken_name(name: str) -> str:
    return name.replace("__", " ").replace("_", "-")


def file_name(spoken: str) -> str:
    return spoken.replace(" ", "__").replace("-", "_")


def read_names() -> list[str]:
    return [m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_")]


def read_command(argv: list[str]) -> tuple[str, list[str]] | None:
    names = {tuple(spoken_name(name).split(" ")): name for name in read_names()}
    for size in WORDS_IN_A_NAME:
        name = names.get(tuple(argv[:size]))
        if name is not None:
            return name, argv[size:]
    return None


def is_direct(module: ModuleType) -> bool:
    return hasattr(module, "build_parser")


def check_module(name: str, module: ModuleType) -> None:
    if not callable(getattr(module, "run", None)):
        raise TypeError(f"{name}.py has no run function")
    if not isinstance(getattr(module, "ORDER", LAST), int):
        raise TypeError(f"{name}.py has an ORDER that is not a whole number")
    if is_direct(module):
        return
    trial = argparse.ArgumentParser().add_subparsers()
    module.add_parser(trial)
    if list(trial.choices) != [spoken_name(name)]:
        raise ValueError(f"{name}.py must add the parser {spoken_name(name)!r} and no other")


def read_module(name: str) -> ModuleType:
    module = importlib.import_module(f"{__name__}.{name}")
    check_module(name, module)
    return module


def broken_line(name: str, error: BaseException) -> str:
    return f"kgme {spoken_name(name)}: cannot load: {type(error).__name__}: {error}"


def read_commands() -> tuple[list[tuple[str, ModuleType]], list[str]]:
    loaded: list[tuple[str, ModuleType]] = []
    broken: list[str] = []
    for name in read_names():
        try:
            loaded.append((name, read_module(name)))
        except (Exception, SystemExit) as error:
            broken.append(broken_line(name, error))
    loaded.sort(key=lambda found: (getattr(found[1], "ORDER", LAST), found[0]))
    return loaded, broken
