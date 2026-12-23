import json
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

from kgme import crew

ALLOWED_DIRS = ("docs/handoff/proposed/", "docs/adr/", "docs/readers/")
ALLOWED_FILES = ("docs/STATUS.md",)
ADR_DIR = "docs/adr/"
HANDOFF_DIR = "docs/handoff/"
LEDGER_DIR = "logs/ledger"
BRANCH = "main"
ADR_ID = re.compile(r"ADR-\d{3,6}")
APPLIES = re.compile(r"\(applies (?P<named>[^()]*)\)")
MESSAGE = re.compile(r"[a-z][a-z0-9-]*: \S[^\n\r]*")
PASS = "PASS"
BLOCK = "BLOCK"
BREAKS = "\x0b\x0c\x1c\x1d\x1e\x85  "
LONE_CR = re.compile(r"\r(?!\n)")


@dataclass(frozen=True)
class Entry:
    path: str
    in_head: bool
    exists: bool
    is_dir: bool
    changed: bool
    committed: dict
    working: dict
    sha256: str | None
    respelled: str | None = None
    breaks: tuple[str, ...] = ()
    committed_breaks: tuple[str, ...] = ()
    acceptable: bool = False
    status_only: bool = False


@dataclass(frozen=True)
class Facts:
    entries: tuple[Entry, ...]
    lint_code: int
    lint_summary: str
    diff: str
    branch: str
    operation: str
    counts: tuple[int, int] | None
    message: str | None


def allowed(path: str) -> bool:
    parts = path.split("/")
    if path.startswith("/") or any(p in ("", ".", "..") for p in parts):
        return False
    if path in ALLOWED_FILES:
        return True
    return any(path.startswith(d) and len(path) > len(d) for d in ALLOWED_DIRS)


def fold(path: str) -> str:
    return unicodedata.normalize("NFC", path).casefold()


def respelled(rel: str, names: Iterable[str]) -> str | None:
    names = set(names)
    if rel in names:
        return None
    key = fold(rel)
    return next((n for n in sorted(names) if fold(n) == key), None)


def check_allowlist(entries: tuple[Entry, ...]) -> list[str]:
    return [
        f"(a) allowlist: {e.path} is outside docs/handoff/proposed/, docs/adr/, docs/readers/ "
        "and docs/STATUS.md"
        for e in entries
        if not allowed(e.path)
    ]


def check_pathspec(entries: tuple[Entry, ...], committing: bool) -> list[str]:
    failed = []
    for e in entries:
        if e.path == LEDGER_DIR or e.path.startswith(LEDGER_DIR + "/"):
            failed.append(f"(b) pathspec: {e.path} names logs/ledger/, which is never named")
        elif e.respelled:
            failed.append(f"(b) pathspec: {e.path} is spelled {e.respelled} here; name it exactly")
        elif e.is_dir:
            failed.append(f"(b) pathspec: {e.path} is a folder; name each file")
        elif not e.exists and not e.in_head:
            failed.append(f"(b) pathspec: {e.path} is neither in the tree nor in HEAD")
    if committing and entries and not any(e.changed for e in entries):
        failed.append("(b) pathspec: no named path differs from HEAD; nothing to commit")
    return failed


def check_lint(code: int, summary: str) -> list[str]:
    if code == 0:
        return []
    if code == 1:
        return [f"(c) lint: {summary}"]
    return [f"(c) lint could not run: {summary}"]


def line_breaks(text: str) -> tuple[str, ...]:
    found = {c for c in text if c in BREAKS} | ({"\r"} if LONE_CR.search(text) else set())
    return tuple(sorted(f"U+{ord(c):04X}" for c in found))


def lines_of(text: str) -> list[str]:
    lines = text.split("\n")
    return lines[:-1] if lines[-1] == "" else lines


def added_text(diff: str) -> str:
    added, header = [], True
    for line in lines_of(diff):
        if line.startswith("diff --git "):
            header = True
        elif line.startswith("@@"):
            header = False
        elif not header and line.startswith("+"):
            added.append(line[1:])
    return "\n".join(added)


def untracked_diff(path: str, text: str) -> str:
    lines = lines_of(text)
    head = f"diff --git a/{path} b/{path}\n--- /dev/null\n+++ b/{path}\n"
    return head + f"@@ -0,0 +1,{len(lines)} @@\n" + "".join(f"+{line}\n" for line in lines)


def check_scans(diff: str) -> list[str]:
    added = added_text(diff)
    failed = [f"(d) scans: hidden character {name}" for name in crew.hidden_characters(added)]
    return failed + [f"(d) scans: secret shape: {name}" for name in crew.scan_secrets(added)]


def check_breaks(entries: tuple[Entry, ...]) -> list[str]:
    working = [
        f"(d) scans: {e.path} holds the line boundary {name}; git would split its lines"
        for e in entries
        for name in e.breaks
    ]
    return working + [
        f"(d) scans: {e.path} as committed holds the line boundary {name}; git would split "
        "its removed lines"
        for e in entries
        for name in e.committed_breaks
    ]


def check_approved(entries: tuple[Entry, ...]) -> list[str]:
    failed = []
    for e in entries:
        if e.path.startswith(ADR_DIR):
            failed += check_adr(e)
        if e.path.startswith(HANDOFF_DIR):
            failed += check_handoff(e)
    return failed


def sides_of(e: Entry) -> list[dict]:
    present = ((e.committed, e.in_head), (e.working, e.exists))
    return [fm for fm, here in present if here] or [{}]


def accepting(e: Entry) -> str:
    adr = str(e.working.get("id") or "")
    named = e.path.removeprefix(ADR_DIR).startswith(f"{adr}-") and ADR_ID.fullmatch(adr)
    was = e.committed if e.in_head else {"id": adr, "status": "proposed"}
    if not named or was.get("id") != adr or was.get("status") != "proposed":
        return ""
    return adr if e.working.get("status") == "accepted" else ""


def accepted_text(text: str) -> str | None:
    lines = text.split("\n")
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return None
        if line.rstrip() == "status: proposed":
            return "\n".join([*lines[:index], "status: accepted", *lines[index + 1 :]])
    return None


def applies(text: str, adr: str) -> bool:
    title = next((line for line in text.split("\n") if line.startswith("# ")), "")
    found = APPLIES.search(title)
    return found is not None and adr in ADR_ID.findall(found["named"])


def check_adr(e: Entry) -> list[str]:
    if e.in_head and e.committed.get("status") != "proposed":
        status = e.committed.get("status") or "no readable status"
        return [f"(e) approved: {e.path} is an ADR committed with {status}; it is Michou's"]
    adr = accepting(e)
    if adr and not e.status_only:
        return [f"(e) approved: {e.path} would accept {adr} with more than its status line "
                "changed; commit it as proposed first"]  # fmt: skip
    if adr and e.acceptable:
        return []
    if adr:
        return [f"(e) approved: {e.path} would accept {adr}, with no yes of his newer than "
                "its last commit and no landed handoff that applies it; "
                f"kgme yes accept {adr} --words <his words>"]  # fmt: skip
    if any(fm.get("status") != "proposed" for fm in sides_of(e)):
        return [f"(e) approved: {e.path} would give an ADR a status other than proposed"]
    return []


def check_handoff(e: Entry) -> list[str]:
    sides = sides_of(e)
    failed = []
    if any(fm.get("from") == "michou" for fm in sides):
        failed.append(f"(e) approved: {e.path} is from michou; adoption is his")
    if any(fm.get("status") != "proposed" for fm in sides):
        failed.append(f"(e) approved: {e.path} has a status other than proposed")
    return failed


def check_quiet(branch: str, operation: str, counts: tuple[int, int] | None) -> list[str]:
    failed = []
    if branch != BRANCH:
        failed.append(f"(f) quiet: the branch is {branch}, not {BRANCH}")
    if operation:
        failed.append(f"(f) quiet: a {operation} is in progress")
    if counts is None:
        failed.append("(f) quiet: the branch has no upstream")
    elif counts[0]:
        failed.append(f"(f) quiet: HEAD is {counts[0]} behind its upstream")
    return failed


def check_message(message: str | None) -> list[str]:
    if message is None or MESSAGE.fullmatch(message):
        return []
    return ["(g) message: one line, `<area>: <what>`, the area lower-case"]


def check(facts: Facts) -> list[str]:
    return [
        *check_allowlist(facts.entries),
        *check_pathspec(facts.entries, facts.message is not None),
        *check_lint(facts.lint_code, facts.lint_summary),
        *check_scans(facts.diff),
        *check_breaks(facts.entries),
        *check_approved(facts.entries),
        *check_quiet(facts.branch, facts.operation, facts.counts),
        *check_message(facts.message),
    ]


def verdict(failed: list[str]) -> str:
    return BLOCK if failed else PASS


def render(failed: list[str]) -> str:
    return "\n".join([verdict(failed), *failed])


PUSHED = {True: "yes", False: "not yet", None: "unknown"}
UNREAD = "with its sha unread"
LANDING_ERRORS = ("commit_error", "push_error")


def landing(landed: dict | None) -> str:
    if landed is None:
        return ""
    return f" {landed['commit'] or UNREAD}, pushed {PUSHED[landed['pushed']]}"


def committed_line(landed: dict) -> str:
    return f"committed {landed['commit'] or UNREAD}; pushed: {PUSHED[landed['pushed']]}"


def landing_errors(landed: dict | None) -> dict:
    return {k: landed[k] for k in LANDING_ERRORS if landed and k in landed}


def short_summary(mode: str, sha: str | None) -> str:
    landed = f"; landed {sha}" if sha else ""
    return f"kgme commit {mode}: the full outcome was refused{landed}"


def payload(
    entries: tuple[Entry, ...],
    failed: list[str],
    sha: str | None,
    pushed: bool | None,
    lint: list[str],
    extra: dict,
) -> str:
    record = {
        "paths": [{"path": e.path, "sha256": e.sha256} for e in entries],
        "verdict": verdict(failed),
        "failed": failed,
        "commit": sha,
        "pushed": pushed,
        "lint": lint,
        **extra,
    }
    return json.dumps(record, ensure_ascii=False, indent=2) + "\n"


def error_payload(rels: list[str], reason: str, extra: dict) -> str:
    record = {"paths": [{"path": r, "sha256": None} for r in rels], "error": reason, **extra}
    return json.dumps(record, ensure_ascii=False, indent=2) + "\n"
