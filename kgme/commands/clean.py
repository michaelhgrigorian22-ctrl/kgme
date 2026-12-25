import argparse
import sys

ORDER = 80


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    clean_parser = subcommands.add_parser(
        "clean", help="delete disposable outputs by named target; a dry run unless --yes"
    )
    clean_parser.add_argument(
        "target", nargs="?", help="briefs, agent, scratch, trace, caches, venv, ledger-test"
    )
    clean_parser.add_argument("--yes", action="store_true", help="delete what the plan lists")
    clean_parser.add_argument(
        "--dry-run", action="store_true", help="the default: print the plan, delete nothing"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme clean TARGET [--yes]` (HANDOFF-0033): the run in `kgme.clean_io`, on this checkout."""
    from kgme import clean_io, config, paths

    settings = config.read_config()
    if not args.target:
        targets = ", ".join(sorted(settings["clean"]["targets"]))
        print(f"kgme clean: name a target: {targets}", file=sys.stderr)
        return 2
    if args.yes and args.dry_run:
        print("kgme clean: --yes and --dry-run contradict; pass one", file=sys.stderr)
        return 2
    return clean_io.run_clean(args.target, args.yes, paths.root(), settings)
