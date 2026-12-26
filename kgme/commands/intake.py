import argparse
import re
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

EPILOG = "kgme intake sorts the mail Instinct sends: read, list, file, ask, drop, release"
MODEL = "claude-haiku-4-5-20251001"
ADDRESS = re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+")
HOST = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")
LOGIN = (
    "the mailbox and its login: an address that receives only Instinct's mail, opened by "
    "Michou's own hand; nothing here reads, asks for or stores a login"
)
HELP = {
    "read": "fetch and sort the new mail",
    "list": "show what waits, and what was dropped or held since the last run",
    "file": "file an item as the rule said, or as a reminder",
    "ask": "keep an item as a question for Michou",
    "drop": "drop an item",
    "release": "let a held message through once, on the next read",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kgme intake", description=EPILOG)
    actions = parser.add_subparsers(dest="action", required=True)
    made = {name: actions.add_parser(name, help=said) for name, said in HELP.items()}
    for name, action in made.items():
        action.add_argument("--dry-run", action="store_true", help="read no mail, write nothing")
        if name not in ("read", "list"):
            action.add_argument("id", help="the id `kgme intake list` shows")
    made["list"].add_argument("--all", action="store_true", help="every run, not only the last")
    made["file"].add_argument("--as", dest="route", choices=("remind", "prepare"), default="file")
    made["drop"].add_argument("--why", default="", help="the reason, one line")
    return parser


def lowered(table: dict, name: str) -> str:
    return str(table.get(name, "")).strip().lower()


def setting_problems(settings: dict) -> list[str]:
    table = settings.get("intake")
    if not isinstance(table, dict):
        return ["an [intake] table in kgme.toml", *setting_problems({"intake": {}})]
    names, threshold = table.get("employer"), table.get("threshold", 0.5)
    listed = isinstance(names, list) and names
    number = isinstance(threshold, int | float) and not isinstance(threshold, bool)
    checks = (
        (ADDRESS.fullmatch(lowered(table, "sender")), "sender: the address Instinct sends from"),
        (
            HOST.fullmatch(lowered(table, "provider")),
            "provider: the name the mail provider writes first in Authentication-Results",
        ),
        (
            listed and all(isinstance(e, str) and len(e.strip()) >= 3 for e in names),
            "employer: a list of employer names to keep out, 3 letters or more each",
        ),
        (number and 0 < threshold < 1, "threshold: a number between 0 and 1"),
        (isinstance(table.get("classify", True), bool), "classify: true or false"),
    )
    return [f"[intake] {what}" for good, what in checks if not good]


def rules_from(settings: dict) -> object:
    from zoneinfo import ZoneInfo

    from kgme import intake

    table = settings["intake"]
    return intake.Rules(
        sender=lowered(table, "sender"),
        provider=lowered(table, "provider"),
        employer=tuple(" ".join(intake.plain(e).casefold().split()) for e in table["employer"]),
        zone=ZoneInfo(settings["brief"]["timezone"]),
        model=str(table.get("model") or MODEL),
        threshold=float(table.get("threshold", 0.5)),
        classify=table.get("classify", True),
    )


def missing_lines(settings: dict, mailbox: object | None) -> list[str]:
    missing = setting_problems(settings) + ([LOGIN] if mailbox is None else [])
    head = ["kgme intake: no mail can be read yet; Michou still has to set up:"]
    return [*head, *(f"- {what}" for what in missing)] if missing else []


def run_read(
    base: Path, settings: dict, mailbox: object | None, now: datetime, call: Callable | None,
    dry_run: bool = False,
) -> int:  # fmt: skip
    from kgme import intake_file, intake_io, ledger

    missing = missing_lines(settings, mailbox)
    if missing:
        print("\n".join(missing), file=sys.stderr)
        return 2
    rules = rules_from(settings)
    if dry_run:
        print(f"kgme intake: dry run; would read the mail from {rules.sender} with {rules.model}")
        return 0
    with intake_io.write_locked(base, settings) as folder:
        if folder is None:
            return 2
        state = intake_file.read_restored(base, settings)
        dirs = ledger.read_base_dirs(settings, base)
        more = (call,) if call else ()
        code = intake_io.run_read(folder, state, dirs, rules, mailbox, now, *more)
    intake_file.run_list(base, settings, waiting=False)
    return code


def run(
    argv: list[str], mailbox: object | None = None, base: Path | None = None,
    settings: dict | None = None, call: Callable | None = None, now: datetime | None = None,
) -> int:  # fmt: skip
    from kgme import config, intake_file, paths

    args = build_parser().parse_args(argv)
    base, now = base or paths.root(), now or datetime.now().astimezone()
    settings = config.read_config() if settings is None else settings
    if args.action == "read":
        return run_read(base, settings, mailbox, now, call, args.dry_run)
    if args.action == "list":
        for line in missing_lines(settings, mailbox):
            print(line)
        return intake_file.run_list(base, settings, everything=args.all)
    if args.action == "release":
        return intake_file.run_release(base, settings, args.id, now, args.dry_run)
    route = args.route if args.action == "file" else args.action
    why = args.why if args.action == "drop" else ""
    return intake_file.run_act(base, settings, args.id, route, why, now, args.dry_run)
