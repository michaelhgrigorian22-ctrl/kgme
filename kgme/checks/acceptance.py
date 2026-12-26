import re
from collections.abc import Iterable
from dataclasses import dataclass

from kgme.checks.change import Finding
from kgme.checks.command import split_command

CHECK = "acceptance"
HEADING = re.compile(r"^(?P<marks>#{1,6})\s+(?P<title>.*?)\s*$")
ITEM = re.compile(r"^ {0,3}(?:\d+[.)]|[-*+])\s+(?P<text>.*)$")
SPAN = re.compile(r"(?P<ticks>`+)(?P<text>.+?)(?P=ticks)")
JUDGE = re.compile(r"\(judge:\s*(?P<who>\w[\w .-]*?)\s*\)", re.I)
GREEN = re.compile(r"\b(?:pass|passes|green|succeeds|exits)\b", re.I)
EXITS = re.compile(r"\bexits (?:with )?(?P<code>\d+)\b", re.I)
PRINTS = re.compile(r"\bprints\s*$", re.I)
JOINING = re.compile(r"[\s,;]*(?:and|then|and then|both)?[\s,;]*", re.I)
RUNNERS = ("make", "uv", "uvx", "git", "gh", "kgme", "pytest", "python", "python3", "ruff", "sh")

NO_LINES = "the handoff has no acceptance line"
NO_JUDGE = "names no command and nobody who judges it"
NO_EXPECTATION = "says more than an exit code can show, and nobody judges it"
JUDGED_FAILED = "its judge recorded a failure"


@dataclass(frozen=True)
class Command:
    text: str
    exit: int = 0
    prints: str | None = None
    expected: bool = True


@dataclass(frozen=True)
class Line:
    number: int
    text: str
    commands: tuple[Command, ...]
    judge: str | None


@dataclass(frozen=True)
class Result:
    line: int
    command: str
    exit: int | None
    output: str = ""


def parse_acceptance(handoff: str) -> list[Line]:
    return [parse_line(n, text) for n, text in enumerate(items(section(handoff)), start=1)]


def section(handoff: str) -> list[str]:
    held: list[str] = []
    inside = fenced = False
    for line in handoff.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        heading = None if fenced else HEADING.match(line)
        if heading and len(heading["marks"]) <= 2:
            inside = heading["title"].lower().startswith("acceptance")
            held.append("")
        elif inside:
            held.append(line)
    return held


def items(lines: Iterable[str]) -> list[str]:
    found: list[str] = []
    broken = True
    for line in lines:
        item = ITEM.match(line)
        if item and (broken or not line.startswith(" ")):
            found.append(item["text"])
        elif not line.strip():
            broken = True
            continue
        elif not found or (broken and not line.startswith(" ")):
            found.append(line)
        else:
            found[-1] += " " + line
        broken = False
    return [" ".join(text.split()) for text in found]


def is_command(text: str) -> bool:
    return bool(text.split()) and text.split()[0] in RUNNERS


def parse_line(number: int, text: str) -> Line:
    judge = JUDGE.search(text)
    spans = [
        s
        for s in SPAN.finditer(text)
        if is_command(s["text"]) and not PRINTS.search(text[: s.start()])
    ]
    lead = text[: spans[0].start()] if spans else ""
    end = len(text)
    commands: list[Command] = []
    for span in reversed(spans):
        tail = text[span.end() : end]
        end = span.start()
        code = EXITS.search(tail)
        printed = next((s for s in SPAN.finditer(tail) if PRINTS.search(tail[: s.start()])), None)
        stated = bool(GREEN.search(tail) or printed or GREEN.search(lead))
        if not stated and commands and JOINING.fullmatch(tail):
            stated = commands[0].expected
        commands.insert(
            0,
            Command(
                span["text"].strip(),
                int(code["code"]) if code else 0,
                printed["text"] if printed else None,
                stated,
            ),
        )
    return Line(number, text, tuple(commands), judge["who"] if judge else None)


def check_close(handoff: str, results: Iterable[Result], path: str = "") -> list[Finding]:
    recorded = {(r.line, r.command): r for r in results}
    lines = parse_acceptance(handoff)
    if not lines:
        return [Finding(CHECK, path, 1, "Acceptance test", NO_LINES)]
    return [
        Finding(CHECK, path, line.number, f"line {line.number}", text)
        for line in lines
        for text in refusals(line, recorded)
    ]


def refusals(line: Line, recorded: dict[tuple[int, str], Result]) -> list[str]:
    demanded = [c for c in line.commands if c.expected]
    found = []
    if line.judge is None and not line.commands:
        found.append(NO_JUDGE)
    if line.judge is None and len(demanded) < len(line.commands):
        found.append(NO_EXPECTATION)
    for command in demanded:
        found += command_refusals(command, recorded.get((line.number, command.text)))
    named = {c.text for c in demanded}
    if any(n == line.number and c not in named and r.exit for (n, c), r in recorded.items()):
        found.append(JUDGED_FAILED)
    return found


def command_refusals(command: Command, result: Result | None) -> list[str]:
    name = f"`{command.text}`"
    _, unusable = split_command(command.text)
    if unusable:
        return [f"{name} {unusable}"]
    if result is None:
        return [f"{name} has no result"]
    if result.exit is None:
        return [f"{name} did not finish"]
    if result.exit != command.exit:
        return [f"{name} exited {result.exit}, expected {command.exit}"]
    if command.prints is not None and command.prints not in result.output:
        return [f"{name} did not print `{command.prints}`"]
    return []
