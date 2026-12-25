import argparse
import sys
from datetime import datetime
from pathlib import Path

ORDER = 60
EPILOG = "kgme hook-errors [--since INSTANT] [--base DIR] (HANDOFF-0126)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme hook-errors",
        description="Fail on the hook error lines in scratch, from an instant on when given one.",
    )
    parser.add_argument("--since", help="ISO 8601 with offset; older lines are reported only")
    parser.add_argument("--base", help="the checkout to read (default: this one)")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, paths, review_io

    args = build_parser().parse_args(argv)
    since = None
    if args.since:
        try:
            since = datetime.fromisoformat(args.since)
        except ValueError:
            since = None
        if since is None or since.tzinfo is None:
            print(
                f"kgme hook-errors: --since {args.since} is not an ISO 8601 instant with an offset",
                file=sys.stderr,
            )
            return 2
    base = Path(args.base).resolve() if args.base else paths.root()
    return review_io.run_hook_errors(review_io.hook_errors_path(config.read_config(), base), since)
