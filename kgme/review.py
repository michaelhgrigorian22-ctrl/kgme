"""`kgme review`, the state: what one handoff's loop has recorded, read back from the ledger.

Purpose: the ledger summaries a review cycle writes and their reconstruction into a
`LoopState` that decides the halt. The halt is ADR-023's measured non-convergence (HANDOFF-0043
amendment 16), replacing the three-cycle count: a ruling executed and the same root cause
blocking again, a reviewed diff hash seen before, or a failing-check count that has not fallen
in three consecutive gates; strike counts stay as telemetry. A finding that stood blocking two
consecutive cycles with no settled ruling goes to the arbiters (`to_arbiters`). Parsing lives
in `kgme.review_parse`, rendering in `kgme.review_text`.
Inputs: findings, identifiers, prior ledger events for one handoff; a gate's output.
Outputs: summary lines, state chunks, gate counts, a `LoopState`.
Side effects: none.
"""

import re
from dataclasses import dataclass

from kgme import events
from kgme.review_parse import Finding, counts, open_blocking

BLOCKING_INLINE = re.compile(r"blocking=(?P<ids>[F0-9,]+|-)")
BLOCKING_IN_LEDGER = re.compile(r"blocking=#(?P<count>\d+):ledger")
AUDIT_TOKEN = re.compile(r"audit=(?P<audit>AUDIT-\d{4})")
SHA_TOKEN = re.compile(r"\bsha=(?P<sha>[0-9a-f]{6,})")
RULED_TOKEN = re.compile(r"\bruled=(?P<ids>[F0-9,]+|-)")
REVIEWER_TOKEN = re.compile(r"\breviewer=(?P<model>\S+)")
ROUTE_TOKEN = re.compile(r"\sroute=(?P<route>\S+)")
NOUS_ROUTE = "nous"
BEFORE_ROUTES = ""
TREE_ROUTES = (BEFORE_ROUTES, "claude", "codex")
NAME_PARTS = re.compile(r"[a-z]+|\d+")
ALIAS_WORDS = {"latest"}
OPEN_WEIGHT = re.compile(
    r"(?:deep[-_.\s]*seek|glm|qwen|kimi|mini[-_.\s]*max|llama|mistral|mixtral"
    r"|hermes|gemma|gpt[-_.\s]*oss|nemotron|phi)(?![a-z])"
)
NEVER_REVIEWS = "is an open-weight model; it writes code and never reviews (data.open-weight)"
NOT_RECORDED = "the ledger cannot hold this reviewer's name whole; nothing is sent"
SECOND_TOKEN = " second=yes"
PAIR_TOKEN = " pair=yes"
GATE_NAMED = re.compile(r"\sgate=(?P<id>\S*)")
FAILING_TOKEN = re.compile(r"\bfailing=(?P<count>\d+)")
TREE_CHARS = 32
TREE_TOKEN = re.compile(rf"\btree=(?P<tree>[0-9a-f]{{{TREE_CHARS}}})\b")
CHECK_TOKEN = re.compile(r"\bcheck=\S+")
FAILED_TEST = re.compile(r"^(?:FAILED|ERROR) (?P<test>\S+)", re.MULTILINE)
STATE_CHUNK_CHARS = 150
CYCLES_TO_ARBITERS = 2  # the reader's two-cycle rule: the finding goes to the arbiters
GATES_WITHOUT_PROGRESS = 3  # amendment 16 (c)
# what a gate prints when it fails, counted: pytest's tally, lint's and the mods' blocking
GATE_COUNTS = (
    re.compile(r"(?P<n>\d+) failed\b"),
    re.compile(r"(?P<n>\d+) errors?\b"),
    re.compile(r"kgme lint: .*?(?P<n>\d+) blocking"),
    re.compile(r"kgme mods: .*?(?P<n>\d+) blocking"),
)


def summary_line(
    handoff: str, cycle: int, verdict_word: str, sha: str, findings: list[Finding], audit_id: str
) -> str:
    """The outcome summary `loop_state` reads back: ids inline while they fit the writer's cap,
    else a count and `ledger`, meaning the ids follow in `state_chunks` notes. Never clipped."""
    ids = open_blocking(findings)
    tally = counts(findings)
    head = f"review:{handoff} cycle {cycle} {verdict_word} sha={sha[:16]}"
    tail = (
        f"transient={tally['transient']} cosmetic={tally['cosmetic']} "
        f"advisory={tally['advisory']} audit={audit_id}"
    )
    inline = f"{head} blocking={','.join(ids) or '-'} {tail}"
    if len(inline) <= events.MAX_SUMMARY_CHARS:
        return inline
    return f"{head} blocking=#{len(ids)}:ledger {tail}"


def state_chunks(findings: list[Finding]) -> list[str]:
    """The open blocking ids in bounded pieces for `note` events, when they did not fit inline."""
    chunks: list[str] = []
    current = ""
    for finding_id in open_blocking(findings):
        candidate = f"{current},{finding_id}" if current else finding_id
        if len(candidate) > STATE_CHUNK_CHARS:
            chunks.append(current)
            current = finding_id
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def blocking_ids(summary: str, chunks: list[str] | None = None) -> set[str]:
    """The open blocking ids an outcome recorded, inline or reassembled from its state chunks.

    A deferred summary whose chunks are missing or do not add up to the recorded count is an
    incomplete reconstruction and raises, rather than returning a smaller set."""
    deferred = BLOCKING_IN_LEDGER.search(summary)
    if deferred:
        ids = {i for chunk in (chunks or []) for i in chunk.split(",") if i}
        if len(ids) != int(deferred["count"]):
            raise ValueError(
                f"state incomplete: {len(ids)} ids reassembled, {deferred['count']} recorded"
            )
        return ids
    match = BLOCKING_INLINE.search(summary)
    if not match or match["ids"] == "-":
        return set()
    return {i for i in match["ids"].split(",") if i}


def gate_failures(code: int, output: str) -> int:
    """Pure: how many checks a gate failed, from its exit code and output. A red gate whose
    output names no count is one failure, so a red gate is never zero."""
    if code == 0:
        return 0
    found = sum(int(m["n"]) for pattern in GATE_COUNTS for m in pattern.finditer(output))
    return max(found, 1)


def gate_summary(handoff: str, code: int, failing: int, tree: str = "") -> str:
    """The `gate:` note's summary `loop_state` reads back."""
    line = f"review:{handoff} gate {'green' if code == 0 else 'red'} failing={failing}"
    return f"{line} tree={tree[:TREE_CHARS]}" if tree else line


def core_name(name: str) -> str:
    folded = name.casefold()
    own = folded.removeprefix(f"{NOUS_ROUTE}:").rpartition("/")[2].partition(":")[0]
    return own or folded


def same_model(one: str, other: str) -> bool:
    a, b = one.casefold(), other.casefold()
    if a in b or b in a:
        return True
    parts = [NAME_PARTS.findall(core_name(name)) for name in (one, other)]
    tight = ["".join(found) for found in parts]
    if tight[0] in tight[1] or tight[1] in tight[0]:
        return True
    numbers = [[p for p in found if p.isdigit()] for found in parts]
    if any(x != y for x, y in zip(*numbers, strict=False)):
        return False
    words = [{p for p in found if not p.isdigit()} - ALIAS_WORDS for found in parts]
    return words[0] <= words[1] or words[1] <= words[0]


def is_open_weight(name: str) -> bool:
    return OPEN_WEIGHT.search(name.casefold()) is not None


def route_for(reviewer: str) -> str:
    if reviewer.partition(":")[0].strip().casefold() == NOUS_ROUTE:
        return NOUS_ROUTE
    return "claude" if reviewer.startswith("claude-") else "codex"


def nous_model(reviewer: str) -> str:
    return reviewer.partition(":")[2]


def route_of(summary: str) -> str:
    found = ROUTE_TOKEN.search(summary)
    return found["route"] if found else BEFORE_ROUTES


def saw_tree(route: str) -> bool:
    return route in TREE_ROUTES


def pass_counts(reviewer: str, settings: dict) -> bool:
    if route_for(reviewer) != NOUS_ROUTE:
        return True
    listed = settings.get("models", {}).get("nous_reviewers")
    return isinstance(listed, list) and nous_model(reviewer) in listed


def intent_line(handoff: str, cycle: int, sha: str, reviewer: str) -> str:
    route = route_for(reviewer)
    return f"review:{handoff} cycle {cycle} route={route} sha={sha[:16]} reviewer={reviewer}"


def gate_token(gate_id: str) -> str:
    return f" gate={gate_id}" if gate_id else ""


def named_gate(summary: str) -> str | None:
    found = GATE_NAMED.search(summary)
    return found["id"] if found else None


def pair_of(intent: dict | None) -> str:
    summary = (intent or {}).get("summary") or ""
    return (named_gate(summary) or "") if PAIR_TOKEN in summary else ""


def recorded_whole(line: str, reviewer: str) -> bool:
    kept = events.clip(events.redact(line))
    found = REVIEWER_TOKEN.search(kept)
    return kept == line and found is not None and found["model"] == reviewer


def uncounted_line(handoff: str, cycle: int, sha: str, reviewer: str, audit_id: str) -> str:
    return (
        f"review:{handoff} cycle {cycle} uncounted sha={sha[:16]} audit={audit_id} "
        f"{nous_model(reviewer)} is not in [models] nous_reviewers; it lands nothing"
    )


def reviewers_of(handoff_events: list[dict], sha: str) -> list[str]:
    named = {
        e["id"]: found["model"]
        for e in handoff_events
        if e["kind"] == "intent" and (found := REVIEWER_TOKEN.search(e["summary"] or ""))
    }
    return [
        named.get(e.get("ref") or "", "")
        for e in handoff_events
        if e["kind"] == "outcome"
        and e["status"] == "ok"
        and not (e["key"] or "").startswith("loop:")
        and f" PASS sha={sha[:16]} " in (e["summary"] or "")
    ]


def second_refusal(handoff_events: list[dict], sha: str, model: str) -> str:
    passed = reviewers_of(handoff_events, sha)
    if not passed:
        return f"--second reviews a diff that already has a PASS; {sha[:16]} has none"
    if "" in passed:
        return f"the reviewer of the PASS on {sha[:16]} is not on record"
    same = [r for r in passed if same_model(model, r)]
    if same:
        return f"{same[0]} already passed {sha[:16]}; name another model with --reviewer"
    state = loop_state(handoff_events)
    still = [i for i in state.open_ids if state.rulings.get(i, "blocking") == "blocking"]
    if still:
        return f"the last cycle blocks on {', '.join(still)}; fix it or have it ruled first"
    return ""


def same_tree(tree: str, recorded: str) -> bool:
    return len(recorded) == TREE_CHARS and tree[:TREE_CHARS] == recorded


def failed_tests(output: str) -> list[str]:
    return list(dict.fromkeys(m["test"] for m in FAILED_TEST.finditer(output)))


def green_gate(handoff_events: list[dict]) -> tuple[str, int] | None:
    gates = [
        e
        for e in handoff_events
        if e["kind"] == "note" and (e.get("key") or "").startswith("gate:")
    ]
    if not gates:
        return None
    last = gates[-1]
    summary = last.get("summary") or ""
    tree = TREE_TOKEN.search(summary)
    if " gate green " not in summary or not tree or CHECK_TOKEN.search(summary):
        return None
    number = last["key"].rsplit(":", 1)[-1]
    return tree["tree"], int(number) if number.isdigit() else len(gates)


@dataclass(frozen=True)
class LoopState:
    """Where one handoff's loop stands, read back from its ledger events.

    `cycles` counts every successful review of the handoff, for labels; `since_override`
    counts only those after the last override, for the halt bound."""

    cycles: int
    since_override: int
    open_ids: tuple[str, ...]
    survivors: tuple[str, ...]
    runs: dict[str, int]
    halt: bool
    reason: str
    active_halt: bool
    rulings: dict[str, str]
    last_audit: str | None
    to_arbiters: tuple[str, ...] = ()


def loop_state(handoff_events: list[dict]) -> LoopState:
    """Reconstruct the loop from events with `job: review:<handoff>`, in id order.

    Each successful `outcome` is one review cycle; its summary names the open blocking ids,
    inline or through `state:<outcome id>:<n>` notes, and the diff hash. An error outcome is a
    tooling failure and is not a cycle; an outcome keyed `loop:` is the loop's own close, not a
    cycle. A `note` keyed `ruling:<id>=<class>` is the settled ruling and holds until a contrary
    one; rulings survive overrides. A `note` keyed `ruling:<id>@<arbiter>=<class>` is one
    arbiter's ruling and settles nothing by itself. A `note` keyed `gate:` is one gate and its
    failing count. A `note` keyed `halt:` leaves the loop halted until an `approval` keyed
    `override:`, which clears the window the measures read and the halt but keeps `last_audit`,
    so the next cycle still sees the previous table.

    Halt (ADR-023, amendment 16), over the window since the last override: (a) a cycle after a
    settled ruling on a finding, started after that ruling, on a diff not reviewed before it,
    and whose intent names the ruling among those it knew before its gate, still has it
    blocking; (b) a diff
    hash reviewed twice with no
    settled ruling between the two reviews; (c) the
    last three gates red with a failing count that never fell. `to_arbiters`: the findings
    blocking in the last two consecutive cycles with no settled ruling.
    """
    ordered = sorted(handoff_events, key=lambda e: e["id"])
    chunks: dict[str, list[str]] = {}
    for event in ordered:
        key = event["key"] or ""
        if event["kind"] == "note" and key.startswith("state:"):
            _, owner, _ = key.split(":", 2)
            chunks.setdefault(owner, []).append(event["summary"].removeprefix("ids="))
    cycles: list[set[str]] = []
    rulings: dict[str, str] = {}
    ruled_at: dict[str, str] = {}  # finding -> the id of its settled ruling
    seen_before: dict[str, set[str]] = {}  # finding -> the diffs reviewed before its ruling
    every_sha: list[str] = []
    intent_ruled: dict[str, set[str]] = {}  # a cycle's intent -> the rulings it knew
    seconds: dict[str, str] = {}
    returned: list[str] = []
    shas: list[str] = []
    gates: list[int] = []
    active_halt = False
    last_audit: str | None = None
    total = 0
    pairs = {e["id"]: pair_of(e) for e in ordered if e["kind"] == "intent"}
    last_pair = ""
    for event in ordered:
        key = event["key"] or ""
        if event["kind"] == "intent" and (named := RULED_TOKEN.search(event["summary"] or "")):
            intent_ruled[event["id"]] = set(named["ids"].split(",")) - {"-"}
        if event["kind"] == "intent" and SECOND_TOKEN in (event["summary"] or ""):
            model = REVIEWER_TOKEN.search(event["summary"])
            seconds[event["id"]] = model["model"] if model else ""
        if event["kind"] == "approval":
            cycles, shas, gates, ruled_at, returned, active_halt = [], [], [], {}, [], False
        elif event["kind"] == "note" and key.startswith("ruling:"):
            finding_id, _, cls = key[len("ruling:") :].partition("=")
            if "@" not in finding_id:
                rulings[finding_id] = cls
                ruled_at[finding_id] = event["id"]
                seen_before[finding_id] = set(every_sha)
                shas = []  # a settled ruling is progress: the same diff may be reviewed again
        elif event["kind"] == "note" and key.startswith("gate:"):
            failing = FAILING_TOKEN.search(event["summary"])
            gates.append(int(failing["count"]) if failing else 0)
        elif event["kind"] == "note" and key.startswith("halt:"):
            active_halt = True
        elif event["kind"] == "outcome" and event["status"] == "ok" and not key.startswith("loop:"):
            ids = blocking_ids(event["summary"], chunks.get(event["id"]))
            current = {i for i in ids if rulings.get(i, "blocking") == "blocking"}
            # executed means reviewed by a cycle started after the ruling (review cycle 1 F8):
            # the outcome's intent, or the outcome itself when it names none
            # and of a diff not reviewed before it: unchanged work is no execution (cycle 2 F8)
            started = event.get("ref") or event["id"]
            sha = SHA_TOKEN.search(event["summary"])
            reviewed = sha["sha"] if sha else ""
            knew = intent_ruled.get(event.get("ref") or "")  # None: an intent that names none
            returned += sorted(
                i for i in current
                if i in ruled_at and started > ruled_at[i] and reviewed not in seen_before[i]
                and (knew is None or i in knew)
            )  # fmt: skip
            audit = AUDIT_TOKEN.search(event["summary"])
            pair = pairs.get(event.get("ref") or "", "")
            if pair and pair == last_pair and cycles:
                cycles[-1] = cycles[-1] | current
                if audit:
                    last_audit = f"{last_audit}, {audit['audit']}" if last_audit else audit["audit"]
                continue
            last_pair = pair
            cycles.append(current)
            by = seconds.get(event.get("ref") or "")
            shas.append(f"{reviewed}@{by}" if by and reviewed else reviewed)
            every_sha.append(reviewed)
            total += 1
            last_audit = audit["audit"] if audit else last_audit
    if not cycles:
        halt, reason = _gate_halt(gates)
        return LoopState(
            total, 0, (), (), {}, halt, reason or "no cycle recorded", active_halt, rulings,
            last_audit,
        )  # fmt: skip
    last = cycles[-1]
    survivors = sorted(last & cycles[-2]) if len(cycles) >= 2 else []
    runs: dict[str, int] = {}
    for finding_id in sorted(last):
        run = 0
        for cycle in reversed(cycles):
            if finding_id not in cycle:
                break
            run += 1
        runs[finding_id] = run
    seen = [sha for sha in shas if sha]
    repeated = sorted({sha for sha in seen if seen.count(sha) > 1})
    gate_halt, gate_reason = _gate_halt(gates)
    if returned:
        halt = True
        reason = f"{returned[0]} blocked again after its ruling was executed"
    elif repeated:
        halt, reason = True, f"diff {repeated[0]} was reviewed before in this window"
    elif gate_halt:
        halt, reason = True, gate_reason
    else:
        halt, reason = False, "converging"
    to_arbiters = tuple(
        i for i, run in runs.items() if run >= CYCLES_TO_ARBITERS and i not in rulings
    )
    return LoopState(
        total,
        len(cycles),
        tuple(sorted(last)),
        tuple(survivors),
        runs,
        halt,
        reason,
        active_halt,
        rulings,
        last_audit,
        to_arbiters,
    )


def _gate_halt(gates: list[int]) -> tuple[bool, str]:
    """Pure: measure (c), the last `GATES_WITHOUT_PROGRESS` gates red and never falling."""
    last = gates[-GATES_WITHOUT_PROGRESS:]
    if len(last) < GATES_WITHOUT_PROGRESS or 0 in last:
        return False, ""
    if all(later >= earlier for earlier, later in zip(last, last[1:], strict=False)):
        counts_text = ", ".join(str(n) for n in last)
        return True, f"the failing-check count has not fallen in {len(last)} gates ({counts_text})"
    return False, ""
