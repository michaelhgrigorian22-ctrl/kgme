import argparse
from typing import NoReturn

EPILOG = "kgme alert --problem SLUG --stuck SENTENCE --answer-in CHAT"


class QuietParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(2, "kgme alert: refused: wrong arguments; see kgme alert --help\n")


def build_parser() -> argparse.ArgumentParser:
    parser = QuietParser(
        prog="kgme alert",
        description="Tell Michou that an agent is stuck on an act that is his (ADR-043).",
        allow_abbrev=False,
    )
    parser.add_argument("--problem", required=True, help="a short name for the problem, kebab-case")
    parser.add_argument("--stuck", required=True, help="one sentence: what is stuck")
    parser.add_argument("--answer-in", required=True, help="the name of the chat to answer in")
    parser.add_argument("--dry-run", action="store_true", help="print it and send nothing")
    return parser


def run(argv: list[str]) -> int:
    from kgme import alert, alert_io, config, paths

    args = build_parser().parse_args(argv)
    routes = alert_io.Routes(alert_io.read_keychain, alert_io.open_smtp, alert_io.run_hermes)
    return alert_io.run_alert(
        paths.root(),
        config.read_config(),
        alert.Alert(args.problem, args.stuck, args.answer_in),
        routes,
        clock=alert_io.read_now,
        dry_run=args.dry_run,
    )
