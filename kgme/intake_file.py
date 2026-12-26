import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from kgme import brief_read, capture_io, intake, intake_extract, intake_io, ledger

ROUTES = ("drop", "ask", "remind", "prepare")
CAPTURES = {"remind": "remind", "prepare": "task"}
FILE = "file"
STATUSES = {"drop": "dropped", "ask": "asked", "remind": "filed", "prepare": "filed"}
DROPPED = "dropped by the conductor"
RELEASABLE = (intake_extract.SCORED, intake_extract.UNTRAINED)


def restore_notes(state: dict, notes: dict[str, dict]) -> int:
    skipped = 0
    for key, note in notes.items():
        ident, at = key.rpartition(":")[2], note["ts"]
        if key.startswith(intake_io.ITEM_KEY) and ident not in state["items"]:
            try:
                item = intake_extract.item_from_note(note["summary"], at)
            except ValueError:
                skipped += 1
                continue
            state["items"][ident] = item
            if item["status"] == "dropped":
                intake_io.put_dropped(state, ident, at, item["reason"])
        known = state["messages"].get(ident, {})
        if key.startswith(intake_io.MAIL_KEY) and known.get("note") != note["id"]:
            result, _, reason = note["summary"].partition(": ")
            message = {"result": result, "at": at, "first": at, "tries": 0, "note": note["id"]}
            intake_io.put_message(state, ident, message, reason)
    return skipped


def restore_choices(state: dict, chosen: list[dict]) -> int:
    skipped = 0
    for event in chosen:
        ident = event["key"].rpartition(":")[2]
        item = state["items"].get(ident)
        if item is None or item["status"] != "pending":
            continue
        words = event["summary"].split()
        if len(words) < 2 or words[1] not in STATUSES:
            skipped += 1
            continue
        route = words[1]
        item["route"], item["status"] = route, STATUSES[route]
        item.pop("filing", None)
        if route == "drop":
            intake_io.put_dropped(state, ident, event["ts"], DROPPED)
    return skipped


def restore(state: dict, found: list[dict]) -> dict:
    answered = {event["ref"] for event in found if event["status"] == "ok"}
    done = [event for event in found if event["kind"] == "intent" and event["id"] in answered]
    reads = [event["ts"] for event in done if event["key"] == intake_io.READ_KEY]
    notes = restore_notes(
        state, {event["key"]: event for event in found if event["kind"] == "note"}
    )
    choices = restore_choices(state, done)
    state["skipped"] = notes + choices
    state["last_run"] = state.get("last_run") or (reads[-1] if reads else "")
    return state


def read_restored(base: Path, settings: dict) -> dict:
    found = ledger.read(ledger.read_base_dirs(settings, base), stream="ledger")
    state = intake_io.read_state(intake_io.read_folder(base, settings))
    return restore(state, [event for event in found if event["job"] == intake.JOB])


def due_words(due: str | None, now: datetime, zone: ZoneInfo) -> str | None:
    if due is None:
        return None
    today = now.astimezone(zone).date().isoformat()
    if "T" in due or due == today:
        instant = intake_extract.due_instant(due, zone)
        return instant.astimezone(zone).strftime("%Y-%m-%d %H:%M")
    return due


def item_line(ident: str, item: dict) -> str:
    who = f", asked by {item['who']}" if item["who"] else ""
    changed = "; details changed since" if item["changed"] else ""
    return (
        f"{ident} {item['route']}: {item['title']} (due {item['due'] or 'not said'}{who}); "
        f"{item['reason']}{changed}"
    )


def is_new(row: dict, last_run: str) -> bool:
    return not last_run or datetime.fromisoformat(row["at"]) >= datetime.fromisoformat(last_run)


def list_lines(state: dict, waiting: bool = True, everything: bool = False) -> list[str]:
    since, lines = "" if everything else state["last_run"], []
    for ident, item in state["items"].items():
        listed = item["status"] == "pending" or item["changed"] or everything
        if listed and (waiting or is_new(item, since)):
            lines.append(f"{item['status']}: {item_line(ident, item)}")
    for key, message in state["messages"].items():
        if message["result"] == "failed":
            tries = f"no answer after {message['tries']} tries"
            lines.append(f"unread: message {key}: {tries}; next try from {message['again']}")
    for name in ("dropped", "held"):
        shown = [row for row in state[name] if is_new(row, since)]
        lines += [f"{name}: {row['what']} at {row['at']}: {row['reason']}" for row in shown]
        if len(shown) < len(state[name]):
            earlier = len(state[name]) - len(shown)
            lines.append(f"{name} before the last run: {earlier} (kgme intake list --all)")
    skipped = state.get("skipped", 0)
    if skipped:
        if skipped == 1:
            lines.append("skipped: 1 ledger row that does not parse")
        else:
            lines.append(f"skipped: {skipped} ledger rows that do not parse")
    return lines


def run_list(base: Path, settings: dict, waiting: bool = True, everything: bool = False) -> int:
    state = read_restored(base, settings)
    print("\n".join(list_lines(state, waiting, everything) or ["kgme intake: nothing waits"]))
    return 0


def refuse(why: str) -> int:
    print(f"kgme intake: {why}", file=sys.stderr)
    return 2


def run_filing(
    base: Path, settings: dict, folder: Path, state: dict, item: dict, route: str, now: datetime
) -> int:
    if "filing" not in item:
        item["filing"] = {
            "route": route,
            "words": f"{item['title']} (from mail, through Instinct)",
            "due": due_words(item["due"], now, brief_read.read_zone(settings)),
            "at": now.isoformat(),
            "origin": f"mail:{item['messages'][0]}",
        }
        intake_io.write_state(folder, state)
    filing = item["filing"]
    kind, at = CAPTURES[filing["route"]], datetime.fromisoformat(filing["at"])
    return capture_io.run_capture(
        kind, filing["words"], filing["due"], base, settings, at, origin=filing["origin"]
    )


def run_choice(
    base: Path, settings: dict, folder: Path, state: dict, ident: str, chosen: str, why: str,
    now: datetime,
) -> int:  # fmt: skip
    item, dirs = state["items"][ident], ledger.read_base_dirs(settings, base)
    files = chosen in CAPTURES
    key = f"intake:{'file' if files else 'tell'}:{ident}"
    intent = intake_io.write_intent(dirs, key, f"intake {chosen} {ident}")
    try:
        code = run_filing(base, settings, folder, state, item, chosen, now) if files else 0
    except Exception as error:
        intake_io.write_outcome(dirs, intent, f"failed: {type(error).__name__}", "blocking")
        raise
    item.pop("filing", None)
    if code != 0:
        intake_io.write_outcome(dirs, intent, "the capture was refused", "blocking")
        intake_io.write_state(folder, state)
        return 1
    item["route"], item["status"] = chosen, STATUSES[chosen]
    if chosen == "drop":
        at = now.isoformat(timespec="seconds")
        intake_io.put_dropped(state, ident, at, why or DROPPED)
    intake_io.write_outcome(dirs, intent, f"{item['status']} {ident}")
    intake_io.write_state(folder, state)
    print(f"kgme intake: {item['status']}: {item_line(ident, item)}")
    return 0


def choice_problem(ident: str, item: dict, chosen: str, why: str) -> str:
    if "filing" in item and chosen != item["filing"]["route"]:
        return f"{ident} was being filed; finish that first"
    if chosen not in ROUTES[: ROUTES.index(item["route"]) + 1]:
        return f"the rule gave {ident} {item['route']}, no more"
    if intake.text_problem(why, ()):
        return "the reason looks like it holds a code or a number to keep out; say it without"
    return ""


def run_act(
    base: Path, settings: dict, ident: str, route: str = "", why: str = "",
    now: datetime | None = None, dry_run: bool = False,
) -> int:  # fmt: skip
    if dry_run:
        return run_act_on(None, base, settings, ident, route, why, now)
    with intake_io.write_locked(base, settings) as folder:
        return run_act_on(folder, base, settings, ident, route, why, now) if folder else 2


def run_act_on(
    folder: Path | None, base: Path, settings: dict, ident: str, route: str, why: str,
    now: datetime | None,
) -> int:  # fmt: skip
    state = read_restored(base, settings)
    item = state["items"].get(ident)
    if item is None:
        return refuse("no such item")
    if item["status"] != "pending":
        print(f"kgme intake: already {item['status']}: {item_line(ident, item)}")
        if folder:
            item["changed"] = False
            intake_io.write_state(folder, state)
        return 0
    own = item.get("filing", item)["route"]
    chosen = own if route in ("", FILE) else route
    if route == FILE and own not in CAPTURES:
        return refuse(f"the rule gave {ident} {own}, no more")
    problem = choice_problem(ident, item, chosen, why)
    if problem:
        return refuse(problem)
    if folder is None:
        print(f"kgme intake: dry run; would {chosen}: {item_line(ident, item)}")
        return 0
    now = now or datetime.now().astimezone()
    return run_choice(base, settings, folder, state, ident, chosen, why, now)


def release_problem(state: dict, key: str) -> str:
    held = [row for row in state["held"] if row["what"] == f"message {key}"]
    if not held:
        return "no such held message"
    if not held[0]["reason"].endswith(RELEASABLE):
        return f"message {key} {held[0]['reason']}; a release cannot change that"
    return ""


def run_release(base: Path, settings: dict, key: str, now: datetime | None, dry_run: bool) -> int:
    if dry_run:
        problem = release_problem(read_restored(base, settings), key)
        if problem:
            return refuse(problem)
        print(f"kgme intake: dry run; would release message {key}")
        return 0
    with intake_io.write_locked(base, settings) as folder:
        if folder is None:
            return 2
        state = read_restored(base, settings)
        problem = release_problem(state, key)
        if problem:
            return refuse(problem)
        at = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
        note = intake_io.write_note(
            ledger.read_base_dirs(settings, base), f"{intake_io.MAIL_KEY}{key}", "released"
        )
        message = {**state["messages"][key], "result": "released", "at": at, "note": note}
        intake_io.put_message(state, key, message, "")
        intake_io.write_state(folder, state)
    print(f"kgme intake: message {key} is let through once, on the next read")
    return 0
