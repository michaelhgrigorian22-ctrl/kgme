import argparse

ORDER = 10
# `kgme fence` has its own parser, which `kgme.cli.main` dispatches first; the main parser's
# subcommand set is pinned by `tests/test_smoke.py`.
EPILOG = "kgme fence status|install|upgrade-wrapper (HANDOFF-0079)"


def build_parser() -> argparse.ArgumentParser:
    """`kgme fence status|install|upgrade-wrapper` (HANDOFF-0079 §4): Hermes's fence."""
    fence = argparse.ArgumentParser(prog="kgme fence", description="Hermes's fence plugin.")
    actions = fence.add_subparsers(dest="action", required=True)
    actions.add_parser("status", help="every profile runs the plugin, and no shell hook")
    install = actions.add_parser("install", help="Michou's: the plugin into each profile")
    install.add_argument("--profile", help="only this profile")
    actions.add_parser("upgrade-wrapper", help="Michou's: the hook script rewritten in place")
    return fence


def run(argv: list[str]) -> int:
    """`kgme fence status|install [--profile P]|upgrade-wrapper` (HANDOFF-0079 §4), in
    `kgme.hermes_fence_install`; `install` and `upgrade-wrapper` are Michou's commands."""
    from kgme import hermes_fence_install

    args = build_parser().parse_args(argv)
    return hermes_fence_install.run_fence(args.action, getattr(args, "profile", None))
