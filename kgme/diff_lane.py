import hashlib
import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from kgme import cheap, classes, config, events, ledger, review_io
from kgme.review_io import Places

INSTRUCTION = (
    "You review one change against the handoff that asked for it. You have no tree and no"
    " tools: the handoff and the patch below are all you see. Answer with a verdict line,"
    " `VERDICT: PASS` or `VERDICT: BLOCK`, then one line per finding.\n\n"
)
HANDOFF_ID = re.compile(r"HANDOFF-\d{4}")
HEADER = re.compile(r"^(diff --git|---|\+\+\+|rename from|rename to|copy from|copy to) (.*)$")
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\S+')
OCTAL = re.compile(r"[0-7]{3}")
ESCAPES = {"\\": "\\", '"': '"', "t": "\t", "n": "\n", "a": "\a", "b": "\b", "f": "\f",
           "r": "\r", "v": "\v"}  # fmt: skip
SIDES = ("---", "+++")


def build_input(instruction: str, handoff_text: str, patch_text: str) -> str:
    return instruction + handoff_text + patch_text


def unquote(text: str) -> str:
    if not (len(text) >= 2 and text.startswith('"') and text.endswith('"')):
        return text
    body, out, index = text[1:-1], bytearray(), 0
    while index < len(body):
        char = body[index]
        if char != "\\":
            out += char.encode("utf-8")
            index += 1
            continue
        octal = OCTAL.match(body, index + 1)
        if octal:
            out.append(int(octal.group(0), 8) & 0xFF)
            index = octal.end()
            continue
        if index + 1 >= len(body) or body[index + 1] not in ESCAPES:
            raise ValueError(f"the patch quotes a name git would not write: {text}")
        out += ESCAPES[body[index + 1]].encode("utf-8")
        index += 2
    return out.decode("utf-8", "replace")


def git_line_paths(rest: str) -> list[str]:
    found = [unquote(t) if t.startswith('"') else t for t in TOKEN.findall(rest)]
    for match in re.finditer(" ", rest):
        found += [rest[: match.start()], rest[match.end() :]]
    return found


def is_header(lines: list[str], index: int, in_header: bool) -> bool:
    if in_header:
        return True
    line = lines[index]
    following = lines[index + 1] if index + 1 < len(lines) else ""
    previous = lines[index - 1] if index > 0 else ""
    if line.startswith("--- "):
        return following.startswith("+++ ")
    return line.startswith("+++ ") and previous.startswith("--- ")


def patch_paths(patch_text: str) -> list[str]:
    found: list[str] = []
    lines = patch_text.splitlines()
    in_header = False
    for index, line in enumerate(lines):
        if line.startswith("@@"):
            in_header = False
        match = HEADER.match(line)
        if not match:
            continue
        head, rest = match.groups()
        if head == "diff --git":
            in_header = True
            found += git_line_paths(rest)
            continue
        if head in SIDES and not is_header(lines, index, in_header):
            continue
        named = unquote(rest.split("\t", 1)[0])
        if named != "/dev/null":
            found.append(named)
    return found


def tier1_prefixes(settings: dict, root: Path) -> list[str]:
    found: list[str] = []
    base = root.resolve()
    for entry in settings.get("paths", {}).get("tier1_paths", []):
        place = Path(str(entry)).expanduser()
        if not place.is_absolute():
            found.append(str(entry))
            continue
        try:
            found.append(place.resolve().relative_to(base).as_posix())
        except ValueError:
            continue
    return found


def path_problem(path: str, excluded: list[str]) -> str | None:
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or path.startswith("~"):
        return f"{path} is not a plain path inside the repository"
    parts = [p.casefold() for p in pure.parts if p != "."]
    for prefix in excluded:
        wanted = [p.casefold() for p in PurePosixPath(prefix).parts if p != "."]
        for start in range(len(parts)) if wanted else ():
            if parts[start : start + len(wanted)] == wanted:
                return f"{path} reaches {prefix}/, which the diff lane never sends"
    return None


def check_patch(patch_text: str, excluded: list[str]) -> None:
    if not patch_text.strip():
        raise ValueError("the patch is empty")
    if not any(line.startswith("diff --git ") for line in patch_text.splitlines()):
        raise ValueError("the patch has no `diff --git` line")
    for path in patch_paths(patch_text):
        problem = path_problem(path, excluded)
        if problem:
            raise ValueError(problem)


def read_handoff(handoff_id: str, places: Places) -> str:
    if not HANDOFF_ID.fullmatch(handoff_id):
        raise ValueError(f"{handoff_id!r} is not a handoff id (HANDOFF-NNNN)")
    found = review_io.read_handoff_path(places.handoff_dir, handoff_id)
    if found is None:
        raise ValueError(f"{handoff_id} names no adopted handoff")
    if found.is_symlink() or not found.resolve().is_relative_to(places.handoff_dir.resolve()):
        raise ValueError(f"{handoff_id} resolves outside the handoff folder")
    return review_io.read_text(found)


def run_diff(
    model: str,
    provider: str,
    handoff_id: str,
    patch_text: str,
    places: Places,
    send: Callable[[str, str], str],
) -> str:
    settings = config.read_config()
    data_class = classes.read_class(
        settings, provider, model, cheap.read_registry_rows(places.root)
    )
    if data_class in (None, classes.NONE):
        raise ValueError(f"{model} on {provider} is of class {data_class}; nothing is sent")
    handoff_text = read_handoff(handoff_id, places)
    check_patch(patch_text, [*cheap.EXCLUDED, *tier1_prefixes(settings, places.root)])
    text = build_input(INSTRUCTION, handoff_text, patch_text)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    run = events.new_ulid()
    about = f"{model} ({provider}, class {data_class}) on {handoff_id}, input sha256 {digest[:16]}"
    intent = ledger.append(
        events.make_event(
            source="kgme", actor="kgme.diff_lane", kind="intent", job="diff-lane",
            key=f"diff:{handoff_id}", run_id=run, summary=events.clip(f"diff lane: {about}"),
            payload_sha256=digest,
        ),
        places.dirs,
    )  # fmt: skip
    try:
        reply = send(model, text)
    except Exception as error:
        ledger.append(
            events.make_event(
                source="kgme", actor="kgme.diff_lane", kind="outcome", status="error",
                class_=events.classify_failure(f"{type(error).__name__}: {error}"),
                job="diff-lane", key=f"diff:{handoff_id}", run_id=run,
                parent=intent, payload_sha256=digest,
                summary=events.clip(f"diff lane failed: {about}: {type(error).__name__}"),
            ),
            places.dirs,
        )  # fmt: skip
        raise
    ledger.append(
        events.make_event(
            source="kgme", actor="kgme.diff_lane", kind="outcome", status="ok",
            job="diff-lane", key=f"diff:{handoff_id}", run_id=run, parent=intent,
            payload_sha256=digest, summary=events.clip(f"diff lane answered: {about}"),
        ),
        places.dirs,
    )  # fmt: skip
    return reply
