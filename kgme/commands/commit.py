import argparse
from pathlib import Path

ORDER = 40
EPILOG = "kgme commit --check|-m MESSAGE PATH... (HANDOFF-0102)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme commit", description="A binary-checked commit of the conductor's documents."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="print PASS or BLOCK; commit nothing")
    mode.add_argument("-m", "--message", help="`<area>: <what>`; commit the paths on PASS")
    parser.add_argument("--base", help="the checkout to commit in (default: this one)")
    parser.add_argument("paths", nargs="+", help="the files to commit, by literal pathspec")
    return parser


def run(argv: list[str]) -> int:
    from kgme import commit_io, config, paths

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    message = None if args.check else args.message
    return commit_io.run_commit(base, config.read_config(), args.paths, message)
