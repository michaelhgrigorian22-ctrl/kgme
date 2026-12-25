import argparse
import functools
import subprocess
import sys
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

ORDER = 110


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    loop_parser = subcommands.add_parser(
        "loop", help="run adopted handoffs to their close, unattended (HANDOFF-0043)"
    )
    loop_parser.add_argument(
        "--queue", required=True, help="HANDOFF-NNNN[,HANDOFF-MMMM...], in the order to run"
    )
    loop_parser.add_argument(
        "--workspace", help="the worktree the builder runs in (default: the current directory)"
    )
    loop_parser.add_argument(
        "--stall-minutes", type=float, default=15, help="ledger silence with no live call"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme loop --queue A,B [--workspace PATH] [--stall-minutes 15]` (HANDOFF-0043), in
    `kgme.loop`. The real streams; the arbiter pair only once Michou's diffs are applied."""
    from kgme import cli, config, loop, review_run

    settings = config.read_config()
    queue = [h.strip() for h in args.queue.split(",") if h.strip()]
    template, refused = cli.read_arbiters(settings)
    if refused:
        print(f"kgme loop: {refused}; findings are not arbitrated until then", file=sys.stderr)
    workspace = Path(args.workspace or ".").resolve()
    return loop.run_loop(
        queue,
        workspace,
        review_run.read_places(False),
        settings["models"].get("arbiters", []) if template else [],
        template,
        stall=timedelta(minutes=args.stall_minutes),
        model=settings["models"].get("builder", ""),
        land=read_landing(workspace, settings),
    )


def read_landing(workspace: Path, settings: dict) -> Callable[[str], None] | None:
    from kgme import land, land_io, paths
    from kgme.sync_git import run_git

    try:
        named = run_git(["symbolic-ref", "--short", "-q", "HEAD"], workspace, check=False)
        branch = named.stdout.strip() if named.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        branch = ""
    if branch in ("", land.TRUNK):
        print("kgme loop: the workspace is on no branch of its own; nothing to land after it")
        return None
    return functools.partial(land_io.run_after, paths.root(), settings, branch=branch)
