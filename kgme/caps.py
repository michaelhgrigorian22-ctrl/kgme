from dataclasses import dataclass
from datetime import date, datetime
from pathlib import PurePosixPath

from kgme.frontmatter import parse_frontmatter, split_frontmatter
from kgme.lint import Finding, is_instant

CAPS_DEFAULT = {"adr": 3000, "handoff": 4000, "skill": 4000, "reader": 6000}


@dataclass(frozen=True)
class Caps:
    limits: dict[str, int]
    since: date | datetime | None


def _since(value: object) -> date | datetime | None:
    if value is None:
        return None
    if isinstance(value, str):
        reader = date.fromisoformat if len(value) == 10 else datetime.fromisoformat
        try:
            parsed = reader(value)
        except ValueError as error:
            message = f"kgme.toml [caps] since `{value}` is not a day or an instant"
            raise ValueError(message) from error
        value = parsed
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise ValueError("kgme.toml [caps] since is an instant without an offset")
        return value
    if isinstance(value, date):
        return value
    raise ValueError(f"kgme.toml [caps] since {value!r} is not a day or an instant")


def read_caps(settings: dict) -> Caps:
    raw = settings.get("caps", {})
    if not isinstance(raw, dict):
        raise ValueError(f"kgme.toml caps must be a table, got {raw!r}")
    table = dict(raw)
    since = _since(table.pop("since", None))
    unknown = sorted(set(table) - set(CAPS_DEFAULT))
    if unknown:
        raise ValueError(f"kgme.toml [caps] has unknown key(s): {', '.join(unknown)}")
    for key, value in table.items():
        if type(value) is not int or value < 1:
            raise ValueError(f"kgme.toml [caps] {key} must be a positive integer, got {value!r}")
    return Caps({**CAPS_DEFAULT, **table}, since)


def cap_kind(rel_path: str) -> str | None:
    path = PurePosixPath(rel_path)
    if path.suffix != ".md":
        return None
    parent = path.parent.parts
    if parent == ("docs", "adr"):
        return "adr"
    if parent == ("docs", "readers"):
        return "reader"
    if parent[:2] == ("docs", "handoff"):
        return "handoff"
    if parent[:1] == ("skills",):
        return "skill"
    return None


def _created_field(text: str) -> datetime | None:
    try:
        data, _ = parse_frontmatter(text)
    except ValueError:
        return None
    created = data.get("created")
    if not is_instant(created):
        return None
    return datetime.fromisoformat(str(created))


def _created_after(instant: datetime | None, since: date | datetime | None) -> bool:
    if since is None or instant is None:
        return False
    if isinstance(since, datetime):
        return instant > since
    return instant.date() >= since


def counted_length(text: str) -> int:
    parts = split_frontmatter(text)
    return len(text) if parts is None else len(parts[1])


def check_caps(
    files: list[tuple[str, str]],
    caps: Caps,
    created: dict[str, datetime] | None = None,
    now: datetime | None = None,
) -> list[Finding]:
    found: list[Finding] = []
    for rel_path, text in files:
        kind = cap_kind(rel_path)
        counted = counted_length(text)
        if kind is None or counted <= caps.limits[kind]:
            continue
        if kind == "skill" and created is not None:
            instant = created.get(rel_path, now)
        else:
            instant = _created_field(text)
        cls = "blocking" if _created_after(instant, caps.since) else "advisory"
        message = f"{counted} characters, over the {kind} cap of {caps.limits[kind]}"
        found.append(Finding(rel_path, "cap", cls, message))
    return found


def skill_dates(log: str) -> dict[str, datetime]:
    found: dict[str, datetime] = {}
    for block in log.split("\0")[1:]:
        lines = block.strip().splitlines()
        if not lines:
            continue
        when = datetime.fromisoformat(lines[0])
        for line in lines[1:]:
            status, *names = line.split("\t")
            if status == "A" and len(names) == 1:
                found.setdefault(names[0], when)
            elif status.startswith("R") and len(names) == 2:
                found.setdefault(names[1], found.pop(names[0], when))
    return found
