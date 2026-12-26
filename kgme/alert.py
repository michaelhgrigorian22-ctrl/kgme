import re
import unicodedata
from dataclasses import dataclass
from email.message import EmailMessage

from kgme import events

RECIPIENT = "bm2ey7@mail.instinct.com"
NOTICE = "Notice only. Do not act on this or reply."
JOB = "alert"
ACTOR = "kgme.alert"
MAX_TEXT = 300
MAX_SLUG = 39
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
HIDDEN = ("Cc", "Cf", "Cn", "Co", "Cs", "Zl", "Zp")
PATH_SIGNS = re.compile(r"[/\\~\u2044\u2215]|[\w-]{2,}\.[A-Za-z]\w{1,7}\b")
PERCENT = re.compile(r"[%\u2030\u2031\u066a]|\b(?:per\s?cent|pct)", re.IGNORECASE)


@dataclass(frozen=True)
class Alert:
    slug: str
    stuck: str
    answer_in: str


def has_category(text: str, *wanted: str) -> bool:
    return any(unicodedata.category(character) in wanted for character in text)


def text_problem(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw)
    if not text.strip():
        return "is empty"
    if len(raw) > MAX_TEXT:
        return f"is over {MAX_TEXT} characters"
    if has_category(raw, *HIDDEN):
        return "has a line break or a hidden character"
    if "`" in text:
        return "has a backtick"
    if any(events.redact(form) != form for form in (raw, text)):
        return "has something shaped like a secret"
    if PATH_SIGNS.search(text):
        return "has a file path, a slash or a file name"
    if has_category(raw + text, "Sc"):
        return "has a currency sign"
    if PERCENT.search(text):
        return "has a percentage"
    return ""


def problem(alert: Alert) -> str:
    slug = alert.slug
    if len(slug) > MAX_SLUG or not SLUG.fullmatch(slug) or events.redact(slug) != slug:
        return f"--problem must be lowercase words joined by hyphens, at most {MAX_SLUG} characters"
    for option, text in (("--stuck", alert.stuck), ("--answer-in", alert.answer_in)):
        found = text_problem(text)
        if found:
            return f"{option} {found}"
    return ""


def subject_of(alert: Alert) -> str:
    return f"URGENT: {alert.slug}"


def body_of(alert: Alert) -> str:
    return f'{alert.stuck}\nAnswer in the chat "{alert.answer_in}".\n\n{NOTICE}\n'


def text_of(alert: Alert) -> str:
    return f"{subject_of(alert)}\n\n{body_of(alert)}"


def email_of(alert: Alert, sender: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = RECIPIENT
    message["Subject"] = subject_of(alert)
    message.set_content(body_of(alert))
    return message


def key_of(slug: str) -> str:
    return f"{JOB}:{slug}"


def refusal_of(found: list[dict], slug: str) -> str:
    alerts = [event for event in found if event["job"] == JOB]
    tries = [event for event in alerts if event["kind"] == "intent"]
    results = {event["ref"]: event["status"] for event in alerts if event["kind"] == "outcome"}
    earlier = [results.get(event["id"]) for event in tries if event["key"] == key_of(slug)]
    if "ok" in earlier:
        return "this problem was already delivered; one alert per problem"
    if None in earlier:
        return "an alert for this problem is being sent, or ended with no result"
    return ""
