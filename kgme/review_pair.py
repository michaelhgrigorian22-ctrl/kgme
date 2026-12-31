import dataclasses
import re
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from kgme import gate, ledger, review, review_io, review_parse
from kgme.review_io import Places
from kgme.review_parse import Finding

FOLDER = "pair"
SIDES = ("reviewer", "also")
FINDING_ID = re.compile(r"\bF(\d+)\b")
STALE_GATE = "the check it leans on is no longer the last full green gate of this unit"
NO_GATE = "no full green check with a known tree is on record; no reviewer starts"


@dataclass(frozen=True)
class Ended:
    verdict: str
    findings: list[Finding]
    audit_id: str
    audit_path: Path


@dataclass
class Side:
    model: str
    name: str
    ended: Ended | None = None

    def folder(self, scratch: Path) -> Path:
        return scratch / FOLDER / self.name

    def desk(self, places: Places) -> Places:
        return dataclasses.replace(places, scratch=self.folder(places.scratch))


def standing_gate(history: list[dict]) -> tuple[str, str]:
    last = [e for e in history if gate.is_gate(e)][-1:]
    full = gate.full_gate(last)
    return (last[0]["id"], full[0]) if full else ("", "")


def gate_to_name(history: list[dict], leaned_on: str) -> str | None:
    standing, _ = standing_gate(history)
    if leaned_on:
        return leaned_on if standing == leaned_on else None
    asked = [e["id"] for e in history if e["kind"] == "intent"]
    return standing if standing > max(asked, default="") else ""


def read_reusable(unit: str, places: Places) -> str:
    gate_id, tree = standing_gate(review_io.read_handoff_events(unit, places.dirs))
    if not gate_id or not review.same_tree(review_io.run_tree_snapshot(places.tree), tree):
        return ""
    return gate_id


def read_builder_refusal(unit: str, reviewer: str, settings: dict, places: Places) -> str:
    from kgme import crew, land_io

    handoff, task = crew.split_unit(unit)
    branch = f"crew/{handoff}/{task}" if task else crew.integration_branch(handoff)
    recorded = ledger.read(places.dirs, stream="ledger")
    built = land_io.read_builders(settings, places.root, recorded, branch).get(unit, ())
    own = land_io.read_unit_record(settings, places.root, unit) or {}
    for builder in dict.fromkeys([*built, str(own.get("model") or "")]):
        if builder and review.same_model(reviewer, builder):
            return f"the reviewer {reviewer} is the builder {builder}"
    return ""


def flag_refusal(second: bool, skip_check: bool) -> str:
    if second:
        return "--also starts a pair and --second completes one; give one of the two"
    return "--also needs its own check; leave out --skip-check" if skip_check else ""


def read_refusal(
    unit: str, models: tuple[str, str], patch: str, settings: dict, places: Places
) -> str:
    from kgme import cli

    for model in models:
        if review.is_open_weight(model):
            return f"{model} {review.NEVER_REVIEWS}"
    if review.same_model(*models):
        return f"{models[0]} and {models[1]!r} are one model; a pair needs two"
    if any(review.route_for(model) != review.NOUS_ROUTE for model in models):
        refused = cli.read_reviewer_refusal(settings)
        if refused:
            return refused
    for model in models:
        refused = read_builder_refusal(unit, model, settings, places)
        if refused:
            return refused
    sha = review_io.sha256_text(patch)
    passed = review.reviewers_of(review_io.read_handoff_events(unit, places.dirs), sha)
    if passed:
        return f"{sha[:16]} already has a PASS of {passed[0] or '?'}; complete it with --second"
    return ""


def numbers(ids: set[str]) -> list[int]:
    return [int(i[1:]) for i in ids]


def new_ids(findings: list[Finding], shown: set[str], used: set[str]) -> dict[str, str]:
    number = max(numbers(shown | used), default=0)
    given: dict[str, str] = {}
    for finding in findings:
        if finding.id not in shown and finding.id not in given:
            number += 1
            given[finding.id] = f"F{number}"
    return given


def read_used_ids(history: list[dict], places: Places) -> set[str]:
    words = [f"{e['key'] or ''} {e['summary'] or ''}" for e in history]
    audits = {m["audit"] for said in words for m in review.AUDIT_TOKEN.finditer(said)}
    tables = [review_io.read_audit_table(places.audit_dir, audit) for audit in sorted(audits)]
    listed = {f.id for table in tables for f in review_parse.parse_rows(table)}
    return listed | {f"F{number}" for said in words for number in FINDING_ID.findall(said)}


def read_renumbered(
    unit: str, findings: list[Finding], prior: str, raw: str, places: Places
) -> tuple[list[Finding], str]:
    shown = {f.id for f in review_parse.parse_rows(prior)}
    used = read_used_ids(review_io.read_handoff_events(unit, places.dirs), places)
    given = new_ids(findings, shown, used)
    moved = [f"{old} is {new}" for old, new in given.items() if old != new]
    if moved:
        raw += "\n\n## Ids given by code\n\n" + "\n".join(moved)
    return [dataclasses.replace(f, id=given.get(f.id, f.id)) for f in findings], raw


def last_answers(history: list[dict], outcomes: list[dict]) -> list[dict]:
    intents = {e["id"]: e for e in history if e["kind"] == "intent"}
    pairs = [review.pair_of(intents.get(e.get("ref") or "")) for e in outcomes]
    if len(outcomes) > 1 and pairs[-1] and pairs[-1] == pairs[-2]:
        return [outcomes[-1], outcomes[-2]]
    return outcomes[-1:]


def is_open_row(row: str) -> bool:
    found = review_parse.parse_rows(row)
    return bool(found) and not found[0].resolved


def advance(steps: Iterator[None]) -> int | None:
    try:
        next(steps)
    except StopIteration as stop:
        return stop.value
    return None


def run_steps(steps: Iterator[None]) -> int:
    code = advance(steps)
    while code is None:
        code = advance(steps)
    return code


def run_together(
    sides: list[Side], steps: list[Iterator[None]]
) -> tuple[list[int], list[Exception]]:
    codes: list[int] = []
    failed: list[Exception] = []
    with ThreadPoolExecutor(max_workers=len(steps)) as pool:
        waiting: dict[Future, tuple[Side, Iterator[None]]] = {
            pool.submit(advance, step): (side, step)
            for side, step in zip(sides, steps, strict=True)
        }
        for done in as_completed(waiting):
            side, step = waiting[done]
            print(f"{side.model}:")
            try:
                code = done.result()
                codes.append(run_steps(step) if code is None else code)
            except Exception as error:
                print(f"kgme review: {side.model} failed: {type(error).__name__}: {error}")
                failed.append(error)
    return codes, failed


def missing_line(sides: list[Side]) -> str:
    lost = [side.model for side in sides if side.ended is None]
    kept = [side for side in sides if side.ended and side.ended.verdict == "PASS"]
    if not lost or not kept:
        return ""
    return (
        f"kgme review: no verdict of {lost[0]} counts; the PASS of {kept[0].model} stands, and "
        f"--second --reviewer {lost[0]} completes the pair"
    )


def write_pair_halt(unit: str, sides: list[Side], places: Places, arbiter: str) -> bool:
    from kgme import review_run

    ended = [side.ended for side in sides if side.ended]
    state = review.loop_state(review_io.read_handoff_events(unit, places.dirs))
    if not ended or not state.halt:
        return False
    shown = max(ended, key=lambda e: e.verdict == "BLOCK")
    findings = [f for e in ended for f in e.findings]
    review_run.write_halt(
        unit, state, findings, arbiter, places, shown.audit_path, f"cycle {state.cycles}",
        shown.audit_id,
    )  # fmt: skip
    return True


def run_pair(
    unit: str,
    models: tuple[str, str],
    dispositions: str,
    patch: str,
    places: Places,
    dry_run: bool,
    arbiter: str,
    rulings_seen: tuple[str, ...],
    contract: str,
    gate_id: str = "",
) -> int:
    from kgme import review_run

    sides = [Side(model, name) for model, name in zip(models, SIDES, strict=True)]
    steps = [
        review_run.cycle_steps(
            unit, side.model, dispositions, patch, places, dry_run, arbiter=arbiter,
            rulings_seen=rulings_seen, contract=contract, gate_id=gate_id, side=side,
        )
        for side in sides
    ]  # fmt: skip
    for _ in ("checked", "announced"):
        refused = [code for step in steps if (code := advance(step)) is not None]
        if refused:
            return max(refused)
    codes, failed = run_together(sides, steps)
    halted = write_pair_halt(unit, sides, places, arbiter)
    said = missing_line(sides)
    if said:
        print(said)
    if failed:
        raise failed[0]
    if halted:
        return 3
    return 0 if codes == [0, 0] else 1
