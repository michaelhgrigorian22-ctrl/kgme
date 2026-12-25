import argparse
import sys
from pathlib import Path

ORDER = 180


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    sync_parser = subcommands.add_parser(
        "sync", help="commit logs/ledger/ if it changed, then push if ahead; never force"
    )
    sync_parser.add_argument("--base", help="the checkout to sync (default: this one)")


def run(args: argparse.Namespace) -> int:
    """`kgme sync [--base DIR]` (HANDOFF-0040): the run in `kgme.sync_io.run_sync`."""
    from kgme import config, paths, sync_io

    base = Path(args.base).resolve() if args.base else paths.root()
    if not (base / ".git").exists():
        print(f"kgme sync: {base} is not a git checkout", file=sys.stderr)
        return 2
    return sync_io.run_sync(base, config.read_config())
