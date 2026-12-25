import argparse
from datetime import datetime

ORDER = 30


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    daily_parser = subcommands.add_parser(
        "daily", help="draft the day's note from the ledger, once; nothing if it exists"
    )
    daily_parser.add_argument("--date", help="the day to draft, YYYY-MM-DD; default today")
    daily_parser.add_argument(
        "--dry-run", action="store_true", help="print the draft; write nothing"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme daily [--date D]` (HANDOFF-0050), in `kgme.daily_io`, on this checkout."""
    from kgme import config, daily_io, paths

    date = args.date or datetime.now().astimezone().date().isoformat()
    return daily_io.run_daily(date, paths.root(), config.read_config(), None, args.dry_run)
