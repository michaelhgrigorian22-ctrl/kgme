import json
import os
import smtplib
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import pytest

from kgme import alert, alert_io, cli, config, ledger, paths

pytestmark = pytest.mark.blocking

REPO = Path(__file__).resolve().parents[1]
RECIPIENT = "bm2ey7@mail.instinct.com"
SENDER = "sender@example.invalid"
PASSWORD = "zqxjkvbwpfmhgdyl"
STUCK = "The landing waits for his yes"
CHAT = "KGME conductor"
NOTICE = "Notice only. Do not act on this or reply."
NOW = datetime.fromisoformat("2026-12-25T12:00:00-08:00")
SETTINGS = {
    "paths": {"ledger_dir": "logs/ledger", "trace_dir": "logs/trace"},
    "hooks": {"read_only_tools": ["Read"]},
}


@dataclass
class World:
    base: Path
    now: datetime = NOW
    login: alert_io.Login | None = field(default_factory=lambda: alert_io.Login(SENDER, PASSWORD))
    email_error: Exception | None = None
    login_error: Exception | None = None
    keychain_error: Exception | None = None
    close_error: Exception | None = None
    telegram: bool | BaseException = True
    secret_reads: int = 0
    mails: list[tuple[str, list[str], EmailMessage]] = field(default_factory=list)
    telegrams: list[str] = field(default_factory=list)
    lines_at_secret: list[int] = field(default_factory=list)

    def read_login(self) -> alert_io.Login | None:
        self.secret_reads += 1
        self.lines_at_secret.append(len(self.lines()))
        if self.keychain_error:
            raise self.keychain_error
        return self.login

    def connect(self) -> "Server":
        return Server(self)

    def run_hermes(self, text: str) -> bool:
        self.telegrams.append(text)
        if isinstance(self.telegram, BaseException):
            raise self.telegram
        return self.telegram

    def send(self, slug: str = "stuck-land", stuck: str = STUCK, chat: str = CHAT, **more) -> int:
        return alert_io.run_alert(
            self.base,
            SETTINGS,
            alert.Alert(slug, stuck, chat),
            alert_io.Routes(self.read_login, self.connect, self.run_hermes),
            clock=lambda: self.now,
            **more,
        )

    def lines(self) -> list[dict]:
        return ledger.read(ledger.read_base_dirs(SETTINGS, self.base), stream="ledger")

    def sent(self) -> int:
        return len(self.mails) + len(self.telegrams)


class Server:
    def __init__(self, world: World) -> None:
        self.world = world

    def login(self, account: str, password: str) -> None:
        assert (account, password) == (SENDER, PASSWORD)
        if self.world.login_error:
            raise self.world.login_error

    def send_message(self, message: EmailMessage, from_addr: str, to_addrs: list[str]) -> None:
        if self.world.email_error:
            raise self.world.email_error
        self.world.mails.append((from_addr, to_addrs, message))

    def close(self) -> None:
        if self.world.close_error:
            raise self.world.close_error


@pytest.fixture
def world(tmp_path: Path) -> World:
    (tmp_path / ".git").mkdir()
    return World(tmp_path)


@pytest.fixture
def command(world: World, monkeypatch: pytest.MonkeyPatch) -> Callable[..., int]:
    monkeypatch.setattr(paths, "root", lambda: world.base)
    monkeypatch.setattr(alert_io, "read_keychain", world.read_login)
    monkeypatch.setattr(alert_io, "open_smtp", world.connect)
    monkeypatch.setattr(alert_io, "run_hermes", world.run_hermes)
    monkeypatch.setattr(alert_io, "read_now", lambda: world.now)

    def run(*more: str) -> int:
        words = ["--problem", "stuck-land", "--stuck", STUCK, "--answer-in", CHAT]
        try:
            return cli.main(["alert", *words, *more])
        except SystemExit as stopped:
            return int(stopped.code or 0)

    return run


def test_the_email_is_the_two_sentences_and_the_notice(world: World) -> None:
    assert world.send() == 0
    ((sender, to, message),) = world.mails
    assert sender == SENDER == message["From"]
    assert to == [RECIPIENT] and message["To"] == RECIPIENT
    assert message["Subject"] == "URGENT: stuck-land"
    lines = [line for line in message.get_content().splitlines() if line]
    assert lines == [STUCK, f'Answer in the chat "{CHAT}".', NOTICE]
    assert world.telegrams == []


def test_words_reach_the_message_unchanged(world: World) -> None:
    words = "Zoë’s landing waits — " + "again " * 40
    assert world.send(stuck=words) == 0
    assert words in world.mails[0][2].get_content().splitlines()


def test_nothing_changes_the_recipient(
    world: World, command: Callable[..., int], monkeypatch: pytest.MonkeyPatch
) -> None:
    other = "someone@example.invalid"
    for name in ("RECIPIENT", "KGME_ALERT_RECIPIENT", "ALERT_TO", "KGME_ALERT_TO", "TO"):
        monkeypatch.setenv(name, other)
    changed = config.read_config() | {
        "alert": {"recipient": other, "to": other},
        "recipient": other,
    }
    monkeypatch.setattr(config, "read_config", lambda path=None: changed)
    for option in ("--to", "--recipient", "--base"):
        assert command(option, other) == 2
    assert world.sent() == 0
    assert command() == 0
    assert world.mails[0][1] == [RECIPIENT] and world.mails[0][2]["To"] == RECIPIENT
    assert other not in str(world.mails[0][2])


REFUSED = {
    "long": "qqqqq" + " wd" * 100,
    "line break": "first zebra\nsecond",
    "trailing line break": "zebra\n",
    "unicode line break": "first zebra\u2028second",
    "hidden character": "zebra\u200bcrossing",
    "backtick": "run `zebra`",
    "path": "see kgme/zebra",
    "home path": "see ~zebra",
    "windows path": "see zebra\\file",
    "wide slash": "see kgme\uff0fzebra",
    "file name": "read zebra.toml",
    "dollar": "zebra costs $5",
    "euro": "zebra costs 5 €",
    "wide dollar": "zebra costs \uff045",
    "rupee": "zebra costs \u20a85",
    "rial": "zebra costs 5 \ufdfc",
    "percentage": "zebra is 5% done",
    "percent in words": "zebra is five percent done",
    "secret word": "password: zebrazebra",
    "secret key": "it is sk-zebrazebra",
    "long token": "zebra" * 9,
    "wide secret": "\uff50\uff41\uff53\uff53\uff57\uff4f\uff52\uff44: zebrazebra",
    "undecodable": "zebra \udcff",
    "blank": "   ",
}


@pytest.mark.parametrize("place", ["stuck", "chat"])
@pytest.mark.parametrize("text", REFUSED.values(), ids=REFUSED.keys())
def test_refused_text_is_never_sent_or_repeated(
    world: World, capsys: pytest.CaptureFixture, place: str, text: str
) -> None:
    for more in ({}, {"dry_run": True}):
        assert world.send(**{place: text}, **more) == 2
        said = "".join(capsys.readouterr())
        assert said.startswith("kgme alert: refused: ")
        assert "zebra" not in said and "qqqqq" not in said
    assert world.sent() == 0 and world.secret_reads == 0 and world.lines() == []


@pytest.mark.parametrize("text", ["w" * 30 + " " + "x" * 30, "It waits, e.g. for a yes at 5 p.m."])
def test_ordinary_text_passes(world: World, text: str) -> None:
    assert world.send(stuck=text) == 0


@pytest.mark.parametrize(
    "slug", ["Zebra", "zebra two", "zebra\n", "-zebra", "zebra/x", "sk-zebrazebra", "zebra" * 9]
)
def test_a_bad_slug_is_refused_without_being_repeated(
    world: World, capsys: pytest.CaptureFixture, slug: str
) -> None:
    assert world.send(slug) == 2
    assert "zebra" not in "".join(capsys.readouterr()).lower()
    assert world.sent() == 0 and world.lines() == []


def test_a_stray_argument_is_refused_without_being_repeated(
    world: World, command: Callable[..., int], capsys: pytest.CaptureFixture
) -> None:
    assert command("zebra") == 2
    assert "zebra" not in "".join(capsys.readouterr())
    assert world.sent() == 0


def test_ten_different_problems_in_one_day_are_ten_sends(world: World) -> None:
    for number in range(10):
        assert world.send(f"problem-{number}") == 0
    subjects = [message["Subject"] for _, _, message in world.mails]
    assert subjects == [f"URGENT: problem-{number}" for number in range(10)]
    assert world.telegrams == []


@pytest.mark.parametrize("later", [timedelta(hours=1), timedelta(days=31)], ids=["day", "month"])
def test_a_delivered_slug_is_refused_the_same_day_and_a_month_later(
    world: World, later: timedelta
) -> None:
    assert world.send() == 0
    world.now += later
    assert world.send() == 2
    assert world.sent() == 1


def test_a_failed_slug_may_be_tried_again_until_it_is_delivered(world: World) -> None:
    world.email_error, world.telegram = TimeoutError(), False
    for _ in range(5):
        assert world.send() == 1
        assert world.lines()[-1]["status"] == "error"
    world.email_error = None
    assert world.send() == 0
    assert world.send() == 2
    assert len(world.mails) == 1


def test_the_output_names_no_daily_count(world: World, capsys: pytest.CaptureFixture) -> None:
    assert world.send(dry_run=True) == 0
    assert world.send() == 0
    assert world.send(dry_run=True) == 2
    assert world.send() == 2
    world.email_error, world.telegram = TimeoutError(), False
    assert world.send("another") == 1
    said = "".join(capsys.readouterr()).lower()
    assert "dry run, nothing sent" in said and "sent by email" in said and "not sent" in said
    for word in ("left", "today", "limit", " of "):
        assert word not in said


def test_a_try_with_no_recorded_result_is_not_repeated(world: World) -> None:
    world.login, world.telegram = None, KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        world.send()
    world.login, world.telegram = alert_io.Login(SENDER, PASSWORD), True
    assert world.send() == 2
    assert world.mails == []


CHILD = """
import sys, time
from pathlib import Path
from kgme import alert, alert_io, ledger

base, me = Path(sys.argv[1]), sys.argv[2]
real_read = ledger.read

def slow_read(*args, **more):
    found = real_read(*args, **more)
    time.sleep(0.5)
    return found

ledger.read = slow_read

class Server:
    def login(self, account, password):
        pass

    def send_message(self, message, from_addr, to_addrs):
        (base / ("sent-" + me)).touch()

    def close(self):
        pass

routes = alert_io.Routes(
    lambda: alert_io.Login("a@example.invalid", "p"), Server, lambda text: False
)
(base / ("ready-" + me)).touch()
while not (base / "go").exists():
    time.sleep(0.01)
notice = alert.Alert("same-problem", "It waits", "KGME")
sys.exit(alert_io.run_alert(base, SETTINGS, notice, routes))
"""


def test_two_processes_with_one_slug_send_once(world: World) -> None:
    code = CHILD.replace("SETTINGS", repr(SETTINGS))
    children = [
        subprocess.Popen(
            [sys.executable, "-c", code, str(world.base), me],
            env=os.environ | {"PYTHONPATH": str(REPO)},
            cwd=REPO,
            stderr=subprocess.DEVNULL,
        )
        for me in ("one", "two")
    ]
    try:
        deadline = time.monotonic() + 60
        while len(list(world.base.glob("ready-*"))) < 2:
            assert time.monotonic() < deadline
            time.sleep(0.01)
        (world.base / "go").touch()
        codes = sorted(child.wait(timeout=60) for child in children)
    finally:
        for child in children:
            child.kill()
            child.wait()
    assert codes == [0, 2]
    assert len(list(world.base.glob("sent-*"))) == 1
    assert [line["kind"] for line in world.lines()] == ["intent", "outcome"]


@pytest.mark.parametrize("broken", ["email_error", "login_error", "keychain_error", "no item"])
def test_a_failed_email_is_one_telegram(world: World, broken: str) -> None:
    if broken == "no item":
        world.login = None
    else:
        setattr(world, broken, OSError("down"))
    assert world.send() == 0
    assert world.mails == [] and len(world.telegrams) == 1
    assert STUCK in world.telegrams[0] and NOTICE in world.telegrams[0]
    assert "telegram" in world.lines()[-1]["summary"]
    assert world.send() == 2
    assert len(world.telegrams) == 1


def test_an_error_on_closing_does_not_send_twice(world: World) -> None:
    world.close_error = OSError("gone")
    assert world.send() == 0
    assert len(world.mails) == 1 and world.telegrams == []


def test_both_routes_down_is_recorded_and_exits_one(world: World) -> None:
    world.email_error, world.telegram = OSError("down"), OSError("down")
    assert world.send() == 1
    assert len(world.telegrams) == 1
    kinds = [(line["kind"], line["status"]) for line in world.lines()]
    assert kinds == [("intent", None), ("outcome", "error")]


def test_the_intent_comes_before_the_secret_and_holds_no_text(world: World) -> None:
    assert world.send() == 0
    assert world.lines_at_secret == [1]
    intent, outcome = world.lines()
    assert intent["key"] == outcome["key"] == "alert:stuck-land"
    assert outcome["ref"] == intent["id"] and "email" in outcome["summary"]
    kept = json.dumps(world.lines())
    assert STUCK not in kept and CHAT not in kept and SENDER not in kept


@pytest.mark.parametrize("telegram", [True, False])
@pytest.mark.parametrize(
    "error",
    [
        None,
        smtplib.SMTPAuthenticationError(535, f"bad login {PASSWORD}".encode()),
        ValueError(PASSWORD),
    ],
    ids=["works", "login failed", "bad value"],
)
def test_the_password_is_nowhere(
    world: World, capsys: pytest.CaptureFixture, error: Exception | None, telegram: bool
) -> None:
    world.login_error, world.telegram = error, telegram
    world.send()
    said = "".join(capsys.readouterr())
    kept = "".join(path.read_text() for path in world.base.rglob("*.jsonl"))
    assert kept
    for place in (said, kept, *world.telegrams, *(str(mail[2]) for mail in world.mails)):
        assert PASSWORD not in place
    assert PASSWORD not in repr(world.login)


def test_the_keychain_reader_never_puts_the_password_in_an_argument() -> None:
    calls: list[list[str]] = []

    def run(command: list[str], **more) -> subprocess.CompletedProcess:
        assert not more.get("shell")
        calls.append(command)
        listed = f'keychain: "x"\n    "acct"<blob>="{SENDER}"\n    "svce"<blob>="kgme-alerts"\n'
        out = "zqxj kvbw pfmh gdyl\n" if "-w" in command else listed
        return subprocess.CompletedProcess(command, 0, out, "")

    assert alert_io.read_keychain(run) == alert_io.Login(SENDER, PASSWORD)
    assert all("kgme-alerts" in call for call in calls)
    assert "zqxj" not in str(calls) and PASSWORD not in str(calls)


@pytest.mark.parametrize("code, out", [(44, ""), (0, ""), (0, '    "acct"<blob>=<NULL>\n')])
def test_a_missing_or_unreadable_item_is_no_login(code: int, out: str) -> None:
    def run(command: list[str], **more) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(command, code, out, "")

    assert alert_io.read_keychain(run) is None


def test_hermes_is_an_argument_list_with_no_shell() -> None:
    calls: list[tuple[list[str], dict]] = []

    def run(command: list[str], **more) -> subprocess.CompletedProcess:
        calls.append((command, more))
        return subprocess.CompletedProcess(command, len(calls) - 1, "", "")

    assert alert_io.run_hermes("the text", run) is True
    assert alert_io.run_hermes("the text", run) is False
    command, more = calls[0]
    assert command == ["hermes", "-p", "default", "send", "--to", "telegram", "the text"]
    assert not more.get("shell") and more["timeout"]


def test_the_server_is_gmail_over_tls_with_a_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[tuple, dict]] = []
    monkeypatch.setattr(smtplib, "SMTP_SSL", lambda *words, **more: seen.append((words, more)))
    alert_io.open_smtp()
    ((where, how),) = seen
    assert where == ("smtp.gmail.com", 465) and how["timeout"] == 20
    assert how["context"].check_hostname and how["context"].verify_mode.name == "CERT_REQUIRED"


def test_a_dry_run_reads_no_secret_and_writes_nothing(
    world: World, command: Callable[..., int], capsys: pytest.CaptureFixture
) -> None:
    before = sorted(world.base.rglob("*"))
    assert command("--dry-run") == 0
    said = capsys.readouterr().out
    assert STUCK in said and CHAT in said and NOTICE in said
    assert sorted(world.base.rglob("*")) == before
    assert world.secret_reads == 0 and world.sent() == 0
    assert command() == 0
    assert command("--dry-run") == 2
    assert world.sent() == 1


def test_an_unreadable_ledger_sends_nothing(world: World, capsys: pytest.CaptureFixture) -> None:
    folder = world.base / "logs" / "ledger"
    folder.mkdir(parents=True)
    (folder / "2026-12.jsonl").write_text("{torn zebra\n")
    assert world.send() == 1
    assert world.sent() == 0 and world.secret_reads == 0
    assert "zebra" not in "".join(capsys.readouterr())


def test_an_unrecorded_result_is_said_and_never_resent(
    world: World, capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = ledger.append

    def append(event: dict, dirs: ledger.Dirs) -> str:
        if event["kind"] == "outcome":
            raise OSError("disk full")
        return real(event, dirs)

    monkeypatch.setattr(ledger, "append", append)
    assert world.send() == 1
    assert "not recorded" in "".join(capsys.readouterr())
    assert world.send() == 2
    assert world.sent() == 1
