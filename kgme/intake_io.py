import fcntl
import imaplib
import json
import os
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

from kgme import events, intake, intake_extract, ledger, paths, picker_io

ACTOR = "kgme.intake"
READ_KEY = "intake:read"
MAIL_KEY = "intake:mail:"
ITEM_KEY = "intake:item:"
WINDOW = timedelta(days=30)
FIRST_WAIT = timedelta(minutes=5)
LONGEST_WAIT = timedelta(days=1)
MAX_NEW = 20
HEAD_BYTES = 100_000
MAIL_BYTES = 1_000_000
FINAL = ("read", "dropped", "held")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
Call = Callable[[str, str, str], str]


class MailError(Exception):
    pass


class Mailbox(Protocol):
    def select(self, mailbox: str, readonly: bool) -> tuple: ...

    def uid(self, command: str, *args: str) -> tuple: ...


def fetch_answer(call: Callable, *args, **named) -> list:
    try:
        kind, data = call(*args, **named)
    except (imaplib.IMAP4.error, OSError) as error:
        raise MailError(type(error).__name__) from error
    if kind != "OK":
        raise MailError("the mail server refused")
    return data


def fetch_uids(mailbox: Mailbox, since: date) -> list[str]:
    fetch_answer(mailbox.select, "INBOX", readonly=True)
    day = f"{since.day}-{MONTHS[since.month - 1]}-{since.year}"
    data = fetch_answer(mailbox.uid, "SEARCH", "SINCE", day)
    found = (data[0] or b"").decode("ascii", "replace").split() if data else []
    return sorted((uid for uid in found if uid.isdecimal()), key=int)


def fetch_bytes(mailbox: Mailbox, uid: str, section: str, size: int) -> bytes:
    data = fetch_answer(mailbox.uid, "FETCH", uid, f"(BODY.PEEK[{section}]<0.{size}>)")
    return next((row[1] for row in data if isinstance(row, tuple)), b"")


def read_folder(base: Path, settings: dict) -> Path:
    return paths.scratch_dir(settings, ledger.read_record_root(base)) / intake.JOB


def read_state(folder: Path) -> dict:
    path = folder / "state.json"
    if not path.exists():
        return {"messages": {}, "items": {}, "dropped": [], "held": [], "last_run": ""}
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    temp = path.with_suffix(".tmp")
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def write_state(folder: Path, state: dict) -> None:
    write_json(folder / "state.json", state)


@contextmanager
def write_locked(base: Path, settings: dict) -> Iterator[Path | None]:
    folder, refused = read_folder(base, settings), ledger.read_worktree_refusal(base)
    if refused:
        print(f"kgme intake: {refused}", file=sys.stderr)
        yield None
        return
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "lock", "a") as held:
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("kgme intake: another intake run is going; try again", file=sys.stderr)
            folder = None
        yield folder


def read_weights(folder: Path) -> dict[int, float] | None:
    path = folder / "model.json"
    if not path.exists():
        return intake_extract.train_weights(intake_extract.INJECTIONS, intake_extract.ORDINARY)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return intake_extract.weights_from(data.get("weights") if isinstance(data, dict) else None)


def write_event(dirs: ledger.Dirs, kind: str, key: str, summary: str, **more) -> dict:
    named = {"source": "kgme", "actor": ACTOR, "kind": kind, "job": intake.JOB, "key": key}
    event = events.make_event(**named, summary=events.clip(summary), **more)
    ledger.append(event, dirs)
    return event


def write_note(dirs: ledger.Dirs, key: str, summary: str) -> str:
    return write_event(dirs, "note", key, summary)["id"]


def write_intent(dirs: ledger.Dirs, key: str, summary: str) -> dict:
    for left in ledger.open_intents(intake.JOB, dirs):
        if left["key"] == key:
            write_outcome(dirs, left, "the run ended before its outcome", "transient")
    return write_event(dirs, "intent", key, summary)


def write_outcome(dirs: ledger.Dirs, intent: dict, summary: str, failed: str = "") -> None:
    answers = {"run_id": intent["run_id"], "ref": intent["id"], "parent": intent["id"]}
    status = {"status": "error" if failed else "ok", "class_": failed or None}
    write_event(dirs, "outcome", intent["key"], summary, **answers, **status)


def put_message(state: dict, key: str, message: dict, reason: str) -> None:
    what, result = f"message {key}", message["result"]
    before = [row for row in state["held"] if row["what"] == what and row["reason"] == reason]
    state["messages"][key] = message
    state["held"] = [row for row in state["held"] if row["what"] != what]
    if result in ("dropped", "held", "waiting"):
        row = {"what": what, "at": message["at"], "reason": reason}
        state["dropped" if result == "dropped" else "held"].append(before[0] if before else row)


def is_released(message: dict) -> bool:
    return message.get("result") == "released" or message.get("released", False)


def put_dropped(state: dict, ident: str, at: str, reason: str) -> None:
    what = f"item {ident} {state['items'][ident]['title']}"
    state["dropped"].append({"what": what, "at": at, "reason": reason})


def run_message(
    raw: bytes, weights: dict | None, rules: intake.Rules, now: datetime, call: Call,
    released: bool,
) -> tuple[str, str, list[dict]]:  # fmt: skip
    try:
        mail = intake.parse_mail(raw)
    except intake.TooLong:
        return "held", intake.TOO_LONG, []
    except Exception:
        return "held", "could not be parsed", []
    problem = intake.screen_problem(mail, rules.employer)
    if problem:
        return "dropped", problem, []
    problem = intake_extract.hold_problem(mail, weights, rules, released)
    if problem:
        return "waiting" if problem == intake_extract.UNTRAINED else "held", problem, []
    prompt = intake_extract.extract_prompt(mail, now, rules.zone)
    reply = call(rules.model, intake_extract.SYSTEM, prompt)
    if not reply:
        return "failed", "the extractor gave no answer", []
    items = intake_extract.parse_reply(reply, mail, rules.zone)
    if items is None:
        return "dropped", "malformed extraction", []
    said = "\n".join(str(v) for item in items for v in item.values() if isinstance(v, str))
    problem = intake.text_problem(said, rules.employer)
    if problem:
        return "dropped", problem, []
    if not items:
        return "dropped", "nothing asked or due in it", []
    listed = {"links": list(mail.hosts), "attachments": list(mail.attachments)}
    return "read", "", [{**item, **listed} for item in items]


def record_message(
    dirs: ledger.Dirs, state: dict, key: str, now: datetime,
    found: tuple[str, str, list[dict]], zone: ZoneInfo,
) -> None:  # fmt: skip
    result, reason, items = found
    at = now.isoformat(timespec="seconds")
    message = {"first": at, "tries": 0, **state["messages"].get(key, {}), "at": at}
    message["released"] = result == "failed" and is_released(message)
    message["result"] = result
    if result == "failed":
        wait = min(FIRST_WAIT * 2 ** min(message["tries"], 20), LONGEST_WAIT)
        message |= {"tries": message["tries"] + 1, "again": (now + wait).isoformat()}
    for item in items:
        ident = intake_extract.item_id(item["title"], item["due"])
        old = state["items"].get(ident)
        item = {**intake_extract.merged(old, item, key, now, zone), "at": at}
        state["items"][ident] = item
        write_note(dirs, f"{ITEM_KEY}{ident}", intake_extract.item_note(item, key))
        if item["status"] == "dropped" and (old is None or old["status"] != "dropped"):
            put_dropped(state, ident, at, item["reason"])
    if result in FINAL:
        summary = f"{result}: {reason}" if reason else result
        message["note"] = write_note(dirs, f"{MAIL_KEY}{key}", summary)
    put_message(state, key, message, reason)


def oldest_day(state: dict, now: datetime) -> date:
    open_ones = [m for m in state["messages"].values() if m["result"] in ("failed", "released")]
    return (min([now, *(datetime.fromisoformat(m["first"]) for m in open_ones)]) - WINDOW).date()


def run_mail(
    mailbox: Mailbox, folder: Path, state: dict, dirs: ledger.Dirs, rules: intake.Rules,
    now: datetime, call: Call, counts: Counter,
) -> None:  # fmt: skip
    weights = read_weights(folder)
    for uid in fetch_uids(mailbox, oldest_day(state, now)):
        head = fetch_bytes(mailbox, uid, "HEADER", HEAD_BYTES)
        problem = intake.sender_problem(head, rules)
        if problem:
            counts[problem] += 1
            continue
        key = intake.message_key(head)
        known = state["messages"].get(key, {"result": ""})
        if known["result"] in FINAL:
            continue
        if known["result"] == "failed" and now < datetime.fromisoformat(known["again"]):
            counts["waiting to be tried again"] += 1
            continue
        if counts["new"] >= MAX_NEW:
            counts["left for the next run"] += 1
            continue
        raw = fetch_bytes(mailbox, uid, "", MAIL_BYTES)
        if not raw.startswith(head):
            counts["changed between two reads"] += 1
            continue
        if len(raw) >= MAIL_BYTES:
            found = ("held", "larger than KGME reads", [])
        else:
            found = run_message(raw, weights, rules, now, call, is_released(known))
        counts["new"] += 1
        record_message(dirs, state, key, now, found, rules.zone)
        write_state(folder, state)
        counts[found[0]] += 1
        if found[0] == "failed":
            return


def run_read(
    folder: Path, state: dict, dirs: ledger.Dirs, rules: intake.Rules, mailbox: Mailbox,
    now: datetime, call: Call = picker_io.run_claude,
) -> int:  # fmt: skip
    counts: Counter = Counter()
    intent = write_intent(dirs, READ_KEY, "intake read")
    try:
        run_mail(mailbox, folder, state, dirs, rules, now, call, counts)
        state["last_run"] = now.isoformat(timespec="seconds")
        write_state(folder, state)
    except MailError as error:
        write_outcome(dirs, intent, f"the mailbox could not be read: {error}", "transient")
        print(f"kgme intake: the mailbox could not be read: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        write_outcome(dirs, intent, f"failed: {type(error).__name__}", "blocking")
        raise
    summary = "; ".join(f"{name} {count}" for name, count in counts.items()) or "nothing new"
    write_outcome(dirs, intent, summary, "transient" if counts["failed"] else "")
    print(f"kgme intake: {summary}")
    return 1 if counts["failed"] else 0
