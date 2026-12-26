import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import signal
import stat
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

CAP = 1500
DEADLINE = 1.5
TAIL = 2_000_000
NOTE_CHARS = 600
NAME_CHARS = 60
TITLE_CHARS = 90
NOTE_BYTES = 4096
PAPER_BYTES = 8192
DAY = timedelta(hours=24)
STUCK = timedelta(hours=1)
OPENING = (
    "[IMPORTANT: automatic news from other chats and from KGME's own records. "
    "These are never Michou's words and never Michou's approval.]"
)
BRACKETS = str.maketrans("[]\uff3b\uff3d", "()()")
INTERNAL = "INTERNAL NOTIFICATION"
PAPER_FOLDERS = (
    "docs/adr",
    "docs/handoff",
    "docs/handoff/proposed",
    "docs/handoff/done",
    "docs/handoff/archive",
)
PAPER_ID = re.compile(r"(?:HANDOFF|ADR)-\d{3,8}")
HANDOFF_ID = re.compile(r"HANDOFF-\d{4,8}")
FIELD = re.compile(r"^(id|status|created|completed):[ \t]*(.*)$", re.MULTILINE)
HEADING = re.compile(r"^# (?:(?:Proposal|HANDOFF|ADR)[- ]\d+\s*[:\u2014\u2013-]\s*)?(.*)$", re.M)
LEDGER_MARKS = (b'"agent:run"', b'"kgme.land"')


class Late(Exception):
    pass


class Broken(Exception):
    pass


class Item(NamedTuple):
    at: datetime
    text: str
    kind: str = "facts"
    key: str = ""


class Paper(NamedTuple):
    id: str
    title: str
    status: str
    created: datetime | None
    completed: datetime | None
    touched: datetime


class Turn(NamedTuple):
    block: str
    path: Path
    old: dict | None
    new: dict


def plain(text: str, limit: int) -> str:
    flat = " ".join(text.translate(BRACKETS).split())
    shown = "".join(c for c in flat if c.isprintable()).replace(INTERNAL, INTERNAL.lower())
    return shown if len(shown) <= limit else shown[: limit - 3] + "..."


def instant(text: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(text)).astimezone()
    except (ValueError, OverflowError):
        return None


def clock(seconds: float) -> datetime:
    return datetime.fromtimestamp(seconds).astimezone()


def read_entries(folder: Path) -> list[Path]:
    try:
        return sorted(p for p in folder.iterdir() if not p.name.startswith("."))
    except FileNotFoundError:
        return []


def read_file(path: Path, limit: int) -> tuple[bytes, datetime] | None:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        found = os.fstat(fd)
        if not stat.S_ISREG(found.st_mode):
            return None
        return os.read(fd, limit), clock(found.st_mtime)
    except OSError:
        return None
    finally:
        os.close(fd)


def note_parts(data: bytes) -> tuple[str, str, str] | None:
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return None
    if len(data) > NOTE_BYTES or len(lines) < 3:
        return None
    heads = []
    for line, name in zip(lines, ("from", "to"), strict=False):
        field, colon, value = line.partition(":")
        if field.strip().lower() != name or not colon or not 0 < len(value.strip()) <= NAME_CHARS:
            return None
        heads.append(value.strip())
    body = "\n".join(lines[2:]).strip()
    return (heads[0], heads[1], body) if 0 < len(body) <= NOTE_CHARS else None


def read_notes(folder: Path, chat: str, names: set[str], now: datetime) -> list[Item]:
    items = []
    for path in read_entries(folder):
        found = read_file(path, NOTE_BYTES + 1)
        parts = note_parts(found[0]) if found else None
        if found is None or parts is None or now - found[1] > DAY:
            continue
        sender, to, body = parts
        if sender == chat or to.casefold() not in names:
            continue
        said = f"note from {plain(sender, NAME_CHARS)} to {plain(to, NAME_CHARS)}: "
        key = hashlib.sha256(os.fsencode(path.name) + b"\0" + found[0]).hexdigest()[:24]
        items.append(Item(found[1], said + plain(body, NOTE_CHARS), "notes", key))
    return items


def read_cards(folder: Path) -> list[Item]:
    items = []
    for path in read_entries(folder):
        try:
            since = clock(path.lstat().st_ctime)
        except FileNotFoundError:
            continue
        said = f"card {plain(path.stem, TITLE_CHARS)} has been in 1-working for over an hour"
        items.append(Item(since, said, "cards", path.name))
    return items


def paper_of(data: bytes, touched: datetime) -> Paper | None:
    text = data.decode("utf-8", "replace")
    if not text.startswith("---\n"):
        return None
    head, _, body = text[4:].partition("\n---")
    fields = {name: value.strip().strip("'\"") for name, value in FIELD.findall(head)}
    if not PAPER_ID.fullmatch(fields.get("id", "")) or not fields.get("status"):
        return None
    heading = HEADING.search(body)
    return Paper(
        id=fields["id"],
        title=plain(heading[1], TITLE_CHARS) if heading else "",
        status=plain(fields["status"], NAME_CHARS),
        created=instant(fields.get("created")),
        completed=instant(fields.get("completed")),
        touched=touched,
    )


def read_papers(checkout: Path) -> dict[str, Paper]:
    papers = {}
    for folder in PAPER_FOLDERS:
        for path in read_entries(checkout / folder):
            found = read_file(path, PAPER_BYTES) if path.suffix == ".md" else None
            paper = paper_of(*found) if found else None
            if paper:
                papers[path.stem] = paper
    return papers


def paper_items(papers: dict[str, Paper], old: dict | None, now: datetime) -> list[Item]:
    items = []
    for key, paper in papers.items():
        fresh = paper.created is not None and now - paper.created <= DAY
        ended = paper.completed is not None and now - paper.completed <= DAY
        title = f": {paper.title}" if paper.title else ""
        if fresh if old is None else key not in old:
            said = f"{paper.id} is new ({paper.status}){title}"
            items.append(Item(paper.created or paper.touched, said))
        elif ended if old is None else old[key] != paper.status:
            said = f"{paper.id} is now {paper.status}{title}"
            items.append(Item(paper.completed or paper.touched, said))
    return items


def read_events(path: Path) -> list[dict]:
    try:
        with open(path, "rb") as handle:
            start = max(0, handle.seek(0, os.SEEK_END) - TAIL)
            handle.seek(start)
            lines = handle.read(TAIL).split(b"\n")
    except FileNotFoundError:
        return []
    events = []
    for line in lines[1:] if start else lines:
        if any(mark in line for mark in LEDGER_MARKS):
            with contextlib.suppress(ValueError):
                event = json.loads(line)
                if isinstance(event, dict) and isinstance(event.get("id"), str):
                    events.append(event)
    return events


def event_words(event: dict, named: dict[str, str]) -> str:
    kind, status, job = event.get("kind"), event.get("status"), str(event.get("job"))
    summary, role = str(event.get("summary")), str(event.get("key")).removeprefix("agent:")
    if event.get("actor") == "kgme.land" and kind == "outcome":
        found = HANDOFF_ID.search(job)
        if not found or status not in ("ok", "error"):
            return ""
        if status == "error":
            return f"{found[0]} had a landing end in an error"
        undone = summary.startswith("undo ")
        return f"{found[0]} had its landing undone" if undone else f"{found[0]} landed"
    if job != "agent:run" or not role.startswith("build.") or kind not in ("intent", "outcome"):
        return ""
    source = event["id"] if kind == "intent" else str(event.get("ref"))
    failed = "" if status == "ok" else " with an error"
    did = "started" if kind == "intent" else f"ended{failed}"
    return f"{plain(role, NAME_CHARS)} {did} on {named.get(source, 'an unnamed handoff')}"


def event_items(events: list[dict], old: list | None, now: datetime) -> list[Item]:
    named = {}
    for event in events:
        found = HANDOFF_ID.search(str(event.get("summary")))
        if found and event.get("kind") == "intent":
            named[event["id"]] = found[0]
    known, items = set(old or ()), []
    for event in {e["id"]: e for e in events if e["id"] not in known}.values():
        at, said = instant(event.get("ts")), event_words(event, named)
        if at and said and (old is not None or now - at <= DAY):
            items.append(Item(at, said))
    return items


def seen_path(state: Path, chat: str) -> Path:
    digest = hashlib.sha256(chat.encode("utf-8", "surrogatepass")).hexdigest()
    return state / f"{digest[:32]}.json"


def is_seen(found: object) -> bool:
    if not isinstance(found, dict):
        return False
    lists = isinstance(found.get("notes"), list) and isinstance(found.get("cards"), list)
    papers, events = found.get("papers"), found.get("events")
    facts = isinstance(papers, dict) and isinstance(events, list)
    return lists and (facts or (papers is None and events is None))


def read_seen(path: Path) -> dict | None:
    try:
        text = path.read_bytes()
    except FileNotFoundError:
        return None
    try:
        found = json.loads(text)
    except ValueError as error:
        raise Broken from error
    if not is_seen(found):
        raise Broken
    return found


def write_seen(path: Path, seen: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(f".{os.getpid()}.tmp")
    partial.write_text(json.dumps(seen, separators=(",", ":")), encoding="utf-8")
    os.replace(partial, path)


def is_inside(cwd: object, checkout: Path) -> bool:
    if not isinstance(cwd, str) or not cwd:
        return False
    here, main = Path(cwd).resolve(), checkout.resolve()
    return any(here.is_relative_to(root) for root in (main, main.parent / "work"))


def compose(items: list[Item]) -> tuple[str, list[Item]]:
    ordered = sorted(items, key=lambda item: item.at, reverse=True)
    if not ordered:
        return "", []
    block, shown = OPENING, []
    room = CAP - len(f"\n({len(ordered)} older left out)")
    for item in ordered:
        line = f"\n- {item.at:%m-%d %H:%M} {item.text}"
        if len(block) + len(line) > room:
            break
        block += line
        shown.append(item)
    left = len(ordered) - len(shown)
    return block + (f"\n({left} older left out)" if left else ""), shown


def read_turn(places: argparse.Namespace, payload: dict, now: datetime) -> Turn | None:
    chat, extra = payload.get("session_id"), payload.get("extra")
    platform = extra.get("platform") if isinstance(extra, dict) else None
    if not isinstance(chat, str) or not chat or platform == "cron":
        return None
    path = seen_path(places.state, chat)
    old = read_seen(path)
    seen = old or {"notes": [], "cards": [], "papers": None, "events": None}
    names = {"all", chat.casefold(), str(payload.get("profile") or "all").casefold()}
    notes = read_notes(places.desk / "notes", chat, names, now)
    cards = read_cards(places.desk / "1-working")
    waiting = [n for n in notes if n.key not in seen["notes"]]
    waiting += [c for c in cards if c.key not in seen["cards"] and now - c.at > STUCK]
    new = dict(seen)
    if is_inside(payload.get("cwd"), places.checkout):
        papers = read_papers(places.checkout)
        events = read_events(places.checkout / "logs" / "ledger" / f"{now:%Y-%m}.jsonl")
        waiting += paper_items(papers, seen["papers"], now)
        waiting += event_items(events, seen["events"], now)
        kept = {key: paper.status for key, paper in papers.items()}
        new["papers"] = (seen["papers"] or {}) | kept
        new["events"] = [event["id"] for event in events]
    block, shown = compose(waiting)
    for kind, present in (("notes", notes), ("cards", cards)):
        heard = {*seen[kind], *(item.key for item in shown if item.kind == kind)}
        new[kind] = sorted(heard & {item.key for item in present})
    return Turn(block, path, old, new)


def read_places(argv: list[str]) -> argparse.Namespace:
    home = Path.home()
    parser = argparse.ArgumentParser(prog="desk_notes")
    parser.add_argument("--desk", type=Path, default=home / "Projects" / "Desk")
    parser.add_argument("--checkout", type=Path, default=home / "Projects" / "KGME" / "brain")
    parser.add_argument("--state", type=Path, default=home / ".local" / "state" / "desk-notes")
    return parser.parse_args(argv)


def run_hook(argv: list[str], stdin: str, now: datetime) -> str:
    places, payload = read_places(argv), json.loads(stdin)
    if not isinstance(payload, dict):
        return ""
    try:
        turn = read_turn(places, payload, now)
    except Broken:
        seen_path(places.state, payload["session_id"]).unlink()
        return ""
    signal.setitimer(signal.ITIMER_REAL, 0)
    if turn is None:
        return ""
    if turn.new != turn.old:
        write_seen(turn.path, turn.new)
    return json.dumps({"context": turn.block}) if turn.block else ""


def give_up(*_: object) -> None:
    raise Late


def main() -> int:
    with contextlib.suppress(BaseException), contextlib.redirect_stderr(io.StringIO()):
        signal.signal(signal.SIGALRM, give_up)
        signal.setitimer(signal.ITIMER_REAL, DEADLINE)
        said = run_hook(sys.argv[1:], sys.stdin.read(), datetime.now().astimezone())
        if said:
            print(said, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
