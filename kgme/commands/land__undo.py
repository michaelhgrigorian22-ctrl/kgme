import argparse
from pathlib import Path

ORDER = 30
EPILOG = "kgme land undo HANDOFF-NNNN (HANDOFF-0144)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme land undo", description="Revert a handoff's landing, on Michou's yes."
    )
    parser.add_argument("handoff", help="the landed handoff, HANDOFF-NNNN")
    parser.add_argument("--base", help="a checkout of the repository (default: this one)")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, land_undo, paths

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    return land_undo.run_undo(base, config.read_config(), args.handoff)
