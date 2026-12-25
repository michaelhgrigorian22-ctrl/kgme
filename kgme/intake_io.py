import fcntl
import imaplib
import json
import os
import sys
from collections import Counter
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Protocol

from kgme import (
    brief_read,
    capture_io,
    events,
    intake,
    intake_extract,
    ledger,
    paths,
    picker_io,
)

ACTOR = "kgme.intake"
READ_KEY = "intake:read"
WINDOW = timedelta(days=30)
MAX_NEW = 20
MAX_ATTEMPTS = 3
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
        return {"messages": {}, "items": {}, "dropped": [], "held": []}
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


def write_lock(folder: Path) -> int | None:
    folder.mkdir(parents=True, exist_ok=True)
    held = os.open(folder / "lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(held)
        return None
    return held


def read_weights(folder: Path) -> dict[int, float] | None:
    try:
        data = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return intake_extract.weights_from(data.get("weights") if isinstance(data, dict) else None)


def run_train(base: Path, settings: dict) -> int:
    folder = read_folder(base, settings)
    folder.mkdir(parents=True, exist_ok=True)
    rows = (intake_extract.INJECTIONS, intake_extract.ORDINARY)
    weights = {str(k): v for k, v in intake_extract.train_weights(*rows).items()}
    write_json(folder / "model.json", {"trained_on": "planted examples", "weights": weights})
    print(f"kgme intake: trained on {len(rows[0])} planted injections, {len(rows[1])} plain lines")
    return 0


def write_intent(dirs: ledger.Dirs, key: str, summary: str) -> dict:
    for left in ledger.open_intents(intake.JOB, dirs):
        if left["key"] == key:
            write_outcome(dirs, left, "the run ended before its outcome", "transient")
    event = events.make_event(
        source="kgme", actor=ACTOR, kind="intent", job=intake.JOB, key=key, summary=summary
    )
    ledger.append(event, dirs)
    return event


def write_outcome(dirs: ledger.Dirs, intent: dict, summary: str, failed: str = "") -> None:
    event = events.make_event(
        source="kgme",
        actor=ACTOR,
        kind="outcome",
        job=intake.JOB,
        key=intent["key"],
        run_id=intent["run_id"],
        ref=intent["id"],
        parent=intent["id"],
        status="error" if failed else "ok",
        class_=failed or None,
        summary=events.clip(summary),
    )
    ledger.append(event, dirs)


def read_filed(dirs: ledger.Dirs) -> set[str]:
    return {event["key"] for event in ledger.read_ok_intents(intake.JOB, dirs)}


def mark_filed(state: dict, filed: set[str]) -> None:
    for ident, item in state["items"].items():
        if f"intake:file:{ident}" in filed:
            item["status"] = "filed"
            item.pop("filing", None)


def run_message(
    raw: bytes, weights: dict | None, rules: intake.Rules, now: datetime, call: Call
) -> tuple[str, str, list[dict]]:
    try:
        mail = intake.parse_mail(raw)
    except Exception:
        return "held", "could not be parsed", []
    problem = intake.screen_problem(mail, rules.employer)
    if problem:
        return "dropped", problem, []
    problem = intake_extract.hold_problem(mail, weights, rules)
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
    state: dict, key: str, now: datetime, found: tuple[str, str, list[dict]], rules: intake.Rules
) -> str:
    result, reason, items = found
    at = now.isoformat(timespec="seconds")
    tries = state["messages"].get(key, {}).get("tries", 0) + (result == "failed")
    if tries >= MAX_ATTEMPTS and result == "failed":
        result, reason = "held", f"the extractor gave no answer {MAX_ATTEMPTS} times"
    state["messages"][key] = {"result": result, "at": at, "tries": tries}
    state["held"] = [row for row in state["held"] if row["what"] != f"message {key}"]
    row = {"what": f"message {key}", "at": at, "reason": reason}
    if result == "dropped":
        state["dropped"].append(row)
    elif result in ("held", "waiting"):
        state["held"].append(row)
    for item in items:
        ident = intake.item_id(item["title"], item["due"])
        old = state["items"].get(ident)
        item = intake.merged(old, item, key, now, rules.zone)
        state["items"][ident] = item
        if item["status"] == "dropped" and (old is None or old["status"] != "dropped"):
            what = f"item {ident} {item['title']}"
            state["dropped"].append({"what": what, "at": at, "reason": item["reason"]})
    return result


def run_mail(
    mailbox: Mailbox, folder: Path, state: dict, filed: set[str], rules: intake.Rules,
    now: datetime, call: Call, counts: Counter,
) -> None:  # fmt: skip
    weights = read_weights(folder)
    for uid in fetch_uids(mailbox, (now - WINDOW).date()):
        head = fetch_bytes(mailbox, uid, "HEADER", HEAD_BYTES)
        problem = intake.sender_problem(head, rules)
        if problem:
            counts[problem] += 1
            continue
        key = intake.digest(head)
        if state["messages"].get(key, {}).get("result") in FINAL:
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
            found = run_message(raw, weights, rules, now, call)
        counts["new"] += 1
        result = record_message(state, key, now, found, rules)
        mark_filed(state, filed)
        write_state(folder, state)
        counts[result] += 1
        if result == "failed":
            return


def run_read(
    base: Path, settings: dict, mailbox: Mailbox, now: datetime | None = None,
    call: Call = picker_io.run_claude,
) -> int:  # fmt: skip
    try:
        rules = intake.rules_from(settings)
    except intake.Unready as unready:
        print(f"kgme intake: not ready: {unready}", file=sys.stderr)
        return 2
    refused = ledger.read_worktree_refusal(base)
    if refused:
        print(f"kgme intake: {refused}", file=sys.stderr)
        return 2
    now = now or datetime.now().astimezone()
    folder, dirs = read_folder(base, settings), ledger.read_base_dirs(settings, base)
    lock = write_lock(folder)
    if lock is None:
        print("kgme intake: another intake run is going; try again", file=sys.stderr)
        return 2
    counts: Counter = Counter()
    try:
        intent = write_intent(dirs, READ_KEY, "intake read")
        try:
            state, filed = read_state(folder), read_filed(dirs)
            mark_filed(state, filed)
            run_mail(mailbox, folder, state, filed, rules, now, call, counts)
        except MailError as error:
            write_outcome(dirs, intent, f"the mailbox could not be read: {error}", "transient")
            print(f"kgme intake: the mailbox could not be read: {error}", file=sys.stderr)
            return 1
        except Exception as error:
            write_outcome(dirs, intent, f"failed: {type(error).__name__}", "blocking")
            raise
        summary = "; ".join(f"{name} {count}" for name, count in counts.items()) or "nothing new"
        write_outcome(dirs, intent, summary, "transient" if counts["failed"] else "")
        print("\n".join([f"kgme intake: {summary}", *intake.list_lines(state)]))
        return 1 if counts["failed"] else 0
    finally:
        os.close(lock)


def run_filing(
    base: Path, settings: dict, folder: Path, state: dict, item: dict, route: str, now: datetime
) -> int:
    if "filing" not in item:
        item["filing"] = {
            "route": route,
            "words": f"{item['title']} (from mail, through Instinct)",
            "due": intake.due_words(item["due"], now, brief_read.read_zone(settings)),
            "at": now.isoformat(),
        }
        write_state(folder, state)
    filing = item["filing"]
    kind, at = intake.CAPTURES[filing["route"]], datetime.fromisoformat(filing["at"])
    return capture_io.run_capture(kind, filing["words"], filing["due"], base, settings, at)


def run_choice(
    base: Path, settings: dict, folder: Path, state: dict, ident: str, chosen: str, why: str,
    now: datetime,
) -> int:  # fmt: skip
    item, dirs = state["items"][ident], ledger.read_base_dirs(settings, base)
    files = chosen in intake.CAPTURES
    key = f"intake:{'file' if files else 'tell'}:{ident}"
    intent = write_intent(dirs, key, f"intake {chosen} {ident}")
    try:
        code = run_filing(base, settings, folder, state, item, chosen, now) if files else 0
    except Exception as error:
        write_outcome(dirs, intent, f"failed: {type(error).__name__}", "blocking")
        raise
    item.pop("filing", None)
    if code != 0:
        write_outcome(dirs, intent, "the capture was refused", "blocking")
        write_state(folder, state)
        return 1
    item["route"] = chosen
    item["status"] = "filed" if files else {"ask": "asked", "drop": "dropped"}[chosen]
    if chosen == "drop":
        what, reason = f"item {ident} {item['title']}", why or "dropped by the conductor"
        at = now.isoformat(timespec="seconds")
        state["dropped"].append({"what": what, "at": at, "reason": reason})
    write_outcome(dirs, intent, f"{item['status']} {ident}")
    write_state(folder, state)
    print(f"kgme intake: {item['status']}: {intake.item_line(ident, item)}")
    return 0


def run_act(
    base: Path, settings: dict, ident: str, route: str = "", why: str = "",
    now: datetime | None = None,
) -> int:  # fmt: skip
    refused = ledger.read_worktree_refusal(base)
    if refused:
        print(f"kgme intake: {refused}", file=sys.stderr)
        return 2
    now = now or datetime.now().astimezone()
    folder, dirs = read_folder(base, settings), ledger.read_base_dirs(settings, base)
    lock = write_lock(folder)
    if lock is None:
        print("kgme intake: another intake run is going; try again", file=sys.stderr)
        return 2
    try:
        state = read_state(folder)
        mark_filed(state, read_filed(dirs))
        item = state["items"].get(ident)
        if item is None:
            print("kgme intake: no such item", file=sys.stderr)
            return 2
        if item["status"] != "pending":
            print(f"kgme intake: already {item['status']}: {intake.item_line(ident, item)}")
            item["changed"] = False
            write_state(folder, state)
            return 0
        chosen = route or item.get("filing", item)["route"]
        if "filing" in item and chosen != item["filing"]["route"]:
            print(f"kgme intake: {ident} was being filed; finish that first", file=sys.stderr)
            return 2
        if chosen not in intake.ROUTES[: intake.ROUTES.index(item["route"]) + 1]:
            print(f"kgme intake: the rule gave {ident} {item['route']}, no more", file=sys.stderr)
            return 2
        return run_choice(base, settings, folder, state, ident, chosen, why, now)
    finally:
        os.close(lock)
