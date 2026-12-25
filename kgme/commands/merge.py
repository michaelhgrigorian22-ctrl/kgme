import argparse
from pathlib import Path

ORDER = 60


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    merge_parser = subcommands.add_parser(
        "merge", help="land a track's green, in-lane commits on main (HANDOFF-0055)"
    )
    merge_parser.add_argument("track", choices=("design",))
    merge_parser.add_argument(
        "--dry-run", action="store_true", help="run the trial; record and merge nothing"
    )
    merge_parser.add_argument("--base", help="the checkout that committed (the hook's)")


def run(args: argparse.Namespace) -> int:
    from kgme import config, ledger, merge, paths

    settings = config.read_config()
    base = Path(args.base).resolve() if args.base else paths.root()
    # the main checkout's kgme.toml governs a merge into main, never a branch's own lanes
    # or check (review cycle 3 F12)
    governing = ledger.read_main_checkout(base) / "kgme.toml"
    if governing.is_file():
        settings = config.read_config(governing)
    return merge.run_merge(base, settings, args.track, args.dry_run)
