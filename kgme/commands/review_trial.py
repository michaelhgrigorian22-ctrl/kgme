import argparse
import sys
from pathlib import Path

EPILOG = "kgme review trial --reviewer ID --cases FILE (HANDOFF-0155)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kgme review-trial", description="measure a reviewer on recorded diffs; no verdict"
    )
    parser.add_argument("--reviewer", required=True, help="a model id, or nous:<model>")
    parser.add_argument("--cases", required=True, help="TOML: [[case]] tables, optional prompt")
    return parser


def run(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    return run_named(args.reviewer, args.cases)


def run_named(reviewer: str, cases: str) -> int:
    from kgme import cli, config, ledger, paths, review, review_run, review_trial

    refused = ledger.read_worktree_refusal(paths.root())
    if not refused and review.route_for(reviewer) != review.NOUS_ROUTE:
        refused = cli.read_reviewer_refusal(config.read_config())
    if refused:
        print(f"kgme review trial: {refused}", file=sys.stderr)
        return 2
    try:
        path = Path(cases)
        text, places = path.read_text(encoding="utf-8"), review_run.read_places(False)
        return review_trial.run_trial(text, path.parent, reviewer, places)
    except (OSError, ValueError) as error:
        print(f"kgme review trial: {error}", file=sys.stderr)
        return 2
