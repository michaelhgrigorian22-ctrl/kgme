import contextlib
import os
import re
import smtplib
import ssl
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from kgme import alert, clean_fs, conductor, events, ledger, sync_git

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
SMTP_SECONDS = 20
KEYCHAIN_SERVICE = "kgme-alerts"
KEYCHAIN_FIND = ("/usr/bin/security", "find-generic-password", "-s", KEYCHAIN_SERVICE)
KEYCHAIN_SECONDS = 20
ACCOUNT = re.compile(r'^\s*"acct"<blob>="([^"\s]+@[^"\s]+)"$', re.MULTILINE)
HERMES = ("hermes", "-p", "default", "send", "--to", "telegram")
HERMES_SECONDS = 60
LOCK_NAME = "kgme-alert.lock"
LOCK_SECONDS = 15
FAILED = 1
REFUSED = 2

Run = Callable[..., subprocess.CompletedProcess]


class Refused(Exception):
    pass


@dataclass(frozen=True)
class Login:
    account: str
    password: str = field(repr=False)


class Server(Protocol):
    def login(self, account: str, password: str) -> object: ...

    def send_message(
        self, message: EmailMessage, from_addr: str, to_addrs: list[str]
    ) -> object: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class Routes:
    read_login: Callable[[], Login | None]
    open_smtp: Callable[[], Server]
    run_hermes: Callable[[str], bool]


def read_now() -> datetime:
    return datetime.now().astimezone()


def run_quiet(command: list[str], seconds: int, run: Run) -> subprocess.CompletedProcess:
    return run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=seconds,
        check=False,
    )


def read_keychain(run: Run = subprocess.run) -> Login | None:
    listed = run_quiet([*KEYCHAIN_FIND], KEYCHAIN_SECONDS, run)
    account = ACCOUNT.search(listed.stdout)
    if listed.returncode != 0 or account is None:
        return None
    secret = run_quiet([*KEYCHAIN_FIND, "-a", account[1], "-w"], KEYCHAIN_SECONDS, run)
    password = "".join(secret.stdout.split())
    if secret.returncode != 0 or not password:
        return None
    return Login(account[1], password)


def open_smtp() -> smtplib.SMTP_SSL:
    return smtplib.SMTP_SSL(
        SMTP_HOST,
        SMTP_PORT,
        local_hostname="localhost",
        timeout=SMTP_SECONDS,
        context=ssl.create_default_context(),
    )


def run_hermes(text: str, run: Run = subprocess.run) -> bool:
    return run_quiet([*HERMES, text], HERMES_SECONDS, run).returncode == 0


def write_email(notice: alert.Alert, routes: Routes) -> str:
    try:
        login = routes.read_login()
        if login is None:
            return "no Keychain item"
        server = routes.open_smtp()
        try:
            server.login(login.account, login.password)
            server.send_message(
                alert.email_of(notice, login.account),
                from_addr=login.account,
                to_addrs=[alert.RECIPIENT],
            )
        finally:
            with contextlib.suppress(Exception):
                server.close()
    except Exception as error:
        return type(error).__name__
    return ""


def write_telegram(notice: alert.Alert, routes: Routes) -> str:
    try:
        return "" if routes.run_hermes(alert.text_of(notice)) else "hermes failed"
    except Exception as error:
        return type(error).__name__


def read_limits(dirs: ledger.Dirs, slug: str, now: datetime) -> alert.Limits:
    return alert.limits(ledger.read(dirs, stream="ledger"), slug, now)


def make_line(kind: str, slug: str, summary: str, now: datetime, **more: str | None) -> dict:
    return events.make_event(
        source="kgme",
        actor=alert.ACTOR,
        kind=kind,
        job=alert.JOB,
        key=alert.key_of(slug),
        summary=conductor.tag(events.clip(summary)),
        ts=now.isoformat(timespec="milliseconds"),
        **more,
    )


def write_intent(
    base: Path, dirs: ledger.Dirs, slug: str, clock: Callable[[], datetime]
) -> tuple[dict, int]:
    lock_path = clean_fs.read_git_dir(ledger.read_record_root(base)) / LOCK_NAME
    lock, _ = sync_git.write_lock(lock_path, LOCK_SECONDS)
    if lock is None:
        raise TimeoutError
    try:
        now = clock()
        limits = read_limits(dirs, slug, now)
        if limits.refusal:
            raise Refused(limits.refusal)
        intent = make_line("intent", slug, f"alert {slug} to be sent", now)
        ledger.append(intent, dirs)
        return intent, limits.left - 1
    finally:
        os.close(lock)


def write_outcome(
    dirs: ledger.Dirs, intent: dict, slug: str, said: str, delivered: bool, now: datetime
) -> None:
    more = {"status": "ok"} if delivered else {"status": "error", "class_": "blocking"}
    line = make_line("outcome", slug, said, now, ref=intent["id"], run_id=intent["run_id"], **more)
    ledger.append(line, dirs)


def say_refused(why: str) -> int:
    print(f"kgme alert: refused: {why}", file=sys.stderr)
    return REFUSED


def say_failed(why: str) -> int:
    print(f"kgme alert: {why}", file=sys.stderr)
    return FAILED


def run_dry(dirs: ledger.Dirs, notice: alert.Alert, now: datetime) -> int:
    limits = read_limits(dirs, notice.slug, now)
    print(f"To: {alert.RECIPIENT}\nSubject: {alert.subject_of(notice)}\n\n{alert.body_of(notice)}")
    print(f"Dry run, nothing sent. Alerts left today: {limits.left} of {alert.DAILY_LIMIT}.")
    return say_refused(limits.refusal) if limits.refusal else 0


def run_send(
    base: Path,
    dirs: ledger.Dirs,
    notice: alert.Alert,
    routes: Routes,
    clock: Callable[[], datetime],
) -> int:
    slug = notice.slug
    intent, left = write_intent(base, dirs, slug, clock)
    email = write_email(notice, routes)
    telegram = write_telegram(notice, routes) if email else ""
    delivered = not email or not telegram
    if not email:
        said = f"alert {slug} sent by email"
    elif delivered:
        said = f"alert {slug} sent by telegram, email failed ({email})"
    else:
        said = f"alert {slug} not sent, email failed ({email}), telegram failed ({telegram})"
    try:
        write_outcome(dirs, intent, slug, said, delivered, clock())
    except (OSError, ValueError, RuntimeError) as error:
        return say_failed(f"{said}; the result was not recorded ({type(error).__name__})")
    if not delivered:
        return say_failed(f"{said}; tries left today: {left}")
    print(f"kgme alert: {said}; alerts left today: {left}")
    return 0


def run_alert(
    base: Path,
    settings: dict,
    notice: alert.Alert,
    routes: Routes,
    clock: Callable[[], datetime] = read_now,
    dry_run: bool = False,
) -> int:
    problem = alert.problem(notice)
    if problem:
        return say_refused(problem)
    try:
        dirs = ledger.read_base_dirs(settings, base)
        if dry_run:
            return run_dry(dirs, notice, clock())
        return run_send(base, dirs, notice, routes, clock)
    except Refused as refusal:
        return say_refused(str(refusal))
    except (OSError, ValueError, RuntimeError) as error:
        return say_failed(f"nothing sent, the ledger or its lock failed ({type(error).__name__})")
