import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kgme.review_io import Places

ORDER = 100
CLASSES = ("blocking", "transient", "cosmetic", "advisory")


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    review_parser = subcommands.add_parser("review", help="run the review loop on the staged diff")
    review_parser.add_argument("--handoff", help="the handoff id under review, e.g. HANDOFF-0029")
    review_parser.add_argument("--reviewer", help="Codex model id; default from kgme.toml [models]")
    review_parser.add_argument(
        "--second", action="store_true", help="review a diff that has a PASS, with another model"
    )
    review_parser.add_argument("--arbiter", help="who rules on disputes; default from kgme.toml")
    review_parser.add_argument(
        "--dispositions", help="file: the builder's dispositions of prior findings"
    )
    review_parser.add_argument("--patch", help="review this patch file instead of the staged diff")
    review_parser.add_argument(
        "--skip-check", action="store_true", help="do not run make check first"
    )
    review_parser.add_argument(
        "--dry-run", action="store_true", help="print the prompt; write nothing"
    )
    review_parser.add_argument(
        "--workspace", help="review a KGME workspace's staged diff (default: the cwd, if one)"
    )
    review_parser.add_argument("--test-streams", action="store_true", help=argparse.SUPPRESS)
    review_actions = review_parser.add_subparsers(dest="action", required=False)
    rule = review_actions.add_parser("rule", help="record the arbiter's ruling on one finding")
    rule.add_argument("--handoff", required=True)
    rule.add_argument("--finding", required=True, help="the finding id, e.g. F2")
    rule.add_argument("--class", dest="cls", required=True, choices=CLASSES)
    rule.add_argument("--reason", required=True)
    rule.add_argument("--arbiter", help="who ruled; default from kgme.toml [models].arbiter")
    override = review_actions.add_parser("override", help="Michou's override of a halt")
    override.add_argument("--handoff", required=True)
    override.add_argument("--reason", required=True)
    review_actions.add_parser("audit-id", help="reserve the next AUDIT id and print it (0110)")
    arbitrate = review_actions.add_parser(
        "arbitrate", help="send one finding to the arbiter pair of [models] arbiters (0043)"
    )
    arbitrate.add_argument("--handoff", required=True)
    arbitrate.add_argument("--finding", required=True, help="the finding id, e.g. F2")
    arbitrate.add_argument("--argument", help="a file holding the builder's argument")
    trial = review_actions.add_parser("trial", help="measure a reviewer on recorded diffs")
    trial.add_argument("--reviewer", required=True, help="a model id, or nous:<model>")
    trial.add_argument("--cases", required=True, help="a TOML file of [[case]] tables")


def read_nous_refusal(
    unit: str, reviewer: str, patch: str, settings: dict, places: "Places"
) -> str:
    from kgme import crew, land_io, ledger, nous_review, review

    model = review.nous_model(reviewer)
    try:
        nous_review.read_text_to_send(model, unit, patch, places)
    except ValueError as error:
        return str(error)
    if not review.recorded_whole(review.intent_line(unit, 1, "0" * 16, reviewer), reviewer):
        return review.NOT_RECORDED
    handoff, task = crew.split_unit(unit)
    branch = f"crew/{handoff}/{task}" if task else crew.integration_branch(handoff)
    recorded = ledger.read(places.dirs, stream="ledger")
    built = land_io.read_builders(settings, places.root, recorded, branch).get(unit, ())
    own = land_io.read_unit_record(settings, places.root, unit) or {}
    for builder in dict.fromkeys([*built, str(own.get("model") or "")]):
        if builder and review.same_model(reviewer, builder):
            return f"the reviewer {reviewer} is the builder {builder}"
    return ""


def run(args: argparse.Namespace) -> int:
    """One review cycle on the staged diff (HANDOFF-0029), or a ruling or override event. From a
    worktree it refuses before reading any diff (HANDOFF-0047 review cycle 3 F12)."""
    from kgme import cli, config, ledger, paths, review, review_io, review_run
    from kgme.checks import before_review

    started = datetime.now().astimezone().isoformat(timespec="milliseconds")
    refused = ledger.read_worktree_refusal(paths.root())
    if refused:
        print(f"kgme review: {refused}", file=sys.stderr)
        return 2

    if args.action == "trial":
        from kgme.commands import review_trial

        return review_trial.run_named(args.reviewer, args.cases)
    settings = config.read_config()
    workspace = cli.read_review_workspace(args.workspace, settings)
    if isinstance(workspace, str):
        print(f"kgme review: {workspace}", file=sys.stderr)
        return 2
    places = review_run.read_places(args.test_streams, workspace)
    arbiter = args.arbiter or settings["models"]["arbiter"]
    if args.action == "rule":
        recorded = review_io.write_ruling(
            args.handoff, args.finding, args.cls, args.reason, arbiter, places
        )
        if recorded is None:
            print(
                f"kgme review: {args.finding} already has a ruling; one per finding",
                file=sys.stderr,
            )
            return 2
        print(recorded)
        return 0
    if args.action == "override":
        print(review_io.write_override(args.handoff, args.reason, places))
        return 0
    if args.action == "audit-id":
        from kgme import audit_ids

        print(audit_ids.run_reserve(places))
        return 0
    if args.action == "arbitrate":
        template, refused = cli.read_arbiters(settings)
        if refused:
            print(f"kgme review: {refused}", file=sys.stderr)
            return 2
        argument = review_io.read_text(Path(args.argument)) if args.argument else ""
        settled = review_run.run_arbiters(
            args.handoff, args.finding, argument, places, settings["models"]["arbiters"], template
        )
        if settled is None:
            print(f"kgme review: no settlement on {args.finding} (already ruled, or none ruled)")
            return 1
        print(f"{args.finding} settled {settled['class']}: {settled['reason']}")
        return 0
    if not args.handoff:
        print("kgme review: --handoff is required", file=sys.stderr)
        return 2
    model = args.reviewer or settings["models"]["reviewer"]
    through_nous = review.route_for(model) == review.NOUS_ROUTE
    refused = None if through_nous and args.reviewer else cli.read_reviewer_refusal(settings)
    if refused:
        print(f"kgme review: {refused}", file=sys.stderr)
        return 2
    if review.is_open_weight(model):
        print(f"kgme review: {model} {review.NEVER_REVIEWS}", file=sys.stderr)
        return 2
    if args.patch:
        patch = review_io.read_text(Path(args.patch))
    else:
        patch = review_io.read_staged_patch(places.tree)
    if not patch.strip():
        print("kgme review: nothing staged; stage the handoff's diff first", file=sys.stderr)
        return 2
    # the settled rulings this cycle knew before its gate, named in its intent (cycle 2 F8)
    seen = review.loop_state(review_io.read_handoff_events(args.handoff, places.dirs)).rulings
    if through_nous:
        refused = read_nous_refusal(args.handoff, model, patch, settings, places)
        if refused:
            print(f"kgme review: {refused}", file=sys.stderr)
            return 2
    if args.second:
        known = review_io.read_handoff_events(args.handoff, places.dirs)
        refused = review.second_refusal(known, review_io.sha256_text(patch), model)
        if refused:
            print(f"kgme review: {refused}", file=sys.stderr)
            return 2
    if not args.skip_check and not args.dry_run:
        checked = before_review.read_checked(patch, places.tree)
        if checked.refusals:
            print("\n".join(checked.lines()))
            return before_review.REFUSED
        code, output, tree = review_io.run_make_check(places.tree, since=started)
        if code != 0:
            print(output[-1500:], file=sys.stderr)
            print("kgme review: make check failed; a red gate is not reviewed", file=sys.stderr)
            return review_run.write_gate(args.handoff, code, output, places, arbiter, tree)
        review_run.write_gate(args.handoff, code, output, places, arbiter, tree)
    dispositions = review_io.read_text(Path(args.dispositions)) if args.dispositions else ""
    return review_run.run_cycle(
        args.handoff, model, dispositions, patch, places, args.dry_run, arbiter=arbiter,
        rulings_seen=tuple(sorted(seen)), contract=cli.read_task_contract(args.handoff, settings),
        second=args.second,
    )  # fmt: skip
