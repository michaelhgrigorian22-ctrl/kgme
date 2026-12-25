"""The `kgme` command line's parser (moved out of `kgme/cli.py` by HANDOFF-0060 §3, unchanged).

Purpose: declare every subcommand, so `kgme --help` is the map of Phase 1; `kgme.cli` parses
with it and dispatches.
Inputs: the modules of `kgme/commands/`.
Outputs: an `argparse.ArgumentParser`.
Side effects: one line on stderr for each command module that does not load.
"""

import argparse
import sys
from collections.abc import Callable

from kgme import commands

MOVED = {
    "add_agent": ("agent", "add_parser"),
    "build_handoff_parser": ("handoff", "build_parser"),
    "build_land_parser": ("land", "build_parser"),
}


def build_parser() -> argparse.ArgumentParser:
    """Declare every subcommand so `kgme --help` is the map of Phase 1."""
    parser = argparse.ArgumentParser(prog="kgme", description="Kuang Grade Mark Eleven.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    loaded, broken = commands.read_commands()
    lines = []
    for name, module in loaded:
        if commands.is_direct(module):
            lines.append(str(getattr(module, "EPILOG", f"kgme {commands.spoken_name(name)}")))
        else:
            module.add_parser(subcommands)
    parser.epilog = f"also: {'; '.join(line for line in lines if line)}"
    for line in broken:
        print(line, file=sys.stderr)
    return parser


def __getattr__(name: str) -> Callable:
    if name not in MOVED:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    command, function = MOVED[name]
    return getattr(commands.read_module(command), function)
