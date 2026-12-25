import argparse
import sys

ORDER = 130


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    crew_parser = subcommands.add_parser(
        "crew", help="plan, build and integrate one handoff to awaiting approval (HANDOFF-0048)"
    )
    crew_parser.add_argument("--handoff", help="the adopted handoff to crew")
    crew_parser.add_argument(
        "--stall-minutes", type=float, default=15, help="ledger silence with no live call"
    )
    crew_parser.add_argument(
        "--fresh", action="store_true", help="plan again and build every task (HANDOFF-0115)"
    )
    crew_actions = crew_parser.add_subparsers(dest="action", required=False)
    check_plan = crew_actions.add_parser("check-plan", help="the mechanical plan gate on a file")
    check_plan.add_argument("plan", help="the plan file")


def run(args: argparse.Namespace) -> int:
    """`kgme crew --handoff HANDOFF-NNNN`, and `kgme crew check-plan FILE` (HANDOFF-0048)."""
    from kgme import config, crew_io, land_io, ledger, paths

    if args.action is None and not args.handoff:
        print("kgme crew: --handoff HANDOFF-NNNN, or check-plan FILE", file=sys.stderr)
        return 2
    main = ledger.read_main_checkout(paths.root())
    settings = config.read_config()
    code = crew_io.run_crew_command(args, main, settings)
    if code == 0 and args.action is None:
        land_io.run_after(main, settings, args.handoff)
    return code
