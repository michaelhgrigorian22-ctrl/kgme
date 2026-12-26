import argparse
from pathlib import Path

EPILOG = "kgme rule list | set KEY RULE [--word QUOTE] [--stale PATTERN] | check"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kgme rule", description="The rules in force.")
    parser.add_argument("--base", help="the checkout to act on (default: this one)")
    actions = parser.add_subparsers(dest="action", required=True)
    listed = actions.add_parser("list", help="print the rules by topic")
    listed.add_argument("--topic", action="append", default=[], help="only this topic; repeatable")
    changed = actions.add_parser("set", help="replace a rule, or add one, in one commit")
    changed.add_argument("key", help="topic.name, as `kgme rule list` prints it")
    changed.add_argument("text", metavar="rule", help="the rule, one line, present tense")
    changed.add_argument("--word", help="a quote of his message, verbatim")
    changed.add_argument(
        "--stale", action="append", default=[], help="a pattern of the old wording; repeatable"
    )
    actions.add_parser("check", help="fail on replaced wording in a file an agent boots with")
    return parser


def run(argv: list[str]) -> int:
    from kgme import config, paths, rules_io

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    if args.action == "list":
        return rules_io.run_list(base, args.topic)
    if args.action == "check":
        return rules_io.run_check(base)
    return rules_io.run_set(base, config.read_config(), args.key, args.text, args.word, args.stale)
