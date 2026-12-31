import ast
import hashlib
import itertools
import json
import re
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath

from kgme import gate, lint, review
from kgme.caps import check_caps, read_caps
from kgme.frontmatter import parse_frontmatter
from kgme.review import same_model

TRUNK = "main"
ACTOR = "kgme.land"
HELD_INDEX = re.compile(r"index\.lock'?: File exists")
PROTECTED_FILES = (
    "kgme.toml", "CLAUDE.md", "AGENTS.md", "docs/charter.md", "kgme/approve.py", "kgme/land.py",
    "kgme/land_io.py", "kgme/land_undo.py", "kgme/yes.py", "kgme/yes_io.py", "kgme/policy.py",
    "kgme/loop_outputs.py", "kgme/session.py", "kgme/session_logic.py", "kgme/handoff_open.py",
    "kgme/review.py", "kgme/gate.py", "kgme/gate_run.py", "kgme/review_run.py",
    "kgme/review_io.py", "kgme/nous_review.py", "kgme/nous_send.py", "kgme/review_trial.py",
    "Makefile", "kgme/worker_lane.py", "kgme/cheap.py", "kgme/commands/review.py",
    "kgme/crew_io.py", "kgme/nous_worker.py", "kgme/review_pair.py",
)  # fmt: skip
PROTECTED_PREFIXES = (
    "control/", "kgme/hooks/", "kgme/hermes_fence", "kgme/hermes_plugin/", ".claude/", ".codex/",
    "kgme/checks/",
)  # fmt: skip
HELD_WORDS = ("tier1", "budget")
MERGED = re.compile(r"^proven=(?P<head>[0-9a-f]{12}) merged ")
UNDONE = re.compile(r"^undone=(?P<head>[0-9a-f]{12}) ")
REVIEWER = review.REVIEWER_TOKEN
INDEX_LINE = re.compile(
    r"^index (?P<a>[0-9a-f]{40})\.\.(?P<b>[0-9a-f]{40})(?P<rest>[^\n]*)$", re.MULTILINE
)
ABBREVIATIONS = (*range(7, 17), 40)
SHA_CHARS = 16
PROOF_STATUSES = ("refused", "error")
LOOP_ACTOR = "kgme.loop"
LOOP_START = re.compile(r"\bloop (?P<unit>\S+) level=\S+ model=(?P<model>\S*)")
UNKNOWN = "?"
NOT_BUILT = ("plan", "integration")


@dataclass(frozen=True)
class Pass:
    unit: str
    sha: str
    reviewer: str
    builder: str
    audit: str
    reason: str
    at: str = ""
    route: str = review.BEFORE_ROUTES


def started_models(events: list[dict]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for event in events:
        job = event.get("job") or ""
        if (
            event["kind"] != "intent"
            or event.get("actor") != LOOP_ACTOR
            or not (event.get("key") or "").startswith("loop:")
            or not job.startswith("review:")
        ):
            continue
        unit = job.removeprefix("review:")
        named = LOOP_START.search(event.get("summary") or "")
        model = named["model"] if named and named["unit"] == unit else ""
        found.setdefault(unit, []).append(model or UNKNOWN)
    return found


def built_units(unit: str, known: set[str]) -> list[str]:
    handoff, _, task = unit.partition(":")
    if task != "integration":
        return [unit]
    return sorted(
        u for u in known
        if u.startswith(f"{handoff}:") and u.partition(":")[2] not in NOT_BUILT
    )  # fmt: skip


def builders(events: list[dict], recorded: dict[str, str]) -> dict[str, tuple[str, ...]]:
    started = started_models(events)
    known = set(started) | set(recorded)
    found: dict[str, tuple[str, ...]] = {}
    for unit in set(review_jobs(events)) | known:
        models = [
            m
            for u in built_units(unit, known)
            for m in [*started.get(u, []), *([recorded[u]] if recorded.get(u) else [])]
        ]
        found[unit] = tuple(dict.fromkeys(models))
    return found


def fold(path: str) -> str:
    return path.casefold()


def protected(changed: list[str]) -> list[str]:
    files = {fold(p) for p in PROTECTED_FILES}
    prefixes = tuple(fold(p) for p in PROTECTED_PREFIXES)
    return sorted(p for p in set(changed) if fold(p) in files or fold(p).startswith(prefixes))


def clashes(local: list[str], changed: list[str]) -> list[str]:
    here = {fold(p) for p in local}
    return sorted(p for p in set(changed) if fold(p) in here)


def patch_shas(full: str) -> tuple[str, ...]:
    def shortened(size: int) -> str:
        return INDEX_LINE.sub(lambda m: f"index {m['a'][:size]}..{m['b'][:size]}{m['rest']}", full)

    texts = (shortened(size) for size in ABBREVIATIONS)
    digests = (hashlib.sha256(t.encode("utf-8")).hexdigest()[:SHA_CHARS] for t in texts)
    return tuple(dict.fromkeys(digests))


def review_jobs(events: list[dict]) -> dict[str, list[dict]]:
    jobs: dict[str, list[dict]] = {}
    for event in sorted(events, key=lambda e: e["id"]):
        job = event.get("job") or ""
        if job.startswith("review:"):
            jobs.setdefault(job.removeprefix("review:"), []).append(event)
    return jobs


def is_verdict(event: dict, word: str) -> bool:
    summary = event.get("summary") or ""
    return (
        event["kind"] == "outcome"
        and event.get("status") == "ok"
        and not (event.get("key") or "").startswith("loop:")
        and f" {word} sha=" in summary
    )


def is_pass(event: dict) -> bool:
    return is_verdict(event, "PASS")


def standing_blocks(events: list[dict]) -> dict[str, str]:
    last: dict[tuple[str, str], str] = {}
    named: dict[str, str] = {}
    for event in sorted(events, key=lambda e: e["id"]):
        summary = event.get("summary") or ""
        if not (event.get("job") or "").startswith("review:"):
            continue
        if event["kind"] == "intent" and (found := REVIEWER.search(summary)):
            named[event["id"]] = found["model"]
        sha = review.SHA_TOKEN.search(summary)
        blocks = is_verdict(event, "BLOCK")
        if sha is None or not (blocks or is_pass(event)):
            continue
        reviewer = named.get(event.get("ref") or "", "")
        audit = review.AUDIT_TOKEN.search(summary)
        digest, source = sha["sha"][:SHA_CHARS], audit["audit"] if audit else "no audit named"
        said = f"the last verdict of {reviewer or UNKNOWN} on {digest} is BLOCK ({source})"
        last[digest, reviewer.casefold() or event["id"]] = said if blocks else ""
    return {sha: said for (sha, _), said in last.items() if said}


def block_on(digests: tuple[str, ...], blocks: dict[str, str]) -> str:
    return next((blocks[d] for d in digests if d in blocks), "")


def green_before(history: list[dict], intent_id: str) -> bool:
    earlier = [e for e in history if e["id"] < intent_id]
    asked = next((e.get("summary") or "" for e in history if e["id"] == intent_id), "")
    named = review.named_gate(asked)
    if named is not None:
        last = [e for e in earlier if gate.is_gate(e)][-1:]
        return bool(last) and last[0]["id"] == named and gate.full_gate(last) is not None
    starts = [e["id"] for e in earlier if e["kind"] == "intent"]
    start = starts[-1] if starts else ""
    gates = [
        e
        for e in earlier
        if e["id"] > start and e["kind"] == "note" and (e.get("key") or "").startswith("gate:")
    ]
    summary = f"{gates[-1].get('summary') or ''} " if gates else ""
    return (
        " gate green " in summary
        and review.TREE_TOKEN.search(summary) is not None
        and review.CHECK_TOKEN.search(summary) is None
    )


def pass_reason(
    intent: dict | None, reviewer: str, built: tuple[str, ...], green: bool, unit: str
) -> str:
    if intent is None:
        return "its review intent is not on record"
    if not reviewer:
        return "its reviewer is not named"
    if review.is_open_weight(reviewer):
        return f"{reviewer} {review.NEVER_REVIEWS}"
    route = review.route_of(intent.get("summary") or "")
    if route != review.NOUS_ROUTE and not review.saw_tree(route):
        return f"its route {route} is unknown"
    if not built or UNKNOWN in built:
        return f"the builder model of {unit} is unknown"
    same = [b for b in built if same_model(reviewer, b)]
    if same:
        return f"the reviewer {reviewer} is the builder {same[0]}"
    if not green:
        return "no green gate before it"
    return ""


def passes(events: list[dict], builders: dict[str, tuple[str, ...]]) -> list[Pass]:
    found: list[Pass] = []
    for unit, history in review_jobs(events).items():
        by_id = {e["id"]: e for e in history}
        for event in filter(is_pass, history):
            summary = event.get("summary") or ""
            sha = review.SHA_TOKEN.search(summary)
            audit = review.AUDIT_TOKEN.search(summary)
            intent = by_id.get(event.get("ref") or "")
            named = REVIEWER.search((intent or {}).get("summary") or "")
            reviewer = named["model"] if named else ""
            built = builders.get(unit, ())
            green = intent is not None and green_before(history, intent["id"])
            reason = pass_reason(intent, reviewer, built, green, unit)
            found.append(
                Pass(unit, sha["sha"][:SHA_CHARS] if sha else "", reviewer, ",".join(built),
                     audit["audit"] if audit else "", reason, event["id"],
                     review.route_of((intent or {}).get("summary") or ""))
            )  # fmt: skip
    return found


def cover(
    count: int, hashes_of: Callable[[int, int], tuple[str, ...]], found: list[Pass]
) -> tuple[list[Pass] | None, int, list[Pass]]:
    valid = {p.sha: p for p in found if not p.reason and p.sha}
    invalid = {p.sha: p for p in found if p.reason and p.sha}
    best: dict[int, list[Pass]] = {0: []}
    near: list[Pass] = []
    for end in range(1, count + 1):
        for start in sorted(best):
            if end in best:
                break
            for digest in hashes_of(start, end):
                if digest in valid:
                    best[end] = [*best[start], valid[digest]]
                    break
                if digest in invalid and invalid[digest] not in near:
                    near.append(invalid[digest])
    return best.get(count), max(best), near


def uncovered(near: list[Pass], start: str, head: str) -> str:
    if near:
        first = near[0]
        return f"the PASS {first.sha} of {first.unit} does not count: {first.reason}"
    return f"no PASS on record covers the diff from {start[:12]} to {head[:12]}"


def full_covers(
    count: int, hashes_of: Callable[[int, int], tuple[str, ...]], found: list[Pass]
) -> dict[str, list[Pass]]:
    covers = {}
    for reviewer in dict.fromkeys(p.reviewer for p in found if not p.reason):
        mine, _, _ = cover(count, hashes_of, [p for p in found if p.reviewer == reviewer])
        if mine is not None:
            covers[reviewer] = mine
    return covers


def saw_tree(found: list[Pass]) -> bool:
    return all(review.saw_tree(p.route) for p in found)


def two_covers(covers: dict[str, list[Pass]]) -> dict[str, list[Pass]]:
    for one, other in itertools.combinations(covers, 2):
        if not same_model(one, other) and (saw_tree(covers[one]) or saw_tree(covers[other])):
            return {one: covers[one], other: covers[other]}
    return {}


def missing_cover(covers: dict[str, list[Pass]]) -> str:
    if covers and not any(saw_tree(found) for found in covers.values()):
        named = ", ".join(covers)
        return f"{named} passed it whole, and safety code needs one more that saw the tree"
    has = f"{next(iter(covers))} passed it whole" if covers else "no one model passed it whole"
    return f"{has}, and safety code needs two models that are not the builder"


def flatten(value: object, prefix: str = "") -> dict[str, object]:
    if isinstance(value, dict) and value:
        pairs = [(str(k), v) for k, v in value.items()]
    elif isinstance(value, list) and any(isinstance(v, dict) for v in value):
        pairs = [(str(i), v) for i, v in enumerate(value)]
    else:
        return {prefix: value}
    found: dict[str, object] = {}
    for key, inner in pairs:
        found |= flatten(inner, f"{prefix}.{key}" if prefix else key)
    return found


def constants(text: str) -> dict[str, object]:
    found: dict[str, object] = {}
    for node in ast.parse(text).body:
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
        value = getattr(node, "value", None)
        for target in targets:
            if value is None or not isinstance(target, ast.Name) or not target.id.isupper():
                continue
            name = f"{target.id} +=" if isinstance(node, ast.AugAssign) else target.id
            try:
                found[name] = ast.literal_eval(value)
            except (ValueError, TypeError):
                found[name] = Source(ast.unparse(value))
    return found


class Source(str):
    def __repr__(self) -> str:
        return str(self)


ABSENT = Source("(absent)")
READERS: dict[str, Callable[[str], dict[str, object]]] = {
    ".toml": lambda text: flatten(tomllib.loads(text)),
    ".json": lambda text: flatten(json.loads(text or "{}")),
    ".py": constants,
}


def changed_values(path: str, before: str, after: str) -> list[tuple[str, object, object]]:
    reader = READERS.get(PurePosixPath(path).suffix)
    if reader is None:
        return []
    old, new = ({k or "(top)": v for k, v in reader(t).items() if k or v} for t in (before, after))
    pairs = [(k, old.get(k, ABSENT), new.get(k, ABSENT)) for k in dict.fromkeys([*old, *new])]
    return [(k, a, b) for k, a, b in pairs if repr(a) != repr(b)]


def held_keys(before: str, after: str) -> list[str]:
    try:
        changed = [k for k, _, _ in changed_values("kgme.toml", before, after)]
    except ValueError:
        return ["a kgme.toml that cannot be read"]
    return [
        k for k in changed
        if k.split(".")[0] == "providers" or any(w in k.casefold() for w in HELD_WORDS)
    ]  # fmt: skip


def shown(values: list) -> str:
    return ", ".join(f"`{v!r}`" for v in values)


def limit_line(path: str, key: str, before: object, after: object) -> str:
    name = f"`{path}` `{key}`"
    if isinstance(before, list | tuple) and isinstance(after, list | tuple):
        gone = [v for v in before if v not in after]
        come = [v for v in after if v not in before]
        moves = [f"removed {shown(gone)}"] if gone else []
        moves += [f"added {shown(come)}"] if come else []
        if moves:
            return f"{name}: {'; '.join(moves)}"
    return f"{name}: `{before!r}` → `{after!r}`"


def limit_lines(path: str, before: str, after: str) -> list[str]:
    try:
        return [limit_line(path, *change) for change in changed_values(path, before, after)]
    except (ValueError, SyntaxError):
        return [f"`{path}` could not be read; its limits are not listed"]


RELAND = (
    "To land it again after an undo, cut a fresh branch from main and revert the undo commit there."
)


def sheet_token(head: str) -> str:
    return f"sheet={head[:12]}"


def sheet_text(
    handoff: str, branch: str, merged: str, changed: list[str], limits: list[str],
    covers: dict[str, list[Pass]],
) -> str:  # fmt: skip
    guarded = set(protected(changed))
    files = [f"- `{p}`{' (safety code)' if p in guarded else ''}" for p in changed]
    named = [
        f"- {reviewer}{'' if saw_tree(found) else ' (saw the patch, not the tree)'}: PASS in "
        f"{', '.join(dict.fromkeys(p.audit for p in found))}"
        for reviewer, found in covers.items()
    ]
    built = ", ".join(dict.fromkeys(p.builder for found in covers.values() for p in found))
    return "\n".join([
        f"# Safety code landed: {handoff}", "",
        f"Merge {merged[:12]} of {branch} on {TRUNK}. Built by {built or UNKNOWN}.", "",
        "## Limits, before and after", *([f"- {line}" for line in limits] or ["- none moved"]), "",
        "## Reviewers", *(named or ["- none on record"]), "",
        "## Files", *files, "",
        "## Undo", f"Say \"undo {handoff}\" in chat. The conductor runs `kgme yes undo {handoff}` "
        f"with those words, then `kgme land undo {handoff}`.", "", RELAND, "",
    ])  # fmt: skip


@dataclass(frozen=True)
class Landing:
    id: str
    handoff: str
    head: str


def standing(events: list[dict]) -> list[Landing]:
    found: dict[tuple[str, str], Landing] = {}
    for event in sorted(events, key=lambda e: e["id"]):
        job = event.get("job") or ""
        if event["kind"] != "note" or event["actor"] != ACTOR or not job.startswith("land:"):
            continue
        summary, handoff = event.get("summary") or "", job.removeprefix("land:")
        if merged := MERGED.match(summary):
            place = (handoff, merged["head"])
            found.pop(place, None)
            found[place] = Landing(event["id"], handoff, merged["head"])
        elif undone := UNDONE.match(summary):
            found.pop((handoff, undone["head"]), None)
    return list(found.values())


ANSWERS = {"land": (UNDONE,), "undo": (MERGED, UNDONE)}


def asks(event: dict, act: str, handoff: str) -> bool:
    job = event.get("job") or ""
    if event["kind"] == "note" and event["actor"] == ACTOR and job == f"land:{handoff}":
        return any(shape.match(event.get("summary") or "") for shape in ANSWERS.get(act, ()))
    unit = job.removeprefix("review:")
    mine = job != unit and unit.partition(":")[0] == handoff
    return act == "land" and mine and is_pass(event)


def answered(events: list[dict], act: str, handoff: str) -> dict | None:
    found = [e for e in events if asks(e, act, handoff)]
    return max(found, key=lambda e: e["id"]) if found else None


def is_undone(events: list[dict], handoff: str, head: str) -> bool:
    undone = any(
        e["actor"] == ACTOR and e.get("job") == f"land:{handoff}" and e["kind"] == "note"
        and (e.get("summary") or "").startswith(f"undone={head[:12]} ")
        for e in events
    )  # fmt: skip
    return undone and not any(
        entry.handoff == handoff and entry.head == head[:12] for entry in standing(events)
    )


def answered_id(events: list[dict], act: str, handoff: str) -> str:
    return (answered(events, act, handoff) or {"id": ""})["id"]


def undone_note(head: str, commit: str) -> str:
    return f"undone={head[:12]} by {commit[:12]}"


def owned(found: list[Pass], handoff: str) -> list[Pass]:
    return [p for p in found if p.unit == handoff or p.unit.startswith(f"{handoff}:")]


def proven_token(head: str) -> str:
    return f"proven={head[:12]}"


def proof_kind(event: dict) -> bool:
    if event["kind"] == "note":
        return True
    return event["kind"] == "outcome" and event.get("status") in PROOF_STATUSES


def proven(events: list[dict], handoff: str, head: str) -> bool:
    return any(
        proof_kind(e)
        and e.get("job") == f"land:{handoff}"
        and (e.get("summary") or "").split(" ", 1)[0] == proven_token(head)
        for e in events
    )


def merged_note(head: str, branch: str) -> str:
    return f"{proven_token(head)} merged {branch}; the close follows"


def approve_line(head: str) -> str:
    return f"{head[:12]} needs a second PASS: kgme review --second --reviewer <another model>"


def audits_of(events: list[dict], units: set[str]) -> list[str]:
    found: list[str] = []
    for unit, history in review_jobs(events).items():
        if unit not in units:
            continue
        for event in history:
            audit = review.AUDIT_TOKEN.search(event.get("summary") or "")
            if event["kind"] == "outcome" and audit and audit["audit"] not in found:
                found.append(audit["audit"])
    return found


def closed_text(text: str, completed: str, report: str) -> str | None:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return None
        if line.rstrip() == "status: open":
            done = ["status: done", f"completed: {completed}", f"report: {report}"]
            return "\n".join([*lines[:index], *done, *lines[index + 1 :]])
    return None


def index_held(said: str) -> bool:
    return HELD_INDEX.search(said) is not None


def close_findings(rel: str, text: str, settings: dict) -> list[str]:
    files = [(rel, text)]
    tracks, caps = lint.read_tracks(settings), read_caps(settings)
    found = lint.lint_files(files, tracks) + check_caps(files, caps)
    return [f.line() for f in found if f.cls == "blocking"]


def own_report(handoff: str, added: list[tuple[str, str]]) -> str:
    named = []
    for rel, text in added:
        try:
            data, _ = parse_frontmatter(text)
        except ValueError:
            continue
        if data.get("handoff") == handoff:
            named.append(rel)
    return named[0] if len(named) == 1 else ""
