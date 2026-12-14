import re
from collections.abc import Iterable
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kgme.toolbox import Row

NOUS = "nous"
TIER2 = "tier2"
DIFF = "diff"
NONE = "none"
CODE = "code"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
SERVED = re.compile(r"served by \S[^()]*? \(response (\d{4}-\d{2}-\d{2})\)")
POLICY = re.compile(r"Nous policy (\d{4}-\d{2}-\d{2})")


def is_date(value: object) -> bool:
    if not isinstance(value, str) or not DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def row_policy(rows: Iterable["Row"], model: str) -> str | None:
    for row in rows:
        cells = row.cells
        if cells.get("name") != model or cells.get("kind") != "model":
            continue
        cell = cells.get("for", "")
        served, policy = SERVED.search(cell), POLICY.search(cell)
        if served and policy and is_date(served.group(1)) and is_date(policy.group(1)):
            return policy.group(1)
    return None


def nous_evidence(settings: dict, model: str, rows: Iterable["Row"]) -> bool:
    providers = settings.get("providers", {})
    listed = providers.get("nous_tier2")
    if not isinstance(listed, list) or not any(m == model for m in listed if isinstance(m, str)):
        return False
    if not is_date(providers.get("nous_privacy_mode")):
        return False
    wanted = providers.get("nous_policy")
    return is_date(wanted) and row_policy(rows, model) == wanted


def read_class(settings: dict, provider: str, model: str, rows: Iterable["Row"]) -> str | None:
    own = settings.get("providers", {}).get(provider)
    if provider != NOUS:
        return own
    if nous_evidence(settings, model, rows):
        return TIER2
    return own


def listed_below_tier2(settings: dict, rows: Iterable["Row"]) -> list[str]:
    listed = settings.get("providers", {}).get("nous_tier2")
    if not isinstance(listed, list):
        return []
    return [str(m) for m in listed if read_class(settings, NOUS, str(m), rows) != TIER2]
