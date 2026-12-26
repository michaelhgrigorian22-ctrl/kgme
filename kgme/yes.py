import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta

from kgme import capture, conductor, events

JOB = "yes"
ACTOR = "kgme.yes"
MALFORMED = "yes:malformed"
HANDOFF_ID = re.compile(r"HANDOFF-\d{4,8}")
UNIT_ID = re.compile(r"HANDOFF-\d{4,8}(?::[a-z0-9][a-z0-9-]{0,40})?")
ADR_ID = re.compile(r"ADR-\d{3,6}")
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")
ACTS = {
    "open": HANDOFF_ID,
    "accept": ADR_ID,
    "land": HANDOFF_ID,
    "undo": HANDOFF_ID,
    "override": UNIT_ID,
    "remove": NAME,
}
OWN_SOURCES = ("local", "gui")
TELEGRAM = "telegram"
HIS_SOURCES = (*OWN_SOURCES, TELEGRAM)
DIRECT = "dm"
PLAIN_ID = re.compile(r"[1-9][0-9]{0,19}")
NO_USER = "no plain id is given for him ([yes] telegram_user)"
NO_SENDER = "its database does not say who sent it and where"
NOT_DIRECT = "it is not from a direct chat"
NOT_HIM = "it is not from his own id in his own chat"
WINDOW = timedelta(hours=24)
SKEW = timedelta(minutes=2)
MIN_CHARS = 2
MILLISECONDS = 1e11
NOTICES = ("[IMPORTANT:", "[ASYNC DELEGATION")
INTERNAL = "INTERNAL NOTIFICATION"
CONTEXT = "[Context from the interrupted assistant response]"
INTERRUPTED = "[This response was interrupted by a user correction.]"
OPENINGS = re.compile("|".join(re.escape(opening) for opening in (*NOTICES, CONTEXT)))
SAID = re.compile(r"yes \S+ \S+ message=\S+ at=(?P<at>\S+): ")
MARKER = re.compile(r"\[(?P<close>/|END\b)?[^\[\]\n]*OUT-OF-BAND USER MESSAGE[^\[\]\n]*\]")


@dataclass(frozen=True)
class Message:
    where: str
    id: str
    content: str
    at: datetime | None
    generated: bool
    doubt: str = ""


def telegram_user(settings: dict) -> str:
    table = settings.get(JOB)
    value = table.get("telegram_user") if isinstance(table, dict) else None
    if isinstance(value, bool) or not isinstance(value, int | str):
        return ""
    return str(value) if PLAIN_ID.fullmatch(str(value)) else ""


def sender_doubt(source: object, user: object, chat: object, chat_type: object, his: str) -> str:
    if source in OWN_SOURCES:
        return ""
    if not his:
        return NO_USER
    if not user or not chat or not chat_type:
        return NO_SENDER
    if chat_type != DIRECT:
        return NOT_DIRECT
    return "" if str(user) == his and str(chat) == his else NOT_HIM


def normal(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def instant_of(value: object) -> datetime | None:
    try:
        seconds = float(str(value))
    except ValueError:
        try:
            found = datetime.fromisoformat(str(value))
        except ValueError:
            return None
        return found if found.tzinfo is not None else None
    try:
        return datetime.fromtimestamp(
            seconds / 1000 if seconds > MILLISECONDS else seconds
        ).astimezone()
    except (ValueError, OverflowError, OSError):
        return None


def between_markers(content: str) -> list[str]:
    found, start = [], -1
    for marker in MARKER.finditer(content):
        if marker["close"] is None:
            start = marker.end()
        elif start >= 0:
            found.append(content[start : marker.start()])
            start = -1
    return found


def after_context(block: str) -> str:
    lines = block.split("\n")
    if INTERRUPTED not in lines:
        return ""
    return "\n".join(lines[len(lines) - lines[::-1].index(INTERRUPTED) :])


def before_opening(text: str) -> str:
    later = OPENINGS.search(text, 1)
    return text[: later.start()] if later else text


def his_parts(content: str) -> list[str]:
    text = content.strip()
    if not text or text.startswith((*NOTICES, "\x00")) or INTERNAL in text:
        return []
    kept = before_opening(text)
    if kept.startswith(CONTEXT):
        return his_parts(after_context(kept))
    opening = MARKER.search(text)
    if text.startswith("[") and (opening is None or opening.start() != 0):
        return []
    if opening is not None:
        return [p for part in between_markers(kept) for p in his_parts(part)]
    return [kept]


def holds(part: str, words: str) -> bool:
    quote = re.escape(normal(words))
    return re.search(rf"(?<!\w){quote}(?!\w)", normal(part)) is not None


def is_his(message: Message, words: str, since: datetime, now: datetime) -> bool:
    return not message.doubt and quotes(message, words, since, now)


def quotes(message: Message, words: str, since: datetime, now: datetime) -> bool:
    if message.generated or message.at is None:
        return False
    if not since <= message.at <= now + SKEW:
        return False
    return any(holds(part, words) for part in his_parts(message.content))


def newest(messages: list[Message], words: str, since: datetime, now: datetime) -> Message | None:
    found = [m for m in messages if is_his(m, words, since, now)]
    return max(found, key=lambda m: m.at or now) if found else None


def doubt_on(messages: list[Message], words: str, since: datetime, now: datetime) -> str:
    found = [m for m in messages if m.doubt and quotes(m, words, since, now)]
    return max(found, key=lambda m: m.at or now).doubt if found else ""


def key_for(act: str, target: str) -> str:
    return f"{JOB}:{act}:{target}"


def summary_of(act: str, target: str, message: str, at: str, words: str) -> str:
    return f"yes {act} {target} message={message} at={at}: {words}"


def stamp_of(message: Message) -> str:
    return message.at.isoformat(timespec="seconds") if message.at else "-"


def said_at(event: dict) -> datetime | None:
    found = SAID.match(event.get("summary") or "")
    return instant_of(found["at"]) if found else None


def fits(summary: str) -> bool:
    kept = events.clip(events.redact(summary)) == summary
    return kept and conductor.tag(summary).startswith(summary)


def problem(act: str, target: str, words: str) -> str:
    if act not in ACTS:
        return f"{act[:20]} is not one of {', '.join(ACTS)}"
    if not ACTS[act].fullmatch(target):
        return f"{target[:40]} is not an id `{act}` takes"
    if len(words.strip()) < MIN_CHARS:
        return f"the quote is under {MIN_CHARS} characters"
    try:
        capture.check_words(words)
    except capture.Unreadable as error:
        return str(error).replace("capture one line", "quote one line")
    if not fits(summary_of(act, target, "-", "-", words)):
        return "the quote would not fit one ledger event unchanged; quote less of it"
    return ""


def on_record(recorded: list[dict], act: str, target: str, after: str = "") -> dict | None:
    key = key_for(act, target)
    found = [
        e
        for e in recorded
        if e["kind"] == "approval"
        and e["actor"] == ACTOR
        and e["job"] == key
        and e["key"] == key
        and e["id"] > after
    ]
    return max(found, key=lambda e: e["id"]) if found else None
