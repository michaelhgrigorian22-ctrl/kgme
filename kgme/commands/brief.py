import argparse
from datetime import datetime

ORDER = 10


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    brief_parser = subcommands.add_parser(
        "brief", help="Loop 0: write the day's brief from the vault"
    )
    brief_parser.add_argument("--date", help="the day to brief, YYYY-MM-DD; default today")
    brief_parser.add_argument(
        "--dry-run", action="store_true", help="print the brief; write nothing"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme brief [--date D] [--dry-run]` (HANDOFF-0034), in `kgme.brief_io`, on this
    repository's root; it takes no path, as `kgme clean` takes none (HANDOFF-0033 F9)."""
    from kgme import brief_io, config, paths

    date = args.date or datetime.now().astimezone().date().isoformat()
    return brief_io.run_brief(date, args.dry_run, paths.root(), config.read_config())
