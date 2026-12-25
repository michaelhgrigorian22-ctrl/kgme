import argparse
import sys

ORDER = 70


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    approve_parser = subcommands.add_parser(
        "approve", help="Michou's approval of a thing at a commit on main (HANDOFF-0055)"
    )
    approve_parser.add_argument("--what", help="what is approved: canvas, or code (HANDOFF-0048)")
    approve_parser.add_argument("--sha", help="the approved commit: on main, or a crew/* head")
    approve_parser.add_argument("--note", default="", help="his words")
    approve_parser.add_argument("--show", metavar="WHAT", help="print the newest approval")


def run(args: argparse.Namespace) -> int:
    from kgme import approve, config, paths

    settings = config.read_config()
    if args.show:
        return approve.run_show(paths.root(), settings, args.show)
    if not (args.what and args.sha):
        print("kgme approve: --what and --sha, or --show WHAT", file=sys.stderr)
        return 2
    return approve.run_approve(paths.root(), settings, args.what, args.sha, args.note)
