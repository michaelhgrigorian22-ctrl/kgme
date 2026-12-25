"""The `kgme` command line.

Purpose: one entry point, one subcommand per capability, each built by its own handoff.
Until a handoff lands, its subcommand says so and exits 2. `lint` (HANDOFF-0031) validates
every note under the configured roots against the schema and exits 1 on a blocking finding.
`ledger` (HANDOFF-0026) reads both streams or appends one human-authored event. `review`
(HANDOFF-0029) runs one cycle of the review loop, or records a ruling or an override. `sync`
(HANDOFF-0040) commits `logs/ledger/` by pathspec if it changed and pushes if ahead. `clean`
(HANDOFF-0033) deletes disposable output by named target, a dry run unless `--yes`. `brief`
(HANDOFF-0034) writes the day's brief from the vault, Loop 0, no model call. `capture`
(HANDOFF-0050) puts Michou's words in the vault, one new note or one appended line; `daily`
drafts the day's note from the ledger, once. `loop` (HANDOFF-0043) runs a queue of adopted
handoffs unattended, one fresh loose session each, in `kgme.loop`; `review arbitrate` sends one
finding to the arbiter pair. `agent` (HANDOFF-0071) lists, shows, writes and runs the roles
under `roles/`, and `lint` checks them. `fence` (HANDOFF-0079 §4), in
`kgme.hermes_fence_install` and dispatched before the main parser, checks every Hermes profile
runs the `kgme-fence` plugin (`status`), and is Michou's to install the plugin and upgrade the
hook script (`install`, `upgrade-wrapper`).
Inputs: argv.
Outputs: exit code; one line per finding or event, a summary, or a review's escalation packet.
Side effects: `ledger note`, `review`, `review rule`, and `review override` append to the real
ledger; `review` also runs `make check` and `codex exec`, writes the scratch patch, a payload,
and an audit file under `docs/audit/`; `sync` runs `git commit` on the ledger and `git push`,
and appends its push events. `capture` writes one new note under `memory/notes/` or appends
one line, and `daily` creates at most one note under `memory/daily/`, each with its ledger
events. `fence upgrade-wrapper` rewrites `~/.hermes/hooks/kgme-fence`, and `fence install`
writes each profile's `plugins/kgme-fence/` and runs `hermes … plugins enable`. `lint`,
`ledger read`, `fence status`, and `review --dry-run` only read.
"""

import sys
from collections.abc import Callable
from pathlib import Path

from kgme import commands
from kgme.cli_parser import build_parser

NOT_BUILT: dict[str, str] = {}
RUN = "run_"


def main(argv: list[str] | None = None) -> int:
    """Dispatch. Returns the exit code; `sys.exit` happens only at the console-script edge."""
    argv = sys.argv[1:] if argv is None else argv
    found = commands.read_command(argv)
    if found is not None:
        name, rest = found
        try:
            module = commands.read_module(name)
        except (Exception, SystemExit) as error:
            print(commands.broken_line(name, error), file=sys.stderr)
            return 2
        if commands.is_direct(module):
            return read_runner(name)(rest)
    args = build_parser().parse_args(argv)
    return read_runner(commands.file_name(args.command))(args)


def read_runner(name: str) -> Callable[..., int]:
    return getattr(sys.modules[__name__], RUN + name)


def __getattr__(name: str) -> Callable[..., int]:
    command = name.removeprefix(RUN)
    if name.startswith(RUN) and command in commands.read_names():
        return commands.read_module(command).run
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def read_reviewer_refusal(settings: dict) -> str | None:
    from kgme import cheap, classes, paths

    models = settings.get("models", {})
    provider = models.get("reviewer_provider", cheap.PROVIDER_DEFAULT)
    model = str(models.get("reviewer", ""))
    found = classes.read_class(settings, provider, model, cheap.read_registry_rows(paths.root()))
    if found == classes.TIER2:
        return None
    return (
        f"[models] reviewer_provider {provider} resolves to class {found}; "
        "a reviewer reads the tree, so it takes tier2 only"
    )


def read_task_contract(unit_name: str, settings: dict) -> str:
    """The contract of a crew task's review (HANDOFF-0048, cycle 2 F20), from the workspace
    record `kgme workspace create` wrote; empty for a handoff, a plan or an integration."""
    from kgme import crew, crew_io, ledger, paths, workspace

    handoff, task = crew.split_unit(unit_name)
    if not task or task in ("plan", "integration"):
        return ""
    main = ledger.read_main_checkout(paths.root())
    record = workspace.read_record(settings, main, workspace.workspace_name(handoff, task))
    if not record:
        return ""
    return crew_io.task_contract(crew.Task(
        handoff, task, tuple(record.get("outputs") or ()), str(record.get("acceptance") or ""),
        str(record.get("harness") or ""), str(record.get("model") or ""),
        description=str(record.get("description") or ""),
    ))  # fmt: skip


def read_review_workspace(named: str | None, settings: dict) -> Path | str | None:
    """The tree a review reads: a KGME workspace under `[crew] root` named by `--workspace`,
    or the working directory when it is one (a `loose` builder runs the main checkout's
    `kgme review` from its workspace, HANDOFF-0048 amendment 2); None for the main checkout;
    a string naming why a `--workspace` is refused."""
    from kgme import paths, workspace

    main = paths.root()
    here = Path(named).resolve() if named else Path.cwd().resolve()
    if here == main:
        return None
    if workspace.read_is_workspace(here, settings, main):
        return here
    if named:
        return f"{here} is not a KGME workspace under {workspace.read_root(settings, main)}"
    return None


def read_arbiters(settings: dict) -> tuple[str | None, str | None]:
    """The arbiter brief and why the pair cannot run: `kgme.toml [models] arbiters` and
    `control/review/arbiter-prompt.md` are human paths Michou applies (HANDOFF-0043)."""
    from kgme import paths

    if len(settings.get("models", {}).get("arbiters", [])) < 2:
        return None, "kgme.toml [models] arbiters names no pair yet; Michou applies it"
    brief = paths.root() / "control" / "review" / "arbiter-prompt.md"
    if not brief.is_file():
        return None, "control/review/arbiter-prompt.md is missing; Michou applies it"
    return brief.read_text(encoding="utf-8"), None


if __name__ == "__main__":
    sys.exit(main())
