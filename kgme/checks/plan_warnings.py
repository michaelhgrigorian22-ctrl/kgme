import json
from collections.abc import Sequence
from pathlib import Path

from kgme.checks import plan
from kgme.session_logic import TEMPLATES
from kgme.sync_git import run_git


def read_levels(main: Path) -> dict[str, list[str]]:
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))["permissions"].get("allow", [])
        for path in sorted((main / TEMPLATES).glob("*.json"))
    }


def read_plan_warnings(tasks: Sequence[plan.Task], main: Path) -> list[str]:
    try:
        files = [p for p in run_git(["ls-files", "-z"], main).stdout.split("\0") if p]
        found = plan.check_tasks(tasks, read_levels(main), files)
    except Exception as error:
        return [f"the plan check could not run: {type(error).__name__}: {error}"]
    return [finding.row() for finding in found]
