import argparse

ORDER = 40


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    session_parser = subcommands.add_parser(
        "session", help="start claude at a named level: tight, work, loose (ADR-022)"
    )
    session_parser.add_argument("level", choices=("tight", "work", "loose"))
    session_parser.add_argument("--handoff", help="the handoff a loose run builds")
    session_parser.add_argument("--task", help="one task of a crew handoff, from its workspace")
    session_parser.add_argument(
        "--model",
        help="a code-class [models] key, or nous:<id> with --handoff and --task: the cheap lane",
    )
    session_parser.add_argument("--red", help="the cheap lane's red command, to make exit 0")
    session_parser.add_argument(
        "--table", action="store_true", help="work: print what each run of the task lane took"
    )
    session_parser.add_argument(
        "--dry-run", action="store_true", help="print the command and settings; start nothing"
    )
    # `*`, never REMAINDER: the launcher's own flags are read wherever they sit, and only what
    # follows `--` reaches `claude` (found by hand, 2026-10-21)
    session_parser.add_argument("extra", nargs="*", help="after --: extra claude arguments")


def run(args: argparse.Namespace) -> int:
    """`kgme session <level> [--handoff ID] [-- extra]` (HANDOFF-0047), in `kgme.session`."""
    from kgme import config, paths, session

    if args.table:
        from kgme import worker_lane

        return worker_lane.run_table(paths.root(), config.read_config())
    extra = list(args.extra)
    return session.run_session(
        args.level, args.handoff, extra, paths.root(), config.read_config(), args.dry_run,
        model_key=args.model, red=args.red, task=args.task,
    )  # fmt: skip
