from collections.abc import Iterable

from kgme.lint import Finding

RULE = "layout-folder"
BESIDE = "../"


def check_folders(
    allowed: Iterable[str], found: Iterable[str], key: str, prefix: str = ""
) -> list[Finding]:
    return [
        Finding(
            f"{prefix}{name}",
            RULE,
            "blocking",
            f"`{name}/` is not in `{key}` of kgme.toml [layout]: move or remove it; "
            "allowing it is an edit of [layout], on Michou's word",
        )
        for name in sorted(set(found) - set(allowed))
    ]
