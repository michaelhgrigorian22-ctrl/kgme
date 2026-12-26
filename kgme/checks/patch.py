import re
from collections.abc import Iterable
from dataclasses import dataclass

from kgme.diff_lane import unquote

HEADER = "diff --git "
MERGE = ("diff --cc ", "diff --combined ")
LOOSE = ("@@ ", "+++ ", "--- ")
BODY = ("@@ ", "Binary files ", "GIT binary patch")
INDEX = re.compile(
    r"index (?P<old>[0-9a-f]{4,64})\.\.(?P<new>[0-9a-f]{4,64})(?: (?P<mode>[0-7]{6}))?"
)
FILE_MODES = ("new file mode ", "deleted file mode ", "new mode ")
MOVED = ("rename to ", "copy to ")
NOT_FILES = ("120000", "160000")
NO_NEWLINE = "\\ No newline"


@dataclass(frozen=True)
class Section:
    path: str
    old: str
    new: str
    mode: str
    added: str


def parse_patch(text: str) -> list[Section]:
    found: list[Section] = []
    header: list[str] = []
    body: list[str] = []
    inside = False
    for line in [*text.split("\n"), HEADER]:
        if line.startswith(MERGE):
            raise ValueError("a merge diff names no single text before it")
        if line.startswith(HEADER):
            found += parse_section(header, body)
            header, body, inside = [line], [], True
        elif not header and line.startswith(LOOSE):
            raise ValueError("a change stands before any `diff --git` line")
        elif inside:
            header.append(line)
            inside = not line.startswith(BODY)
        else:
            body.append(line)
    return found


def added_text(body: list[str]) -> str:
    text = "".join(f"{line[1:]}\n" for line in body if line.startswith("+"))
    return text.removesuffix("\n") if any(line.startswith(NO_NEWLINE) for line in body) else text


def parse_section(lines: list[str], body: list[str]) -> list[Section]:
    ids = next((m for line in lines if (m := INDEX.fullmatch(line))), None)
    if ids is None:
        if any(line.startswith(BODY) for line in lines):
            raise ValueError(f"no blob ids under `{lines[0]}`")
        return []
    moved = after_prefix(lines, MOVED)
    path = unquote(moved) if moved else same_path(lines[0].removeprefix(HEADER))
    mode = ids["mode"] or after_prefix(lines, FILE_MODES)
    return [Section(path, ids["old"], ids["new"], mode, added_text(body))]


def after_prefix(lines: Iterable[str], prefixes: tuple[str, ...]) -> str:
    return next((x.removeprefix(p) for x in lines for p in prefixes if x.startswith(p)), "")


def same_path(names: str) -> str:
    half = len(names) // 2
    before, after = unquote(names[:half]), unquote(names[half + 1 :])
    if before[:2] != "a/" or after[:2] != "b/" or before[2:] != after[2:]:
        raise ValueError(f"no path could be read from `{HEADER}{names}`")
    return after[2:]


def is_none(blob: str) -> bool:
    return not blob.strip("0")


def parse_batch(data: bytes, asked: list[str]) -> list[str]:
    texts = []
    at = 0
    for name in asked:
        end = data.find(b"\n", at)
        words = data[at : max(end, at)].split(b" ")
        if len(words) != 3 or words[1] != b"blob":
            raise ValueError(f"git holds no file text for {name}")
        start = end + 1
        at = start + int(words[2]) + 1
        texts.append(data[start : at - 1].decode("utf-8", "replace"))
    return texts
