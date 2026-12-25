import argparse
import sys

ORDER = 160


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    subcommands.add_parser("cockpit", help="serve the read-only timeline on localhost")


def run(args: argparse.Namespace) -> int:
    """`kgme cockpit` (HANDOFF-0037): serve the read-only timeline on the loopback host and
    port of `kgme.toml [cockpit]` until interrupted. The Dock icon does not start it."""
    from cockpit import server
    from kgme import config, ledger

    settings = config.read_config()
    try:
        return server.run_cockpit(settings, ledger.read_default_dirs(settings))
    except (ValueError, OSError) as error:
        print(f"kgme cockpit: {error}", file=sys.stderr)
        return 2
