import argparse
from pathlib import Path

ORDER = 80
EPILOG = ""


def build_parser() -> argparse.ArgumentParser:
    from kgme import picker

    return picker.build_parser()


def run(argv: list[str]) -> int:
    from kgme import config, paths, picker_io

    args = build_parser().parse_args(argv)
    base = Path(args.base).resolve() if args.base else paths.root()
    settings = config.read_config()
    if args.action == "replay":
        return picker_io.run_replay(base, settings, args)
    if args.action == "label":
        return picker_io.run_label(base, settings, args)
    return picker_io.run_fit(base, settings, args)
