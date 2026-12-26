import os
import subprocess
import sys
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from kgme import (
    capture,
    clean_fs,
    commit,
    commit_io,
    crew,
    events,
    ledger,
    rules,
    sync_git,
    yes,
    yes_io,
)
from kgme.checks.stale_rule import check_stale_rules, is_booted

ACTOR = "kgme.rule"
REFUSED = 2
LOCK_NAME = "kgme-rules.lock"
LOCK_WAIT = 10.0
FAILURES = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


def read_page(base: Path) -> rules.Page:
    try:
        data = clean_fs.read_regular_bytes(base, base / rules.PAGE)
        return rules.parse(data.decode("utf-8"))
    except (clean_fs.Refused, OSError, ValueError) as error:
        raise ValueError(f"{rules.PAGE} is not readable: {error}") from error


def read_boot_files(base: Path) -> list[tuple[str, str]]:
    command = ["ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = sync_git.run_git(command, base)
    found = []
    for name in sorted(set(filter(None, listed.stdout.split("\0")))):
        path = base / name
        if not is_booted(name) or path.is_symlink() or not path.exists():
            continue
        data = clean_fs.read_regular_bytes(base, path)
        found.append((name, data.decode("utf-8", errors="replace")))
    return found


def run_list(base: Path, topics: Iterable[str]) -> int:
    try:
        print(rules.body(read_page(base), topics), end="")
    except ValueError as error:
        print(f"kgme rule: {error}", file=sys.stderr)
        return REFUSED
    return 0


def run_check(base: Path) -> int:
    try:
        page = read_page(base)
        found = check_stale_rules(read_boot_files(base), page.replaced)
    except (clean_fs.Refused, *FAILURES) as error:
        print(f"kgme rule: the check could not run: {error}", file=sys.stderr)
        return REFUSED
    for finding in found:
        print(finding.row())
    print(f"kgme rule: {len(found)} stale wordings of {len(page.rules)} rules")
    return 1 if found else 0


def key_for(key: str) -> str:
    return f"rule:{key}"


def read_since(recorded: list[dict], key: str, now: datetime) -> datetime:
    withdrawn = {e["ref"] for e in recorded if e["kind"] == "correction" and e["actor"] == ACTOR}
    used = [
        datetime.fromisoformat(e["ts"])
        for e in recorded
        if e["kind"] == "approval"
        and e["actor"] == ACTOR
        and e["key"] == key_for(key)
        and e["id"] not in withdrawn
    ]
    return max([now - yes.WINDOW, *used])


def make(kind: str, key: str, summary: str, ref: str | None = None) -> dict:
    return events.make_event(
        source="kgme",
        actor=ACTOR,
        kind=kind,
        job="rule",
        key=key_for(key),
        summary=summary,
        ref=ref,
    )


def read_quoted_event(
    home: Path, recorded: list[dict], key: str, words: str, now: datetime
) -> tuple[dict | None, str]:
    if len(words.strip()) < yes.MIN_CHARS:
        return None, f"the quote is under {yes.MIN_CHARS} characters"
    try:
        capture.check_words(words)
    except capture.Unreadable as error:
        return None, str(error).replace("capture one line", "quote one line")
    found, why = yes_io.read_answer(home, words, read_since(recorded, key, now), now)
    if found is None:
        return None, why
    where = f"{found.where}/{found.id}"
    summary = f"rule {key} message={where} at={yes.stamp_of(found)}: {words}"
    if not yes.fits(summary):
        return None, "the quote would not fit one ledger event unchanged; quote less of it"
    return make("approval", key, summary), ""


def read_repo_problem(base: Path) -> str:
    if commit_io.read_toplevel(base) != base.resolve():
        return f"{base} is not the top of a git checkout"
    if ledger.read_main_checkout(base) != base.resolve():
        return "a rule is set in the main checkout, never in a workspace"
    held = commit.check_quiet(
        sync_git.read_branch(base), commit_io.read_operation(base), sync_git.read_counts(base)
    )
    if held:
        return held[0]
    changed = sync_git.run_git(["status", "--porcelain", "--", rules.PAGE], base).stdout.strip()
    return f"{rules.PAGE} has a change that is not committed" if changed else ""


def scan_problem(texts: Iterable[str]) -> str:
    joined = "\n".join(texts)
    hidden = crew.hidden_characters(joined)
    if hidden:
        return f"hidden character {hidden[0]}"
    secrets = crew.scan_secrets(joined)
    return f"secret shape: {secrets[0]}" if secrets else ""


def write_page(base: Path, text: str) -> None:
    target = base / rules.PAGE
    clean_fs.read_no_link_above(target, base)
    if target.is_symlink():
        raise clean_fs.Refused(f"{rules.PAGE} is a symlink")
    temp = target.with_name(f".{target.name}.tmp-{events.new_ulid()}")
    try:
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def write_back(base: Path, text: str) -> str:
    try:
        write_page(base, text)
        sync_git.run_git(["--literal-pathspecs", "add", "--", rules.PAGE], base)
    except (clean_fs.Refused, *FAILURES) as error:
        return f"; {rules.PAGE} was not put back: {commit_io.reason_of(error)}"
    return ""


def refuse(why: str) -> int:
    print(f"kgme rule: refused: {why}", file=sys.stderr)
    return REFUSED


def run_set(
    base: Path,
    settings: dict,
    key: str,
    text: str,
    words: str | None,
    patterns: Iterable[str],
    home: Path | None = None,
    now: datetime | None = None,
) -> int:
    marker = yes_io.read_marker(os.environ)
    if marker:
        return refuse(f"{marker} is set: a builder session never sets a rule")
    base = base.resolve()
    try:
        problem = read_repo_problem(base)
        if problem:
            return refuse(problem)
        lock, _ = sync_git.write_lock(clean_fs.read_git_dir(base) / LOCK_NAME, LOCK_WAIT)
    except FAILURES as error:
        return refuse(commit_io.reason_of(error))
    if lock is None:
        return refuse("another kgme rule is running")
    try:
        problem = read_repo_problem(base)
        if problem:
            return refuse(problem)
        now = now or datetime.now().astimezone()
        return write_rule(base, settings, key, text, words, tuple(patterns), home, now)
    except (clean_fs.Refused, *FAILURES) as error:
        return refuse(commit_io.reason_of(error))
    finally:
        os.close(lock)


def write_rule(
    base: Path,
    settings: dict,
    key: str,
    text: str,
    words: str | None,
    patterns: tuple[str, ...],
    home: Path | None,
    now: datetime,
) -> int:
    page = read_page(base)
    before = (base / rules.PAGE).read_text(encoding="utf-8")
    problem = rules.set_problem(page, key, text, patterns) or scan_problem([text, *patterns])
    if problem:
        return refuse(problem)
    dirs = ledger.read_base_dirs(settings, base)
    old = page.rule(key)
    if words is not None:
        recorded = ledger.read(dirs, stream="ledger")
        event, why = read_quoted_event(home or yes_io.read_home(), recorded, key, words, now)
        if event is None:
            return refuse(why)
    elif rules.is_held(key, text, old.text if old else ""):
        return refuse(f"{key} touches a provider, a tier, a budget or an act of his; give --word")
    else:
        event = make("note", key, events.clip(events.redact(f"rule {key}: {text}")))
    rule = rules.Rule(key, text, f"{event['id']}, {now:%Y-%m-%d}")
    changed = rules.with_modified(
        rules.with_rule(page, rule, patterns), now.isoformat(timespec="seconds")
    )
    after = rules.render(changed)
    rules.parse(after)
    ledger.append(event, dirs)
    try:
        write_page(base, after)
        commit_io.write_commit(base, [rules.PAGE], f"rules: {key} set by {event['id']}")
    except (clean_fs.Refused, *FAILURES) as error:
        if read_committed(base) != after:
            why = f"{commit_io.reason_of(error)}{write_back(base, before)}"
            said = events.clip(events.redact(f"rule {key} was not set: {why}"))
            ledger.append(make("correction", key, said, event["id"]), dirs)
            return refuse(why)
    print(f"kgme rule: {rule.line()}")
    return 0


def read_committed(main: Path) -> str | None:
    done = sync_git.run_git(["show", f"HEAD:{rules.PAGE}"], main, check=False)
    return done.stdout if done.returncode == 0 else None


def read_carried(main: Path, topics: Iterable[str] = ()) -> str:
    text = read_committed(main)
    if text is None:
        raise FileNotFoundError(f"{main} has no committed {rules.PAGE}")
    try:
        page = rules.parse(text)
    except ValueError:
        if tuple(topics):
            raise
        return text
    return rules.carried(page, topics)
