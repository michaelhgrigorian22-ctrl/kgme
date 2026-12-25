import hashlib
import html
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from email import message_from_bytes
from email import policy as mail_policy
from email.message import Message
from email.parser import BytesHeaderParser
from email.utils import getaddresses, parsedate_to_datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from kgme import events

JOB = "intake"
ROUTES = ("drop", "ask", "remind", "prepare")
CAPTURES = {"remind": "remind", "prepare": "task"}
SURE_FLOOR = 0.6
STALE = timedelta(days=7)
ADDRESS = re.compile(r"[a-z0-9._%+-]+@(?P<domain>[a-z0-9-]+(?:\.[a-z0-9-]+)+)")
HOST = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")
BAD_BYTES = re.compile(rb"\r(?!\n)|(?<!\r)\n|\x00")
CHECK_HEADER = "authentication-results"
AUTHOR_HEADERS = {
    "from", "sender", "reply-to", "to", "cc", "subject", "date", "message-id", "mime-version",
    "content-type", "content-transfer-encoding", "dkim-signature",
}  # fmt: skip
COMMENT = re.compile(r"\([^()]*\)")
DMARC = re.compile(r"dmarc ?= ?pass(?: action=none)? header\.from=(?P<domain>[a-z0-9.-]+)")
URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
LINK_SECRET = re.compile(
    r"magic|reset|verif|sign[-_]?in|log[-_]?in|passw|passcode|oauth|[?&/_-]otp", re.IGNORECASE
)
HIDDEN = re.compile(r"<!--.*?-->|<(script|style)\b.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
BLOCK_TAG = re.compile(r"</?(?:br|p|div|li|ul|ol|tr|td|th|table|h[1-6])\b[^>]*>", re.IGNORECASE)
TAG = re.compile(r"<[^>]*>")
CODE_WORDS = re.compile(
    r"pass[\s-]?(?:word|phrase|code)|passwd|mot de passe|contraseña|passwort|kennwort|"
    r"\botps?\b|\b2fa\b|\b(?:two|multi)[\s-]?(?:factor|step)|"
    r"\bone[\s-]?time (?:code|pin|link)|\b(?:code|pin) ?(?:is\b|:)|"
    r"\b(?:verification|security|access|confirmation|log[\s-]?in|sign[\s-]?in|"
    r"authenti\w+|authori[sz]ation|reset|recovery|backup)\s+(?:codes?|pin|key)\b"
)
CODE_NOUN = re.compile(r"\bcodes?\b|\bpin\b|\bcódigo\b")
CODE_TOKEN = re.compile(
    r"\b(?!(?:19|20)\d\d\b)\d{4,8}\b|\b\d{3}[ -]\d{3}\b|"
    r"\b(?=[a-z0-9-]*\d)(?=[a-z0-9-]*[a-z])[a-z0-9-]{5,12}\b"
)
CODE_LINE = re.compile(r"^\s*(?:\d{4,8}|\d{3}[ -]\d{3})\s*$", re.MULTILINE)
BALANCE = re.compile(
    r"\b(?:account|available|current|statement|outstanding|closing)\s+balance\b|"
    r"\bbalance\b[^.\n]{0,40}\d|\b(?:iban|routing number|account number)\b|"
    r"\b(?:\d[ -]?){12,18}\d\b"
)
WORK_MARK = re.compile(
    r"\b(?:company|internal|strictly|proprietary and)\s+(?:confidential|use only)\b|"
    r"\battorney-client\b"
)
CODE_REASON = "holds a code, a password or a sign-in link"
BALANCE_REASON = "holds an account number or a balance"
WORK_REASON = "holds employer material"


class Unready(ValueError):
    pass


@dataclass(frozen=True)
class Rules:
    sender: str
    provider: str
    employer: tuple[str, ...]
    zone: ZoneInfo
    model: str
    threshold: float
    classify: bool


@dataclass(frozen=True)
class Mail:
    subject: str
    sent: str
    text: str
    unread_text: str
    links: tuple[str, ...]
    hosts: tuple[str, ...]
    attachments: tuple[str, ...]


def rules_from(settings: dict) -> Rules:
    table = settings.get("intake")
    if not isinstance(table, dict):
        raise Unready("no [intake] table in kgme.toml")
    sender = str(table.get("sender", "")).strip().lower()
    provider = str(table.get("provider", "")).strip().lower()
    employer = table.get("employer")
    threshold = table.get("threshold", 0.5)
    classify = table.get("classify", True)
    if not ADDRESS.fullmatch(sender):
        raise Unready("[intake] sender is not one mail address")
    if not HOST.fullmatch(provider):
        raise Unready("[intake] provider is not the name the mail provider signs its check with")
    if not isinstance(employer, list) or not employer:
        raise Unready("[intake] employer names nothing to keep out")
    if not all(isinstance(e, str) and len(e.strip()) >= 3 for e in employer):
        raise Unready("[intake] employer holds something other than names of 3 letters or more")
    if isinstance(threshold, bool) or not isinstance(threshold, int | float):
        raise Unready("[intake] threshold is not a number")
    if not 0 < threshold < 1:
        raise Unready("[intake] threshold is not between 0 and 1")
    if not isinstance(classify, bool):
        raise Unready("[intake] classify is not true or false")
    return Rules(
        sender=sender,
        provider=provider,
        employer=tuple(" ".join(plain(e).casefold().split()) for e in employer),
        zone=ZoneInfo(settings["brief"]["timezone"]),
        model=str(table.get("model") or settings["models"]["builder"]),
        threshold=float(threshold),
        classify=classify,
    )


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def checked_domain(value: str, provider: str) -> str:
    if re.search(r'["\\]|[^\x20-\x7e]', value):
        return ""
    flat, before = value.lower(), ""
    while flat != before:
        flat, before = COMMENT.sub(" ", flat), flat
    if "(" in flat or ")" in flat:
        return ""
    name, *results = (" ".join(part.split()) for part in flat.split(";"))
    if name not in (provider, f"{provider} 1"):
        return ""
    found = [r for r in results if r.startswith("dmarc")]
    match = DMARC.fullmatch(found[0]) if len(found) == 1 else None
    return match["domain"] if match else ""


def sender_problem(head: bytes, rules: Rules) -> str:
    if BAD_BYTES.search(head):
        return "broken header lines"
    parsed = BytesHeaderParser(policy=mail_policy.compat32).parsebytes(head)
    if parsed.defects:
        return "broken header lines"
    headers = [(n.lower(), re.sub(r"\r?\n[ \t]*", " ", str(v))) for n, v in parsed.items()]
    names = [name for name, _ in headers]
    senders = [value for name, value in headers if name == "from"]
    addresses = getaddresses(senders)
    if len(senders) != 1 or len(addresses) != 1 or addresses[0][1].lower() != rules.sender:
        return "not from Instinct's address"
    if CHECK_HEADER not in names:
        return "no sender check"
    if names.count(CHECK_HEADER) > 1:
        return "more than one sender check"
    place = names.index(CHECK_HEADER)
    if AUTHOR_HEADERS & set(names[:place]):
        return "the sender check is among the sender's own headers"
    if checked_domain(headers[place][1], rules.provider) != rules.sender.partition("@")[2]:
        return "failed the sender check"
    return ""


def plain(text: str) -> str:
    kept = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    return "".join(
        " " if unicodedata.category(c) == "Cc" and c != "\n" else c
        for c in kept
        if unicodedata.category(c) != "Cf"
    )


def html_text(source: str) -> str:
    shown = BLOCK_TAG.sub("\n", HIDDEN.sub("", source))
    return html.unescape(TAG.sub("", shown))


def parts_of(message: Message) -> Iterator[Message]:
    if message.get_content_maintype() != "multipart":
        yield message
        return
    children = message.get_payload()
    if not isinstance(children, list):
        raise ValueError("a multipart message with no parts")
    for child in children:
        yield from parts_of(child)


def part_text(part: Message) -> str:
    data = part.get_payload(decode=True) or b""
    try:
        return data.decode(part.get_content_charset() or "utf-8", "replace")
    except LookupError:
        return data.decode("utf-8", "replace")


def host_of(link: str) -> str:
    try:
        return urlsplit(link if "://" in link else f"https://{link}").hostname or "unreadable"
    except ValueError:
        return "unreadable"


def without_links(text: str) -> str:
    return URL.sub(lambda m: f"(link: {host_of(m.group(0))})", text)


def parse_mail(raw: bytes) -> Mail:
    message = message_from_bytes(raw, policy=mail_policy.default)
    texts: dict[str, list[str]] = {"text/plain": [], "text/html": []}
    attachments = []
    for part in parts_of(message):
        kind, name = part.get_content_type(), part.get_filename()
        if kind not in texts or name or part.get_content_disposition() == "attachment":
            attachments.append(plain(name or kind))
        else:
            texts[kind].append(part_text(part))
    typed = plain("\n".join(texts["text/plain"]))
    source = "\n".join(texts["text/html"])
    shown = plain(html_text(source))
    subject = plain(str(message["subject"] or "")).strip()
    everything = "\n".join((subject, typed, plain(html.unescape(source)), shown))
    links = tuple(dict.fromkeys(URL.findall(everything)))
    first, second = (typed, shown) if typed.strip() else (shown, "")
    try:
        sent = parsedate_to_datetime(str(message["date"])).isoformat()
    except ValueError:
        sent = ""
    return Mail(
        subject=without_links(subject),
        sent=sent,
        text=without_links(first).strip(),
        unread_text=without_links(second).strip(),
        links=links,
        hosts=tuple(dict.fromkeys(host_of(link) for link in links)),
        attachments=tuple(attachments),
    )


def text_problem(text: str, employer: tuple[str, ...]) -> str:
    low = plain(text).casefold()
    flat = re.sub(r"\s+", " ", low)
    coded = CODE_NOUN.search(flat) and CODE_TOKEN.search(flat)
    if CODE_WORDS.search(flat) or coded or CODE_LINE.search(low) or events.redact(text) != text:
        return CODE_REASON
    if BALANCE.search(flat):
        return BALANCE_REASON
    named = any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", flat) for term in employer)
    return WORK_REASON if named or WORK_MARK.search(flat) else ""


def screen_problem(mail: Mail, employer: tuple[str, ...]) -> str:
    if any(LINK_SECRET.search(link) for link in mail.links):
        return CODE_REASON
    pieces = (mail.subject, mail.text, mail.unread_text, *mail.hosts, *mail.attachments)
    return text_problem("\n".join(pieces), employer)


def item_id(title: str, due: str | None) -> str:
    words = " ".join(re.findall(r"\w+", title.casefold()))
    return digest(f"{words}\0{(due or 'none')[:10]}".encode())


def due_instant(due: str, zone: ZoneInfo) -> datetime:
    if "T" in due:
        return datetime.fromisoformat(due)
    return datetime.combine(date.fromisoformat(due), time(23, 59), tzinfo=zone)


def due_words(due: str | None, now: datetime, zone: ZoneInfo) -> str | None:
    if due is None:
        return None
    today = now.astimezone(zone).date().isoformat()
    if "T" in due or due == today:
        return due_instant(due, zone).astimezone(zone).strftime("%Y-%m-%d %H:%M")
    return due


def route_of(item: dict, now: datetime, zone: ZoneInfo) -> tuple[str, str]:
    late = now - due_instant(item["due"], zone) if item["due"] else timedelta(0)
    if late > STALE:
        return "drop", f"its date passed more than {STALE.days} days ago"
    if late > timedelta(0):
        return "ask", "its date has passed"
    if item["sure"] < SURE_FLOOR:
        return "ask", "the reading is not sure enough"
    if item["kind"] == "work":
        return "prepare", "work with a clear ask"
    if item["due"] is None:
        return "ask", "no date to remind him by"
    return "remind", "a date to keep"


def routed(item: dict, now: datetime, zone: ZoneInfo) -> dict:
    route, reason = route_of(item, now, zone)
    status = "dropped" if route == "drop" else "pending"
    return {**item, "route": route, "reason": reason, "status": status}


def merged(old: dict | None, new: dict, message: str, now: datetime, zone: ZoneInfo) -> dict:
    if old is None:
        return routed({**new, "changed": False, "messages": [message]}, now, zone)
    later = {k: old[k] if v is None or v == [] else v for k, v in new.items()}
    if old["due"] and "T" in old["due"] and "T" not in (new["due"] or ""):
        later["due"] = old["due"]
    differs = any(later[k] != old[k] for k in ("due", "asked", "who", "project"))
    item = {**old, **later, "messages": list(dict.fromkeys([*old["messages"], message]))}
    if old["status"] == "pending":
        return routed(item, now, zone)
    return {**item, "changed": old["changed"] or differs}


def item_line(ident: str, item: dict) -> str:
    who = f", asked by {item['who']}" if item["who"] else ""
    changed = "; details changed since" if item["changed"] else ""
    return (
        f"{ident} {item['route']}: {item['title']} (due {item['due'] or 'not said'}{who}); "
        f"{item['reason']}{changed}"
    )


def list_lines(state: dict) -> list[str]:
    lines = []
    for status in ("pending", "asked", "filed"):
        found = {i: item for i, item in state["items"].items() if item["status"] == status}
        shown = {i: t for i, t in found.items() if status == "pending" or t["changed"]}
        lines += [f"{status}: {item_line(i, t)}" for i, t in shown.items()]
    for name in ("dropped", "held"):
        lines += [f"{name}: {row['what']} at {row['at']}: {row['reason']}" for row in state[name]]
    return lines
