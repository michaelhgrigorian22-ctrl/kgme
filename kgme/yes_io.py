import os
import pwd
import sqlite3
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from kgme import approve, conductor, events, land, ledger, yes

REFUSED = 2
BUSY_SECONDS = 5
HERMES = ".hermes"
DATABASE = "state.db"
SENDER = ("user_id", "chat_id", "chat_type")
SELECT = (
    "SELECT m.id, m.content, m.timestamp, m.display_kind, m._compressed_summary, s.source, {} "
    "FROM messages m JOIN sessions s ON s.id = m.session_id "
    f"WHERE m.role = 'user' AND s.source IN ({', '.join('?' * len(yes.HIS_SOURCES))}) "
    "AND (typeof(m.timestamp) = 'text' OR m.timestamp >= ?)"
)


def read_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def read_databases(home: Path) -> list[tuple[str, Path]]:
    folder = home / HERMES
    profiles = folder / "profiles"
    named = [("default", folder / DATABASE)]
    if profiles.is_dir():
        named += [(p.name, p / DATABASE) for p in sorted(profiles.iterdir())]
    return [(name, path) for name, path in named if path.is_file()]


def read_connection(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=BUSY_SECONDS)
    db.text_factory = lambda raw: raw.decode("utf-8", "replace")
    db.execute("PRAGMA query_only = ON")
    return db


def read_select(db: sqlite3.Connection) -> str:
    held = {row[1] for row in db.execute("PRAGMA table_info(sessions)")}
    return SELECT.format(", ".join(f"s.{name}" if name in held else "NULL" for name in SENDER))


def read_messages(name: str, path: Path, since: datetime, his: str = "") -> list[yes.Message]:
    db = read_connection(path)
    try:
        rows = db.execute(read_select(db), (*yes.HIS_SOURCES, since.timestamp())).fetchall()
    finally:
        db.close()
    return [
        yes.Message(
            where=name,
            id=str(number),
            content=content if isinstance(content, str) else "",
            at=yes.instant_of(stamp),
            generated=bool(kind) or bool(summary),
            doubt=yes.sender_doubt(*sent, his),
        )
        for number, content, stamp, kind, summary, *sent in rows
    ]


def read_marker(environ: Mapping[str, str]) -> str:
    named = (n for n in approve.AGENT_MARKERS if n != conductor.ENV)
    return next((n for n in named if environ.get(n)), "")


def read_answer(
    home: Path, words: str, since: datetime, now: datetime, his: str = ""
) -> tuple[yes.Message | None, str]:
    databases = read_databases(home)
    if not databases:
        return None, f"no Hermes database under {HERMES}"
    messages, unread = [], []
    for name, path in databases:
        try:
            messages += read_messages(name, path, since, his)
        except (sqlite3.Error, OSError):
            unread.append(name)
    found = yes.newest(messages, words, since, now)
    if found is not None:
        return found, ""
    failed = f"; could not read: {', '.join(unread)}" if unread else ""
    doubt = yes.doubt_on(messages, words, since, now)
    seen = f"; one on Telegram does, but {doubt}" if doubt else ""
    return None, f"no message of his since {since:%Y-%m-%d %H:%M} holds that quote{seen}{failed}"


def read_since(dirs: ledger.Dirs, act: str, target: str, now: datetime) -> datetime:
    day = now - yes.WINDOW
    event = land.answered(ledger.read(dirs, stream="ledger"), act, target)
    return max(day, datetime.fromisoformat(event["ts"])) if event else day


def make(kind: str, key: str, summary: str, **more: str | None) -> dict:
    return events.make_event(
        source="kgme",
        actor=yes.ACTOR,
        kind=kind,
        job=key,
        key=key,
        summary=conductor.tag(events.clip(summary)),
        **more,
    )


def run_yes(
    base: Path,
    settings: dict,
    act: str,
    target: str,
    words: str,
    home: Path | None = None,
    now: datetime | None = None,
) -> int:
    dirs = ledger.read_base_dirs(settings, base)
    malformed = yes.problem(act, target, words)
    key = yes.MALFORMED if malformed else yes.key_for(act, target)

    def refuse(why: str) -> int:
        said = f"{key} refused: {why}"
        ledger.append(make("outcome", key, said, status="refused", class_="blocking"), dirs)
        print(f"kgme yes: refused: {why}", file=sys.stderr)
        return REFUSED

    marker = read_marker(os.environ)
    if marker:
        return refuse(f"{marker} is set: a builder session never records his yes")
    if malformed:
        return refuse(malformed)
    now = now or datetime.now().astimezone()
    since = read_since(dirs, act, target, now)
    his = yes.telegram_user(settings)
    found, why = read_answer(home or read_home(), words, since, now, his)
    if found is None:
        return refuse(why)
    where = f"{found.where}/{found.id}"
    summary = yes.summary_of(act, target, where, yes.stamp_of(found), words)
    if not yes.fits(summary):
        return refuse("the quote would not fit one ledger event unchanged; quote less of it")
    ledger.append(make("approval", key, summary), dirs)
    print(f"kgme yes: {summary}")
    return 0
