import argparse

ORDER = 20


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    capture_parser = subcommands.add_parser(
        "capture", help="put Michou's words in the vault: remind, task, friction, note, daily"
    )
    capture_parser.add_argument("kind", choices=("remind", "task", "friction", "note", "daily"))
    capture_parser.add_argument("words", help="his words, verbatim, one line")
    capture_parser.add_argument(
        "--due", help="remind and task: 'friday 9am', 'tomorrow', '2026-10-20 14:00'"
    )
    capture_parser.add_argument(
        "--dry-run", action="store_true", help="print what would be written; write nothing"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme capture KIND "WORDS" [--due WHEN]` (HANDOFF-0050), in `kgme.capture_io`."""
    from kgme import capture_io, config, paths

    return capture_io.run_capture(
        args.kind, args.words, args.due, paths.root(), config.read_config(), None, args.dry_run
    )
