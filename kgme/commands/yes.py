import argparse
from pathlib import Path

ORDER = 20
EPILOG = "kgme yes ACT ID --words QUOTE"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme yes", description="Record Michou's yes, checked against his own message."
    )
    parser.add_argument("act", choices=("open", "accept", "land", "undo", "override", "remove"))
    parser.add_argument("id", help="what the yes is for: HANDOFF-NNNN, ADR-NNN, or a workspace")
    parser.add_argument("--words", required=True, help="a quote of his message, verbatim")
    parser.add_argument("--base", help="the checkout to record in (default: this one)")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, paths, yes_io

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    return yes_io.run_yes(base, config.read_config(), args.act, args.id, args.words)
