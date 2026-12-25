import argparse
from pathlib import Path

ORDER = 140


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    skills_parser = subcommands.add_parser(
        "skills", help="link the repository's skills where every harness reads them (0048)"
    )
    skills_actions = skills_parser.add_subparsers(dest="action", required=True)
    install = skills_actions.add_parser("install", help="Michou's: links, and copies on request")
    install.add_argument(
        "--copy", action="append", default=[], metavar="DIR",
        help="a folder that will not follow links; gets a hashed copy",
    )  # fmt: skip


def run(args: argparse.Namespace) -> int:
    """`kgme skills install [--copy DIR]` (HANDOFF-0048 §7), Michou's command."""
    from kgme import config, paths, skills

    copies = tuple(Path(c).expanduser().resolve() for c in args.copy)
    return skills.run_install(paths.root(), config.read_config(), Path.home(), copies)
