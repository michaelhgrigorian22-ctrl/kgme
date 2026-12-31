import os
import subprocess
from pathlib import Path

from kgme import layout, ledger
from kgme.lint import Finding

GIT_TIMEOUT = 60


def run_git(base: Path, args: list[str], asked: str = "", ok: tuple[int, ...] = (0,)) -> list[str]:
    done = subprocess.run(
        ["git", *args],
        cwd=base,
        input=os.fsencode(asked),
        capture_output=True,
        check=False,
        timeout=GIT_TIMEOUT,
    )
    if done.returncode not in ok:
        raise subprocess.CalledProcessError(done.returncode, done.args, done.stdout, done.stderr)
    return [name for name in os.fsdecode(done.stdout).split("\0") if name]


def read_folders(where: Path) -> set[str]:
    return {p.name for p in where.iterdir() if p.is_dir() and not p.name.startswith(".")}


def read_tracked(base: Path) -> set[str]:
    names = run_git(base, ["ls-files", "-z", "--cached"])
    return {name.split("/", 1)[0] for name in names if "/" in name or (base / name).is_dir()}


def read_unignored(base: Path) -> set[str]:
    names = read_folders(base)
    asked = "".join(f"./{name}\0" for name in sorted(names))
    ignored = run_git(base, ["check-ignore", "-z", "--stdin"], asked, ok=(0, 1))
    return names - {name.removeprefix("./") for name in ignored}


def read_beside(base: Path, home: list[str]) -> set[str]:
    main = ledger.read_main_checkout(base)
    if base.resolve() != main or main.name not in home:
        return set()
    return read_folders(main.parent)


def read_findings(base: Path, settings: dict) -> list[Finding]:
    section = settings.get("layout")
    if section is None:
        return []
    inside = read_tracked(base) | read_unignored(base)
    beside = read_beside(base, section["home"])
    return [
        *layout.check_folders(section["brain"], inside, "brain"),
        *layout.check_folders(section["home"], beside, "home", layout.BESIDE),
    ]
