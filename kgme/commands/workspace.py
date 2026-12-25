import argparse

ORDER = 120


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    workspace_parser = subcommands.add_parser(
        "workspace", help="KGME-owned worktrees for crew tasks (HANDOFF-0048)"
    )
    workspace_actions = workspace_parser.add_subparsers(dest="action", required=True)
    create = workspace_actions.add_parser("create", help="a task's worktree on its branch")
    create.add_argument("--handoff", required=True)
    create.add_argument("--task", required=True, help="the task name (a-z, 0-9, -)")
    create.add_argument("--outputs", required=True, help="comma-separated Outputs paths")
    create.add_argument("--acceptance", default="", help="the task's acceptance command")
    create.add_argument("--harness", help="claude or codex (default: [crew] harness)")
    create.add_argument("--model", help="the builder's model (default: [crew] model)")
    workspace_actions.add_parser("list", help="the workspaces under [crew] root")
    quarantine = workspace_actions.add_parser("quarantine", help="kill, rename, move, read-only")
    quarantine.add_argument("name")
    quarantine.add_argument("--run", help="the crew run id")
    quarantine.add_argument("--reason", default="")
    release = workspace_actions.add_parser("release", help="Michou's: writable, moved back")
    release.add_argument("name")
    remove = workspace_actions.add_parser("remove", help="Michou's: the worktree removed")
    remove.add_argument("name")


def run(args: argparse.Namespace) -> int:
    """`kgme workspace create|list|quarantine|release|remove` (HANDOFF-0048 §1)."""
    from kgme import config, ledger, paths, workspace

    main = ledger.read_main_checkout(paths.root())
    return workspace.run_workspace(args, main, config.read_config())
