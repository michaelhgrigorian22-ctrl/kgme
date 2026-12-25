import argparse
from pathlib import Path

ORDER = 90
EPILOG = ""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kgme handoff", description="Handoffs on his word.")
    actions = parser.add_subparsers(dest="action", required=True)
    opened = actions.add_parser("open", help="adopt a proposal on Michou's go, in one commit")
    opened.add_argument("handoff", help="the proposal's id, HANDOFF-NNNN")
    opened.add_argument("--word", required=True, help="his words, verbatim, one line")
    opened.add_argument("--base", help="the checkout to open it in (default: this one)")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, handoff_open, paths

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    return handoff_open.run_open(base, config.read_config(), args.handoff, args.word)
