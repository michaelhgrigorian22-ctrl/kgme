import re
import subprocess
import tempfile
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

from kgme import nous_review, nous_send, review, review_io, review_parse
from kgme.review_io import Places
from kgme.review_parse import Finding

MAX_CALLS = 30
KEYS = {"handoff", "patch", "audit"}
AUDIT = re.compile(r"AUDIT-\d{4,}")
JUDGED = "Nothing here says whether a raised finding matches a recorded one: the conductor judges."


@dataclass(frozen=True)
class Case:
    unit: str
    audit: str
    patch: str
    recorded: list[Finding]


@dataclass(frozen=True)
class Answer:
    raised: list[Finding]
    problem: str
    tokens: int | None
    seconds: float


def parse_cases(text: str) -> list[dict[str, str]]:
    found = tomllib.loads(text).get("case")
    if not isinstance(found, list) or not found:
        raise ValueError("the cases file has no [[case]] table")
    for number, row in enumerate(found, start=1):
        if not isinstance(row, dict) or set(row) != KEYS:
            raise ValueError(f"case {number} must have the keys {', '.join(sorted(KEYS))}")
        if not all(isinstance(value, str) and value for value in row.values()):
            raise ValueError(f"case {number} has a value that is no text")
    return found


def read_audit(audit: str, places: Places) -> str:
    named = sorted(places.audit_dir.glob(f"{audit}-*.md")) if AUDIT.fullmatch(audit) else []
    if len(named) != 1:
        raise ValueError(f"{audit} names no one review audit")
    return review_io.read_text(named[0])


def read_case(row: dict[str, str], places: Places) -> Case:
    root = places.root.resolve()
    path = (root / row["patch"]).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"{row['patch']} is no file kept in the record")
    patch, audit = review_io.read_text(path), read_audit(row["audit"], places)
    if f"\nhandoff: {row['handoff']}\n" not in audit:
        raise ValueError(f"{row['audit']} is no review of {row['handoff']}")
    if f"staged diff sha256 {review_io.sha256_text(patch)}" not in audit:
        raise ValueError(f"{row['audit']} reviewed another patch than {row['patch']}")
    rows = review_parse.parse_findings(audit)
    ids = review_parse.open_blocking(rows)
    recorded = [f for f in rows if f.id in ids and f.cls == "blocking" and not f.resolved]
    return Case(row["handoff"], row["audit"], patch, recorded)


def read_text_to_send(case: Case, reviewer: str, places: Places) -> str:
    if review.route_for(reviewer) == review.NOUS_ROUTE:
        model = review.nous_model(reviewer)
        return nous_review.read_text_to_send(model, case.unit, case.patch, places)
    rules = nous_review.read_rules(case.unit, case.patch, places, nous_review.Asked())
    return nous_review.check_text(case.unit.partition(":")[0], rules, case.patch, places)


def read_cases(text: str, reviewer: str, places: Places) -> list[Case]:
    cases = []
    for number, row in enumerate(parse_cases(text), start=1):
        try:
            case = read_case(row, places)
            read_text_to_send(case, reviewer, places)
        except ValueError as error:
            raise ValueError(f"case {number}: {error}") from None
        cases.append(case)
    return cases


def run_nous(case: Case, model: str, places: Places) -> tuple[list[Finding], int | None]:
    counted: list[int | None] = []

    def send(asked: str, text: str) -> str:
        reply, tokens = nous_send.send_counted(asked, text)
        counted.append(tokens)
        nous_review.parse_reply(reply)
        return reply

    parsed, _ = nous_review.review(model, case.unit, case.patch, places, send=send)
    return parsed.findings, counted[0]


def run_other(case: Case, reviewer: str, places: Places) -> list[Finding]:
    text = read_text_to_send(case, reviewer, places)
    base = nous_send.read_temp_base()
    with (
        tempfile.TemporaryDirectory(prefix="kgme-trial-", dir=base) as empty,
        tempfile.TemporaryDirectory(prefix="kgme-trial-out-", dir=base) as kept,
    ):
        subprocess.run(["git", "init", "--quiet"], cwd=empty, check=True, capture_output=True)
        out, stream = Path(kept) / "out.md", Path(kept) / "out.jsonl"
        code, reply, _ = review_io.run_reviewer(text, reviewer, Path(empty), out, stream)
    if code != 0:
        raise RuntimeError(f"the reviewer exited {code}")
    return nous_review.parse_reply(reply).findings


def run_case(case: Case, reviewer: str, places: Places) -> Answer:
    started = time.monotonic()
    raised: list[Finding] = []
    problem, tokens = "", None
    try:
        if review.route_for(reviewer) == review.NOUS_ROUTE:
            raised, tokens = run_nous(case, review.nous_model(reviewer), places)
        else:
            raised = run_other(case, reviewer, places)
    except Exception as error:
        problem = f"{type(error).__name__}: {error}"
    return Answer(raised, problem, tokens, time.monotonic() - started)


def finding_lines(found: list[Finding]) -> list[str]:
    return [f"    {f.id} [{f.cls}] {f.where}: {f.text}" for f in found] or ["    none"]


def cost_line(calls: int, tokens: int | None, seconds: float) -> str:
    counted = "tokens not reported" if tokens is None else f"{tokens} tokens"
    return f"{calls} call{'' if calls == 1 else 's'}, {counted}, {seconds:.1f} seconds"


def case_lines(name: str, case: Case, answer: Answer) -> list[str]:
    said = [f"    no answer: {answer.problem}"] if answer.problem else finding_lines(answer.raised)
    return [
        f"{name}: {case.unit}, {case.audit}, patch {review_io.sha256_text(case.patch)[:16]}",
        "  blocking findings on record:", *finding_lines(case.recorded),
        "  findings raised now:", *said,
        f"  {cost_line(1, answer.tokens, answer.seconds)}",
    ]  # fmt: skip


def run_trial(text: str, reviewer: str, places: Places) -> int:
    cases = read_cases(text, reviewer, places)
    answers: list[Answer] = []
    for number, case in enumerate(cases[:MAX_CALLS], start=1):
        answers.append(run_case(case, reviewer, places))
        for line in case_lines(f"case {number} of {len(cases)}", case, answers[-1]):
            print(line, flush=True)
    known = [a.tokens for a in answers if a.tokens is not None]
    total = sum(known) if len(known) == len(answers) else None
    failed = sum(bool(a.problem) for a in answers)
    left = len(cases) - len(answers)
    print(f"{reviewer}: {cost_line(len(answers), total, sum(a.seconds for a in answers))}")
    if failed:
        print(f"{failed} of {len(answers)} calls gave no answer")
    if left:
        print(f"stopped at {MAX_CALLS} calls; {left} cases not sent")
    print(JUDGED)
    return 1 if failed or left else 0
