import subprocess
from collections.abc import Iterable
from pathlib import Path

from kgme.checks.change import Change
from kgme.checks.patch import NOT_FILES, is_none, parse_batch, parse_patch

GIT_SECONDS = 60


def read_blobs(ids: Iterable[str], tree: Path) -> dict[str, str]:
    asked = list(dict.fromkeys(i for i in ids if not is_none(i)))
    if not asked:
        return {}
    done = subprocess.run(
        ["git", "cat-file", "--batch"], cwd=tree, input="\n".join([*asked, ""]).encode(),
        capture_output=True, timeout=GIT_SECONDS, check=True,
    )  # fmt: skip
    return dict(zip(asked, parse_batch(done.stdout, asked), strict=True))


def read_changes(text: str, tree: Path) -> list[Change]:
    sections = [s for s in parse_patch(text) if s.mode not in NOT_FILES]
    blobs = read_blobs([i for s in sections if not is_none(s.old) for i in (s.old, s.new)], tree)
    return [
        Change(s.path, None, s.added)
        if is_none(s.old)
        else Change(s.path, blobs.get(s.old), blobs.get(s.new))
        for s in sections
    ]
