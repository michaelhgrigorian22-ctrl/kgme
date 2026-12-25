import argparse
from pathlib import Path

ORDER = 50
EPILOG = "kgme status [--write] [--base DIR] (HANDOFF-0121)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme status", description="What is true now, from the ledger and the handoffs."
    )
    parser.add_argument("--base", help="the checkout to read (default: this one)")
    parser.add_argument("--write", action="store_true", help="replace docs/STATUS.md's body")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, paths, status_io

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    return status_io.run_status(base, config.read_config(), args.write)
