import argparse
from pathlib import Path

ORDER = 70
EPILOG = ""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme land", description="Land a reviewed, green branch on main."
    )
    parser.add_argument("--handoff", required=True, help="the handoff whose branch lands")
    parser.add_argument("--branch", default="", help="default: crew/<handoff>/integration")
    parser.add_argument("--base", help="a checkout of the repository (default: this one)")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, land_io, paths

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    return land_io.run_land(base, config.read_config(), args.handoff, args.branch)
