import argparse
import sys
from pathlib import Path

ORDER = 150


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    """`kgme agent list|show|new|run` (HANDOFF-0071): the role registry."""
    agent = subcommands.add_parser("agent", help="the role registry: list, show, new, run (0071)")
    actions = agent.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="the roles by department")
    actions.add_parser("show", help="one role, what its level allows, its chain").add_argument("id")
    new = actions.add_parser("new", help="a lint-clean role, rubric and stub skill")
    new.add_argument("department")
    new.add_argument("role")
    run = actions.add_parser("run", help="start the role's level on a task, in the ledger")
    run.add_argument("id")
    run.add_argument("task")
    run.add_argument("--handoff", help="the handoff a loose role builds")
    run.add_argument("--print", action="store_true", help="headless (claude -p); tight only")
    run.add_argument("--dry-run", action="store_true", help="print the argv and prompt only")
    score = actions.add_parser("score", help="score one agent run's trace against its rubric")
    score.add_argument("run", nargs="?", help="the run id or its agent:run intent id")
    score.add_argument("--no-auditor", action="store_true", help="code-scored dimensions only")
    score.add_argument("--eval", help="score the labelled runs of this file; print agreement")
    score.add_argument("--root", help="--eval only: the checkout whose streams are read")
    gap = actions.add_parser("gap", help="a role's last 20 scored runs against its rubric")
    gap.add_argument("id")
    gap.add_argument("--root", help="the checkout whose streams are read")


def run(args: argparse.Namespace) -> int:
    """`kgme agent list|show|new|run` (HANDOFF-0071), in `kgme.roles_io` and `kgme.roles_run`."""
    from kgme import config, paths, roles_io

    base, settings = paths.root(), config.read_config()
    if args.action == "list":
        return roles_io.run_list(base)
    if args.action == "show":
        return roles_io.run_show(base, settings, args.id)
    if args.action == "new":
        return roles_io.run_new(base, settings, args.department, args.role)
    if args.action in ("score", "gap"):
        return run_oversight(args, base, settings)
    from kgme import roles_run

    return roles_run.run_agent(
        base, settings, args.id, args.task,
        headless=args.print, handoff=args.handoff, dry_run=args.dry_run,
    )  # fmt: skip


def run_oversight(args: argparse.Namespace, base: Path, settings: dict) -> int:
    from kgme import agent_score_io, ledger, paths

    root = Path(args.root).resolve() if args.root else None
    dirs = None
    if root is not None:
        dirs = ledger.Dirs(
            ledger=paths.ledger_dir(settings, root),
            trace=paths.trace_dir(settings, root),
            read_only_tools=tuple(settings["hooks"]["read_only_tools"]),
        )
    if args.action == "gap":
        return agent_score_io.run_gap(base, settings, args.id, dirs)
    auditor = None if args.no_auditor else agent_score_io.run_auditor_session(base, settings)
    if args.eval:
        return agent_score_io.run_eval(base, settings, Path(args.eval), dirs, root, auditor)
    if not args.run or root is not None:
        print("kgme agent score: name one run, or --eval with a file", file=sys.stderr)
        return 2
    return agent_score_io.run_score(base, settings, args.run, None, auditor)
