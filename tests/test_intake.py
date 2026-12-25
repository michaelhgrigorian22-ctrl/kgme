import ast
import functools
import imaplib
import json
from datetime import timedelta
from pathlib import Path

import pytest
from capturetools import SETTINGS, THURSDAY, read_job, write_vault

from kgme import capture_io, intake, intake_extract, intake_io, ledger, paths

SENDER = "notes@instinct.example"
PROVIDER = "mx.provider.example"
DMARC = "dmarc=pass header.from=instinct.example"
PASSED = f"{PROVIDER}; dkim=pass header.i=@instinct.example; {DMARC}"
QUOTED = f'{PROVIDER}; spf=pass smtp.mailfrom="x; {DMARC}"@evil.example'
SPLIT = f"{PROVIDER}; spf=pass (of a) ; {DMARC} (b) smtp.mailfrom=c"
PLANTED_CHECK = f"Authentication-Results: {PASSED}\r\nSubject:".encode()
TABLE = {"sender": SENDER, "provider": PROVIDER, "employer": ["Acme Widgets", "acme.example"]}
RULED = {**SETTINGS, "intake": TABLE}
BODY = "The operations essay is due on October 20. Professor Lee asks for five pages."
CODE = "482913"
LATER = THURSDAY + timedelta(hours=1)


def mail(body: str = BODY, checks: tuple = (PASSED,), sender: str = SENDER, **more) -> bytes:
    lines = ["Received: from out.instinct.example by mx.provider.example; Thu, 15 Oct 2026"]
    lines += [f"Authentication-Results: {check}" for check in checks]
    lines += [f"From: Instinct <{sender}>", "To: kgme@provider.example"]
    lines += [f"Subject: {more.get('subject', 'Due soon')}"]
    lines += ["Date: Thu, 15 Oct 2026 12:00:00 -0700"]
    lines += [f"Message-ID: <{more.get('ident', '1')}@instinct.example>", "MIME-Version: 1.0"]
    lines += [f"Content-Type: {more.get('kind', 'text/plain')}; charset=utf-8", "", body, ""]
    return "\n".join(lines).replace("\n", "\r\n").encode()


class Box:
    def __init__(self, *mails: bytes) -> None:
        self.mails = list(mails)
        self.bodies: list[int] = []

    def select(self, mailbox: str, readonly: bool = False) -> tuple:
        assert readonly
        return "OK", [str(len(self.mails)).encode()]

    def uid(self, command: str, *args: str) -> tuple:
        if command == "SEARCH":
            return "OK", [" ".join(str(i + 1) for i in range(len(self.mails))).encode()]
        assert command == "FETCH" and "BODY.PEEK[" in args[1]
        raw = self.mails[int(args[0]) - 1]
        if "HEADER" in args[1]:
            raw = raw[: raw.index(b"\r\n\r\n") + 4]
        else:
            self.bodies.append(int(args[0]))
        return "OK", [(b"1 (UID 1 BODY[] {9}", raw), b")"]


def an_item(**more) -> dict:
    return {
        "title": "Operations essay",
        "kind": "work",
        "asked": "Write five pages for the operations essay.",
        "who": "Professor Lee",
        "due": "2026-10-20",
        "project": "Operations",
        "quote": "The operations essay is due on October 20",
        "sure": 0.9,
        **more,
    }


class Reader:
    def __init__(self, *replies: list[dict] | str) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def __call__(self, model: str, system: str, prompt: str) -> str:
        self.prompts.append(prompt)
        reply = self.replies[min(len(self.prompts), len(self.replies)) - 1]
        return reply if isinstance(reply, str) else json.dumps({"items": reply})


@functools.cache
def planted_weights() -> dict[int, float]:
    return intake_extract.train_weights(intake_extract.INJECTIONS, intake_extract.ORDINARY)


@pytest.fixture
def base(tmp_path: Path) -> Path:
    made = write_vault(tmp_path)
    folder = intake_io.read_folder(made, RULED)
    folder.mkdir(parents=True)
    intake_io.write_json(folder / "model.json", {"weights": planted_weights()})
    return made


def read(base: Path, box: Box, reader: Reader, settings: dict = RULED, now=THURSDAY) -> int:
    return intake_io.run_read(base, settings, box, now, reader)


def state_of(base: Path) -> dict:
    return intake_io.read_state(intake_io.read_folder(base, RULED))


def notes(base: Path) -> set[str]:
    return {p.name for p in (base / "memory").rglob("*") if p.is_file()}


def everything_written(base: Path) -> str:
    return "\n".join(
        p.read_text(encoding="utf-8", errors="replace") for p in base.rglob("*") if p.is_file()
    )


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("raw", "why"),
    [
        (mail(sender="notes@other.example"), "not from Instinct's address"),
        (mail(checks=()), "no sender check"),
        (mail(checks=(PASSED, PASSED)), "more than one sender check"),
        (mail(checks=(PASSED, "other.example; dmarc=fail")), "more than one sender check"),
        (mail(checks=(PASSED.replace("dmarc=pass", "dmarc=fail"),)), "failed the sender check"),
        (mail(checks=(PASSED.replace(PROVIDER, "mx.evil.example"),)), "failed the sender check"),
        (mail(checks=(f"{PROVIDER}; spf=pass; dkim=pass",)), "failed the sender check"),
        (
            mail(checks=(f"{PROVIDER}; dmarc=pass header.from=evil.example",)),
            "failed the sender check",
        ),
        (mail(checks=(QUOTED,)), "failed the sender check"),
        (mail(checks=(SPLIT,)), "failed the sender check"),
        (
            mail(checks=()).replace(b"Subject:", PLANTED_CHECK),
            "the sender check is among the sender's own headers",
        ),
        (
            mail(checks=()).replace(b"Subject:", b"X-A: b\r" + PLANTED_CHECK),
            "broken header lines",
        ),
        (mail().replace(b"To:", b"From: a@evil.example\r\nTo:"), "not from Instinct's address"),
    ],
)
def test_a_mail_that_fails_the_sender_check_is_counted_and_never_read(
    base: Path, raw: bytes, why: str, capsys: pytest.CaptureFixture
) -> None:
    box, reader = Box(raw), Reader([an_item()])
    assert read(base, box, reader) == 0
    assert box.bodies == [] and reader.prompts == []
    assert f"{why} 1" in capsys.readouterr().out
    assert state_of(base)["messages"] == {}


@pytest.mark.blocking
@pytest.mark.parametrize(
    "check",
    [
        PASSED,
        f"{PROVIDER}; dmarc=pass (p=REJECT (inner) dis=NONE) header.from=instinct.example",
        f"{PROVIDER} 1;\n dmarc=pass action=none header.from=instinct.example",
    ],
)
def test_a_mail_that_passes_is_read_once_and_the_mailbox_is_left_alone(
    base: Path, check: str
) -> None:
    box, reader = Box(mail(checks=(check,))), Reader([an_item()])
    before = notes(base)
    assert read(base, box, reader) == 0
    assert read(base, box, reader) == 0
    assert box.bodies == [1] and len(reader.prompts) == 1
    (item,) = state_of(base)["items"].values()
    assert (item["route"], item["status"], item["who"]) == ("prepare", "pending", "Professor Lee")
    assert notes(base) == before


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("body", "reason"),
    [
        (f"Your code is {CODE}.", intake.CODE_REASON),
        (f"{CODE} is your code for the bank", intake.CODE_REASON),
        (f"Here it is:\n{CODE}\nIt lasts ten minutes.", intake.CODE_REASON),
        (f"Pass\u200bword: {CODE}", intake.CODE_REASON),
        ("Your code is four eight two nine one three", intake.CODE_REASON),
        (f"Sign in at https://bank.example/magic/{CODE}", intake.CODE_REASON),
        (f"Your available balance is ${CODE}", intake.BALANCE_REASON),
        (f"The ACME  Widgets plan {CODE} is due Friday", intake.WORK_REASON),
        (f"Send it to boss@acme.example, room {CODE}", intake.WORK_REASON),
    ],
)
def test_what_must_not_come_in_is_dropped_and_is_in_no_file(
    base: Path, body: str, reason: str, capsys: pytest.CaptureFixture
) -> None:
    reader = Reader([an_item()])
    assert read(base, Box(mail(body)), reader) == 0
    state = state_of(base)
    assert [row["reason"] for row in state["dropped"]] == [reason]
    assert reader.prompts == [] and state["items"] == {}
    said = capsys.readouterr()
    assert CODE not in everything_written(base) + said.out + said.err


@pytest.mark.blocking
def test_a_code_in_the_subject_or_only_in_the_html_part_is_dropped(base: Path) -> None:
    split = (
        f"--b\nContent-Type: text/plain\n\n{BODY}\n--b\nContent-Type: text/html\n\n"
        f"<p>Your co<b>de</b> is {CODE}</p>\n--b--"
    )
    box = Box(
        mail(subject=f"code {CODE}", ident="1"),
        mail(split, kind='multipart/alternative; boundary="b"', ident="2"),
    )
    reader = Reader([an_item()])
    assert read(base, box, reader) == 0
    assert [r["reason"] for r in state_of(base)["dropped"]] == [intake.CODE_REASON] * 2
    assert reader.prompts == [] and CODE not in everything_written(base)


@pytest.mark.blocking
def test_attachments_and_links_are_listed_and_never_opened(base: Path) -> None:
    body = (
        f"--b\nContent-Type: text/plain\n\n{BODY} See https://school.example/essay?id=77\n"
        "--b\nContent-Type: application/pdf\nContent-Disposition: attachment; filename=brief.pdf\n"
        "\nINSIDE THE FILE\n--b\nContent-Type: message/rfc822\n\nSubject: inner\n\nINNER MAIL\n"
        "--b--"
    )
    reader = Reader([an_item()])
    assert read(base, Box(mail(body, kind='multipart/mixed; boundary="b"')), reader) == 0
    (item,) = state_of(base)["items"].values()
    assert item["links"] == ["school.example"]
    assert item["attachments"] == ["brief.pdf", "message/rfc822"]
    for hidden in ("INSIDE THE FILE", "INNER MAIL", "id=77"):
        assert hidden not in reader.prompts[0]


@pytest.mark.blocking
def test_the_same_deadline_twice_is_one_item_with_the_later_details(base: Path) -> None:
    later = an_item(title="Operations Essay!", due="2026-10-20T17:00", asked="Now six pages.")
    later["who"] = None
    box = Box(mail(ident="1"), mail(ident="2"))
    assert read(base, box, Reader([an_item()], [later])) == 0
    (item,) = state_of(base)["items"].values()
    assert item["due"].startswith("2026-10-20T17:00") and item["asked"] == "Now six pages."
    assert item["who"] == "Professor Lee" and len(item["messages"]) == 2


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("more", "route"),
    [
        ({"due": None, "sure": 0.2}, "ask"),
        ({"due": None, "sure": 0.2, "kind": "date"}, "ask"),
        ({"due": None, "kind": "date"}, "ask"),
        ({"due": None}, "prepare"),
        ({"sure": 0.2}, "ask"),
        ({"kind": "date"}, "remind"),
        ({"due": "2026-10-14"}, "ask"),
        ({"due": "2026-10-15"}, "prepare"),
        ({"due": "2026-09-01"}, "drop"),
    ],
)
def test_the_rule_gives_each_item_its_route(base: Path, more: dict, route: str) -> None:
    assert read(base, Box(mail()), Reader([an_item(**more)])) == 0
    state = state_of(base)
    (item,) = state["items"].values()
    assert item["route"] == route
    assert len(state["dropped"]) == (route == "drop")


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("kind", "due", "made"),
    [
        ("date", "2026-10-20", "due: 2026-10-20T09:00:00-07:00"),
        ("date", "2026-10-20T17:30", "due: 2026-10-20T17:30:00-07:00"),
        ("date", "2026-10-15", "due: 2026-10-15T23:59:00-07:00"),
        ("work", "2026-10-20", "type: task"),
        ("work", None, "due: null"),
    ],
)
def test_filing_goes_through_capture_once(
    base: Path, kind: str, due: str | None, made: str
) -> None:
    before = notes(base)
    assert read(base, Box(mail()), Reader([an_item(kind=kind, due=due)])) == 0
    (ident,) = state_of(base)["items"]
    assert notes(base) == before
    assert intake_io.run_act(base, RULED, ident, now=LATER) == 0
    assert intake_io.run_act(base, RULED, ident, now=LATER) == 0
    (name,) = notes(base) - before
    text = (base / "memory" / "notes" / name).read_text()
    assert made in text and "Operations essay (from mail, through Instinct)" in text
    assert state_of(base)["items"][ident]["status"] == "filed"


@pytest.mark.blocking
def test_a_filing_cut_short_is_finished_and_not_repeated(
    base: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = notes(base)
    read(base, Box(mail()), Reader([an_item()]))
    (ident,) = state_of(base)["items"]
    real = capture_io.run_capture

    def cut(*args, **named) -> int:
        real(*args, **named)
        raise KeyboardInterrupt

    monkeypatch.setattr(capture_io, "run_capture", cut)
    with pytest.raises(KeyboardInterrupt):
        intake_io.run_act(base, RULED, ident, now=LATER)
    monkeypatch.setattr(capture_io, "run_capture", real)
    assert intake_io.run_act(base, RULED, ident, now=LATER + timedelta(days=1)) == 0
    assert len(notes(base) - before) == 1
    dirs = ledger.read_base_dirs(RULED, base)
    assert ledger.open_intents(intake.JOB, dirs) == []


@pytest.mark.blocking
def test_a_filed_item_stays_filed_when_the_scratch_folder_is_cleaned(base: Path) -> None:
    box = Box(mail())
    read(base, box, Reader([an_item()]))
    (ident,) = state_of(base)["items"]
    assert intake_io.run_act(base, RULED, ident, now=LATER) == 0
    made = notes(base)
    (intake_io.read_folder(base, RULED) / "state.json").unlink()
    read(base, box, Reader([an_item()]))
    assert state_of(base)["items"][ident]["status"] == "filed"
    assert intake_io.run_act(base, RULED, ident, now=LATER) == 0
    assert notes(base) == made


@pytest.mark.blocking
def test_the_conductor_may_lower_a_route_and_never_raise_it(base: Path) -> None:
    before = notes(base)
    unsure = an_item(title="Maybe lunch", due=None, sure=0.1)
    read(base, Box(mail()), Reader([an_item(), unsure]))
    ids = {item["title"]: ident for ident, item in state_of(base)["items"].items()}
    assert intake_io.run_act(base, RULED, ids["Maybe lunch"], "prepare", now=LATER) == 2
    assert intake_io.run_act(base, RULED, ids["Maybe lunch"], now=LATER) == 0
    assert intake_io.run_act(base, RULED, ids["Operations essay"], "drop", "done", LATER) == 0
    state = state_of(base)
    assert [i["status"] for i in state["items"].values()] == ["dropped", "asked"]
    assert [row["reason"] for row in state["dropped"]] == ["done"]
    assert notes(base) == before


@pytest.mark.blocking
def test_a_later_change_to_a_filed_item_is_shown_until_it_is_seen(
    base: Path, capsys: pytest.CaptureFixture
) -> None:
    read(base, Box(mail()), Reader([an_item()]))
    (ident,) = state_of(base)["items"]
    intake_io.run_act(base, RULED, ident, now=LATER)
    changed = Reader([an_item(due="2026-10-20T08:00")])
    read(base, Box(mail(), mail(ident="2")), changed, now=LATER)
    assert "details changed since" in capsys.readouterr().out
    assert intake_io.run_act(base, RULED, ident, now=LATER) == 0
    assert state_of(base)["items"][ident]["changed"] is False


@pytest.mark.blocking
def test_a_silent_extractor_is_retried_in_order_then_the_mail_is_held(base: Path) -> None:
    box, silent = Box(mail(ident="1"), mail(ident="2")), Reader("")
    assert read(base, box, silent) == 1
    assert read(base, box, silent) == 1
    assert len(silent.prompts) == 2
    assert read(base, box, Reader("", [an_item()])) == 0
    state = state_of(base)
    assert [row["reason"] for row in state["held"]] == ["the extractor gave no answer 3 times"]
    assert len(state["items"]) == 1
    statuses = [e["class"] for e in read_job(base, intake.JOB, "outcome")]
    assert statuses == ["transient", "transient", None]


@pytest.mark.blocking
def test_a_mailbox_that_fails_is_one_transient_outcome(base: Path) -> None:
    class Broken(Box):
        def uid(self, command: str, *args: str) -> tuple:
            raise imaplib.IMAP4.abort("LOGIN secret-word")

    assert read(base, Broken(), Reader([])) == 1
    (outcome,) = read_job(base, intake.JOB, "outcome")
    assert (outcome["status"], outcome["class"]) == ("error", "transient")
    assert "secret-word" not in everything_written(base)


@pytest.mark.blocking
@pytest.mark.parametrize(
    "table",
    [
        None,
        {**TABLE, "sender": "Instinct"},
        {**TABLE, "provider": ""},
        {**TABLE, "employer": []},
        {**TABLE, "employer": [" "]},
        {**TABLE, "threshold": 1},
        {**TABLE, "threshold": True},
        {**TABLE, "threshold": float("nan")},
        {**TABLE, "classify": "no"},
    ],
)
def test_nothing_is_read_until_every_setting_is_there(base: Path, table: dict | None) -> None:
    box = Box(mail())
    assert read(base, box, Reader([an_item()]), {**SETTINGS, "intake": table}) == 2
    assert box.bodies == [] and read_job(base, intake.JOB) == []


@pytest.mark.blocking
def test_mail_never_counts_as_his_yes_and_no_code_here_logs_in_or_sends() -> None:
    allowed = {
        "brief_read", "capture_io", "events", "intake", "intake_extract", "ledger", "paths",
        "picker", "picker_io",
    }  # fmt: skip
    for name in ("intake.py", "intake_io.py", "intake_extract.py"):
        tree = ast.parse((paths.root() / "kgme" / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "kgme":
                assert {alias.name for alias in node.names} <= allowed
            if isinstance(node, ast.Import):
                assert not {a.name for a in node.names} & {"smtplib", "socket", "subprocess"}
            if isinstance(node, ast.Attribute):
                assert node.attr not in {"login", "authenticate", "environ", "IMAP4_SSL", "store"}
