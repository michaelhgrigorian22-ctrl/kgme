import argparse
import subprocess
import sys
from datetime import UTC, date, datetime
from pathlib import Path

ORDER = 90


def add_parser(subcommands: argparse._SubParsersAction) -> None:
    lint_parser = subcommands.add_parser("lint", help="validate every note under memory/ and docs/")
    lint_parser.add_argument(
        "--root", action="append", help="lint this root instead of kgme.toml's"
    )
    lint_parser.add_argument(
        "--include-cosmetic", action="store_true", help="print cosmetic findings"
    )
    lint_parser.add_argument(
        "--base", help="directory the folder rules and exemptions are relative to (repo root)"
    )
    lint_parser.add_argument(
        "--all", action="store_true", help="walk the working tree, untracked files included"
    )
    lint_parser.add_argument(
        "--quiet", action="store_true", help="print the blocking lines and the summary only"
    )


def run(args: argparse.Namespace) -> int:
    """`kgme lint` (HANDOFF-0031): one line per finding, a summary, exit 1 on any blocking one."""
    from kgme import config, lint, paths, vault
    from kgme.caps import check_caps, read_caps

    settings = config.read_config()
    section = settings["lint"]
    base = Path(args.base).resolve() if args.base else paths.root()
    roots = (
        [Path(r).resolve() for r in args.root]
        if args.root
        else [paths.resolve(r, base) for r in section["roots"]]
    )
    exempt = [paths.resolve(p, base) for p in section["exempt"]]
    skip_dirs = tuple(section["skip_dirs"])
    skipped = 0
    try:
        tracks = lint.read_tracks(settings)
        caps = read_caps(settings)
        if args.all:
            notes = vault.read_notes(roots, exempt, skip_dirs, base)
        else:
            notes, skipped = vault.read_commit_notes(roots, exempt, skip_dirs, base)
    except (FileNotFoundError, ValueError) as error:
        print(f"kgme lint: {error}", file=sys.stderr)
        return 2
    findings = lint.lint_files(notes, tracks) + check_caps(notes, caps)
    if not args.root:
        skills = vault.read_skills(base, index=not args.all)
        try:
            created = vault.read_skill_created(base)
        except subprocess.CalledProcessError as error:
            said = error.stderr.decode("utf-8", "replace").strip() or f"exit {error.returncode}"
            print(f"kgme lint: git could not date the skills: {said}", file=sys.stderr)
            return 2
        now = datetime.now(UTC)
        findings += check_caps(skills, caps, created, now)
    if not args.root and (base / "CLAUDE.md").is_file():
        from kgme import coherence  # the repository's own tree, not a fixture's (HANDOFF-0049)

        cls = coherence.finding_class(
            date.today(), settings.get("coherence", {}).get("blocking_from")
        )
        findings += coherence.check_tree(*vault.read_coherence_inputs(base), cls=cls)
        from kgme import toolbox_read  # every third-party thing has its row (ADR-020, 0044)

        findings += toolbox_read.read_findings(base)
        from kgme import cheap, toolbox

        findings += toolbox.check_nous(cheap.read_registry_rows(base), settings)
        from kgme import skills  # a skill copy that drifted from skills/ (HANDOFF-0048 §7)

        findings += skills.read_findings(base)
    if not args.root:
        from kgme import roles_io  # every role under roles/, index or tree (HANDOFF-0071)

        findings += roles_io.read_findings(base, settings, index=not args.all)
    if not args.root and base == paths.root():
        from kgme import layout_read

        try:
            findings += layout_read.read_findings(base, settings)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            print(f"kgme lint: the folders could not be read: {error}", file=sys.stderr)
            return 2
    for finding in findings:
        if args.quiet and finding.cls != "blocking":
            continue
        if finding.cls != "cosmetic" or args.include_cosmetic:
            print(finding.line())
    tally = lint.counts(findings)
    untracked = f"; {skipped} untracked skipped; `--all` walks them" if skipped else ""
    print(
        f"kgme lint: {len(notes)} notes, {tally['blocking']} blocking, "
        f"{tally['advisory']} advisory, {tally['cosmetic']} cosmetic{untracked}"
    )
    return 1 if tally["blocking"] else 0
