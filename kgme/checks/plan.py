import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import Protocol

from kgme import loop_outputs
from kgme.checks.change import Finding
from kgme.checks.command import split_command
from kgme.checks.exceptions import ALLOWED, Allowed, without_allowed

CHECK = "plan"
SCRATCH = "logs/scratch/"
FENCED = ("", "claude")
RULE = re.compile(r"Bash\((?P<command>.*)\)", re.S)
TICKED = re.compile(r"`([^`\s]+)`")
LOCATED = re.compile(r"(?P<path>[\w.*-]+(?:/[\w.*-]+)*/?)(?:::.*|:\d+(?:-\d+)?)?")
TAKES_WORDS = ("-k", "-m")
FILE_SUFFIXES = (".py", ".md", ".toml", ".json", ".jsonl", ".yaml", ".yml", ".sh", ".js", ".lock")


class Task(Protocol):
    handoff: str
    name: str
    outputs: tuple[str, ...]
    acceptance: str
    harness: str
    level: str
    description: str
    after: tuple[str, ...]


def check_tasks(
    tasks: Sequence[Task],
    levels: Mapping[str, Sequence[str]],
    files: Collection[str],
    allowed: Iterable[Allowed] = ALLOWED,
) -> list[Finding]:
    found: list[Finding] = []
    for task in tasks:
        words, unusable = split_command(task.acceptance)
        if unusable:
            found.append(refusal(task, f"its acceptance command {unusable}"))
        elif task.harness in FENCED and not is_allowed(task.acceptance, levels.get(task.level, ())):
            found.append(refusal(task, f"the {task.level} level refuses its acceptance command"))
        writable = (*reachable_outputs(task, tasks), SCRATCH)
        for path in dict.fromkeys([*command_paths(words), *described_paths(task.description)]):
            if not exists(path, files) and not loop_outputs.is_inside(
                PurePosixPath(path), writable
            ):
                found.append(refusal(task, f"names {path}, which neither exists nor is in Outputs"))
    return without_allowed(found, allowed)


def refusal(task: Task, text: str) -> Finding:
    return Finding(CHECK, task.handoff, 1, task.name, text)


def is_allowed(command: str, rules: Iterable[str]) -> bool:
    held = (RULE.fullmatch(rule) for rule in rules)
    return any(matches(command.strip(), rule["command"]) for rule in held if rule)


def matches(command: str, rule: str) -> bool:
    if rule.endswith(" *") and rule.count("*") == 1 and command == rule[:-2]:
        return True
    pattern = ".*".join(re.escape(part) for part in rule.split("*"))
    return re.fullmatch(pattern, command, re.S) is not None


def reachable_outputs(task: Task, tasks: Sequence[Task]) -> list[str]:
    named = {t.name: t for t in tasks}
    seen: set[str] = set()
    waiting = [task.name]
    found = list(task.outputs)
    while waiting:
        name = waiting.pop()
        if name in seen or name not in named:
            continue
        seen.add(name)
        found += named[name].outputs
        waiting += named[name].after
    return found


def command_paths(words: Sequence[str]) -> list[str]:
    found = []
    for before, word in zip(words, words[1:], strict=False):
        if before in TAKES_WORDS or word in TAKES_WORDS:
            continue
        value = word.partition("=")[2] if word.startswith("-") else word
        found += located(value)
    return found


def described_paths(description: str) -> list[str]:
    ticked = [t for t in TICKED.findall(description) if "/" in t and not t.startswith("..")]
    return [path for token in ticked for path in located(token)]


def located(word: str) -> list[str]:
    match = LOCATED.fullmatch(word.removeprefix("./"))
    if match is None:
        return []
    path = match["path"]
    suffix = PurePosixPath(path).suffix
    is_file = suffix[1:2].isalpha() if "/" in path else suffix in FILE_SUFFIXES
    return [path] if is_file or path.endswith("/") else []


def exists(path: str, files: Collection[str]) -> bool:
    folder = path.rstrip("/") + "/"
    return path in files or any(f.startswith(folder) or fnmatchcase(f, path) for f in files)
