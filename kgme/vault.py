"""The vault reader, effects half of the validator: which files to lint, and their text.

Purpose: walk the roots `kgme.toml` `[lint]` names, skip the exempt paths the schema lists,
and hand each note's text to `kgme/lint.py` once, however the roots overlap. By default only
the commit's files (the index), counting the untracked ones skipped; `--all` the whole walk.
Inputs: root directories, exempt paths, directory names to skip, the repository root.
Outputs: `(repo-relative path, text)` pairs, roots in the given order, sorted within each.
Side effects: reads files. Writes nothing. A root that is not a directory raises
`FileNotFoundError`: a mistyped root must not lint nothing and report success.
`read_coherence_inputs` also reads what `kgme.coherence` checks: the handoffs, the live
documents, every path in the index (tracked and staged, with the folders above them, through
one `git ls-files`), kept apart the file list of the `design` branch (the local branch, else
`origin/design`, through one `git ls-tree`; HANDOFF-0049), and the `kgme.toml`
`[clean.targets]` entries, whose paths are regenerated and so absent by design. Every input
is a function of the commit, so `main`, the design worktree, a fresh clone, and a crew
workspace agree (HANDOFF-0054): nothing this machine's runs created counts.
"""

import subprocess
from datetime import datetime
from pathlib import Path

from kgme import caps, coherence, config, constitution
from kgme.frontmatter import parse_frontmatter

DESIGN_REFS = ("design", "origin/design")
RENAME_SIMILARITY = 90
LIVE_SINGLE = ("README.md", "docs/README.md", "docs/STATUS.md")
LIVE_FOLDERS = ("docs/readers", "docs/plans")


def is_exempt(path: Path, exempt: list[Path], skip_dirs: tuple[str, ...]) -> bool:
    """True if `path` is an exempt file, lies under an exempt directory, has a skipped part, or
    is a `README.md`: the index of its folder, not a note (schema v1.4, HANDOFF-0041)."""
    if path.name == "README.md":
        return True
    if any(part in skip_dirs for part in path.parts):
        return True
    for root in exempt:
        if path == root or root in path.parents:
            return True
    return False


def read_note_paths(
    roots: list[Path], exempt: list[Path], skip_dirs: tuple[str, ...]
) -> list[Path]:
    """Every `.md` under `roots` minus the exemptions, each file once, roots in order."""
    found: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            raise FileNotFoundError(f"lint root is not a directory: {root}")
        for path in sorted(root.rglob("*.md")):
            resolved = path.resolve()
            if resolved in seen or is_exempt(path, exempt, skip_dirs):
                continue
            seen.add(resolved)
            found.append(path)
    return found


def read_texts(found: list[Path], repo_root: Path) -> list[tuple[str, str]]:
    """Each path as repo-relative path and text."""
    notes: list[tuple[str, str]] = []
    for path in found:
        try:
            rel = path.relative_to(repo_root).as_posix()
        except ValueError:
            rel = path.as_posix()
        notes.append((rel, path.read_text(encoding="utf-8", errors="replace")))
    return notes


def read_notes(
    roots: list[Path], exempt: list[Path], skip_dirs: tuple[str, ...], repo_root: Path
) -> list[tuple[str, str]]:
    """Every `.md` under `roots` minus the exemptions, each file once, as repo-relative path
    and text: the whole working tree, which `kgme lint --all` reads."""
    return read_texts(read_note_paths(roots, exempt, skip_dirs), repo_root)


def read_index(base: Path) -> frozenset[Path] | None:
    """The files of the commit: every path `git ls-files --cached` lists (tracked and staged),
    resolved; None outside a git work tree, where the walk is all there is."""
    done = subprocess.run(
        ["git", "ls-files", "-z", "--cached"], cwd=base, capture_output=True, check=False
    )
    if done.returncode != 0:
        return None
    return frozenset((base / p).resolve() for p in done.stdout.decode().split("\0") if p)


def read_commit_notes(
    roots: list[Path], exempt: list[Path], skip_dirs: tuple[str, ...], repo_root: Path
) -> tuple[list[tuple[str, str]], int]:
    """`kgme lint`'s default (HANDOFF-0054, 0042): the notes of the commit, and how many
    walked files under `repo_root` it skipped because the index does not list them. A path
    outside `repo_root` (a `--root` elsewhere) and every path outside a git work tree are
    walked, since no index speaks for them."""
    found = read_note_paths(roots, exempt, skip_dirs)
    index = read_index(repo_root)
    if index is None:
        return read_texts(found, repo_root), 0
    base = repo_root.resolve()
    kept = [p for p in found if p.resolve() in index or base not in p.resolve().parents]
    return read_texts(kept, repo_root), len(found) - len(kept)


def read_skills(base: Path, index: bool = True) -> list[tuple[str, str]]:
    folder = base / "skills"
    if not folder.is_dir():
        return []
    found = sorted(folder.rglob("*.md"))
    listed = read_index(base) if index else None
    if listed is not None:
        found = [path for path in found if path.resolve() in listed]
    return read_texts(found, base)


def read_skill_log(base: Path) -> subprocess.CompletedProcess:
    command = ["git", "-c", "core.quotepath=off", "log", "--reverse", f"-M{RENAME_SIMILARITY}%"]
    command += ["--diff-filter=AR"]
    command += ["--format=%x00%cI", "--name-status", "--", "skills"]
    return subprocess.run(command, cwd=base, capture_output=True, check=False)


def read_committed(base: Path) -> bool:
    command = ["git", "rev-parse", "--verify", "--quiet", "HEAD"]
    return subprocess.run(command, cwd=base, capture_output=True, check=False).returncode == 0


def read_skill_created(base: Path) -> dict[str, datetime]:
    if not base.is_dir():
        return {}
    done = read_skill_log(base)
    if done.returncode == 0:
        return caps.skill_dates(done.stdout.decode("utf-8", "surrogateescape"))
    if read_committed(base):
        raise subprocess.CalledProcessError(done.returncode, done.args, done.stdout, done.stderr)
    return {}


def with_folders(names: list[str]) -> frozenset[str]:
    """Pure: the names, and every folder above each."""
    found: set[str] = set()
    for name in names:
        parts = name.split("/")
        found.update("/".join(parts[: i + 1]) for i in range(len(parts)))
    return frozenset(found)


def read_existing_paths(base: Path) -> frozenset[str]:
    """Every repository-relative path in the index, tracked or staged, with the folders above
    them: the commit's paths, never the working tree's. A file only this machine has, untracked
    or ignored, and a folder that holds no tracked file, are absent (HANDOFF-0054).
    `CalledProcessError` when `base` is not a git checkout."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached"], cwd=base, capture_output=True, check=True
    )
    names = listed.stdout.decode("utf-8", "surrogateescape").split("\0")
    return with_folders([name for name in names if name])


def read_design_paths(base: Path) -> frozenset[str]:
    """Every file and directory on the `design` branch, kept apart from this checkout's, so a
    path the design track holds resolves only where a document points into its folders
    (review cycle 1 F3 of HANDOFF-0049). The local branch when there is one, which may be
    ahead, else `origin/design`, which a fresh clone has (HANDOFF-0054); empty when neither
    exists."""
    for ref in DESIGN_REFS:
        listed = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", ref],
            cwd=base,
            capture_output=True,
            text=True,
            check=False,
        )
        if listed.returncode == 0:
            return with_folders(listed.stdout.splitlines())
    return frozenset()


def read_regenerable(base: Path) -> tuple[str, ...]:
    """The `kgme.toml` `[clean.targets]` entries of `base`, each a root or a glob: the places
    that are regenerated and may be emptied, so absent by design. Read, never copied."""
    targets = config.read_config(base / "kgme.toml").get("clean", {}).get("targets", {})
    return tuple(entry for entries in targets.values() for entry in entries)


def read_human_paths(base: Path) -> tuple[str, ...]:
    hooks = config.read_config(base / "kgme.toml").get("hooks", {})
    return tuple(hooks.get("human_paths", ()))


def read_handoffs(base: Path) -> list[tuple[str, dict, str]]:
    """Every handoff under `docs/handoff/` as `(repo-relative path, frontmatter, body)`; one
    whose frontmatter does not parse is the schema check's finding, not this one's."""
    handoffs: list[tuple[str, dict, str]] = []
    for path in sorted((base / "docs" / "handoff").rglob("*.md")):
        if path.name == "README.md":
            continue
        try:
            data, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        handoffs.append((path.relative_to(base).as_posix(), data, body))
    return handoffs


def read_coherence_inputs(
    base: Path,
) -> tuple[
    list[tuple[str, dict, str]],
    list[tuple[str, str]],
    frozenset[str],
    str,
    frozenset[str],
    tuple[str, ...],
    dict[str, tuple[str, object]],
    str,
    dict[str, str | None],
    tuple[str, ...],
]:
    handoffs = read_handoffs(base)
    name, text = constitution.read_from_disk(base)
    rels = [rel for rel in LIVE_SINGLE if (base / rel).is_file()]
    for folder in LIVE_FOLDERS:
        rels += [p.relative_to(base).as_posix() for p in sorted((base / folder).glob("*.md"))]
    rels += [rel for rel, data, _ in handoffs if data.get("status") == "open"]
    documents = [(name, text)]
    documents += [(rel, (base / rel).read_text(encoding="utf-8")) for rel in rels]
    existing, design = read_existing_paths(base), read_design_paths(base)
    regenerable, passes = read_regenerable(base), read_passes(base)
    tracked, human = constitution.read_tracked(base), read_human_paths(base)
    return handoffs, documents, existing, text, design, regenerable, passes, name, tracked, human


def read_passes(base: Path) -> dict[str, tuple[str, object]]:
    """Effect: for each handoff, the id and `created` of its latest PASS review audit
    (`docs/audit/AUDIT-*-review-*.md`, frontmatter `handoff`, `verdict`, `created`), the
    instant its `completed:` records (HANDOFF-0060 §4); an audit that will not parse is
    left out."""
    found: dict[str, tuple[str, object]] = {}
    for path in sorted((base / "docs" / "audit").glob("AUDIT-*-review-*.md")):
        if path.is_symlink():
            continue
        try:
            fields, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        handoff, created = str(fields.get("handoff") or ""), fields.get("created")
        if fields.get("verdict") != "PASS" or not handoff or created is None:
            continue
        instant = coherence.as_instant(created)
        if instant is None or instant.tzinfo is None:
            continue
        # compared as instants, never as text: across a change of offset the later instant can
        # sort first (review cycle 2 F4)
        if handoff not in found or coherence.as_instant(found[handoff][1]) < instant:
            found[handoff] = (str(fields.get("id") or path.name), created)
    return found
