import hashlib
import html
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from email import message_from_bytes
from email import policy as mail_policy
from email.message import Message
from email.parser import BytesHeaderParser
from email.utils import getaddresses, parsedate_to_datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from kgme import events

JOB = "intake"
MAX_CHARS = 20_000
MAX_FROM = 300
MAX_CHECK = 2_000
MAX_PART_HEADER = 2_000
MAX_SUBJECT = 2_000
MAX_NESTED = 20
TOO_LONG = "too long to read whole"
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
HIDDEN = re.compile(r"<(!--|(?:script|style)\b)", re.IGNORECASE | re.ASCII)
HIDDEN_ENDS = {
    "!--": re.compile(r"-->"),
    "script": re.compile(r"</script\s*>", re.IGNORECASE),
    "style": re.compile(r"</style\s*>", re.IGNORECASE),
}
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
CODE_NUMBER = re.compile(r"\b(?!(?:19|20)\d\d\b)\d{4,8}\b|\b\d{3}[ -]\d{3}\b")
CODE_START = re.compile(r"\b(?=[a-z0-9-]{5,12}\b)")
CODE_MIXED = re.compile(r"(?=[a-z0-9-]*\d)[a-z0-9-]*[a-z]")
CODE_RUN = re.compile(r"[a-z0-9-]+")
CODE_LINE = re.compile(r"^[^\S\n]*(?:\d{4,8}|\d{3}[ -]\d{3})[^\S\n]*$", re.MULTILINE)
UNBROKEN = re.compile(r"\S{1000,}")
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


class TooLong(ValueError):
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


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def message_key(head: bytes) -> str:
    parsed = BytesHeaderParser(policy=mail_policy.compat32).parsebytes(head)
    named = [str(value).strip() for value in parsed.get_all("message-id", [])]
    return digest(named[0].encode("utf-8", "replace") if len(named) == 1 and named[0] else head)


def checked_domain(value: str, provider: str) -> str:
    if len(value) > MAX_CHECK or re.search(r'["\\]|[^\x20-\x7e]', value):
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
    addresses = getaddresses(senders) if sum(map(len, senders)) <= MAX_FROM else []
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


def without_hidden(source: str) -> str:
    kept, start, place, unclosed = [], 0, 0, set()
    while found := HIDDEN.search(source, place):
        name, place = found[1].lower(), found.end()
        end = None if name in unclosed else HIDDEN_ENDS[name].search(source, place)
        if end is None:
            unclosed.add(name)
            continue
        kept.append(source[start : found.start()])
        start = place = end.end()
    return "".join([*kept, source[start:]])


def without_tags(tag: re.Pattern, instead: str, source: str) -> str:
    closed = source.rfind(">") + 1
    return tag.sub(instead, source[:closed]) + source[closed:]


def html_text(source: str) -> str:
    shown = without_tags(BLOCK_TAG, "\n", without_hidden(source))
    return html.unescape(without_tags(TAG, "", shown))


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


def check_shape(raw: bytes) -> None:
    low = raw.lower().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    head = low.split(b"\n\n", 1)[0]
    lines = low.replace(b"\n ", b"").replace(b"\n\t", b"").split(b"\n")
    longest = max((len(line) for line in lines if line.startswith(b"content-")), default=0)
    folded = head.replace(b"\n ", b"").replace(b"\n\t", b"").split(b"\n")
    subject = max((len(line) for line in folded if line.startswith(b"subject:")), default=0)
    if longest > MAX_PART_HEADER or subject > MAX_SUBJECT or low.count(b"multipart/") > MAX_NESTED:
        raise ValueError("a message of a shape that is slow to take apart")


def parse_mail(raw: bytes) -> Mail:
    check_shape(raw)
    message = message_from_bytes(raw, policy=mail_policy.default)
    texts: dict[str, list[str]] = {"text/plain": [], "text/html": []}
    names = []
    for part in parts_of(message):
        kind, name = part.get_content_type(), part.get_filename()
        if kind not in texts or name or part.get_content_disposition() == "attachment":
            names.append(name or kind)
        else:
            texts[kind].append(part_text(part))
    found = (str(message["subject"] or ""), *names, *texts["text/plain"], *texts["text/html"])
    if sum(map(len, found)) > MAX_CHARS:
        raise TooLong(TOO_LONG)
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
        attachments=tuple(plain(name) for name in names),
    )


def has_code_token(flat: str) -> bool:
    if CODE_NUMBER.search(flat):
        return True
    seen = 0
    for found in CODE_START.finditer(flat):
        if found.start() < seen:
            continue
        if CODE_MIXED.match(flat, found.start()):
            return True
        seen = CODE_RUN.match(flat, found.start()).end()
    return False


def overlapping(run: re.Match) -> str:
    return " ".join(run[0][at : at + 1000] for at in range(0, len(run[0]), 500))


def has_secret(text: str) -> bool:
    pieces = UNBROKEN.sub(overlapping, text)
    return events.redact(pieces) != pieces


def text_problem(text: str, employer: tuple[str, ...]) -> str:
    low = plain(text).casefold()
    flat = re.sub(r"\s+", " ", low)
    coded = CODE_NOUN.search(flat) and has_code_token(flat)
    if CODE_WORDS.search(flat) or coded or CODE_LINE.search(low) or has_secret(text):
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
