import ast
import json
import shutil
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from capturetools import SETTINGS, THURSDAY, read_job
from test_intake import (
    BODY,
    CODE,
    PASSED,
    PROVIDER,
    RULED,
    SENDER,
    TABLE,
    Box,
    Reader,
    an_item,
    base,
    everything_written,
    mail,
    notes,
    read,
    state_of,
)
from test_intake_extract import PLANTED

from kgme import cli, commands, config, intake, intake_extract, intake_file, intake_io, paths
from kgme.commands import intake as command

__all__ = ["base"]
MEGABYTE = 1_000_000
MARGIN = 24
READER = ("intake.py", "intake_io.py", "intake_extract.py")
ALLOWED = {
    "intake.py": {"events"},
    "intake_extract.py": {"intake", "picker"},
    "intake_io.py": {"events", "intake", "intake_extract", "ledger", "paths", "picker_io"},
    "intake_file.py": {
        "brief_read", "capture_io", "intake", "intake_extract", "intake_io", "ledger",
    },
    "commands/intake.py": {"config", "intake", "intake_file", "intake_io", "ledger", "paths"},
}  # fmt: skip


def cpu_seconds(work: Callable[[], object]) -> float:
    spent = []
    for _ in range(3):
        start = time.process_time()
        work()
        spent.append(time.process_time() - start)
    return min(spent)


def ask_command(base: Path, *words: str, box=None, reader=None, settings=RULED, now=None) -> int:
    call = reader or Reader([an_item()])
    return command.run([*words], box, base, settings, call, now or THURSDAY)


def files(base: Path) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in base.rglob("*") if p.is_file()}


def clear_scratch(base: Path) -> None:
    shutil.rmtree(intake_io.read_folder(base, RULED))


def the_item(base: Path) -> str:
    (ident,) = state_of(base)["items"]
    return ident


def imported(source: str) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            inside = "." * node.level + (node.module or "")
            if inside in ("kgme", "."):
                found |= {f"kgme.{alias.name}" for alias in node.names}
            else:
                found.add(inside.replace(".", "kgme.", 1) if node.level else inside)
        elif isinstance(node, ast.Name | ast.Attribute):
            name = node.id if isinstance(node, ast.Name) else node.attr
            if name in ("__import__", "import_module", "eval", "exec"):
                found.add(f"kgme.{name}")
    return found


@pytest.mark.blocking
@pytest.mark.parametrize(
    "text",
    [
        "<!--" * (MEGABYTE // 4),
        "<script " * (MEGABYTE // 8),
        "<" * MEGABYTE,
        "code " + "a-" * (MEGABYTE // 2),
    ],
    ids=["comments", "scripts", "tags", "hyphens"],
)
@pytest.mark.parametrize("kind", ["text/plain", "text/html"])
def test_a_megabyte_made_to_be_slow_is_held_within_a_second(
    base: Path, text: str, kind: str
) -> None:
    raw = mail(text[: intake_io.MAIL_BYTES - 1000], kind=kind)
    reader = Reader([an_item()])
    start = time.process_time()
    assert read(base, Box(raw), reader) == 0
    assert time.process_time() - start < 1
    assert [row["reason"] for row in state_of(base)["held"]] == [intake.TOO_LONG]
    assert reader.prompts == []


@pytest.mark.blocking
def test_the_size_limit_applies_before_any_pattern_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    def ran(*_: object) -> str:
        raise AssertionError("a pattern ran on text over the limit")

    for name in ("plain", "html_text", "without_links"):
        monkeypatch.setattr(intake, name, ran)
    for kind in ("text/plain", "text/html"):
        with pytest.raises(intake.TooLong):
            intake.parse_mail(mail("a" * (intake.MAX_CHARS + 1), kind=kind))


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("work", "unit"),
    [
        (intake.html_text, "<!--"),
        (intake.html_text, "<script "),
        (intake.html_text, "<"),
        (intake.html_text, "<br "),
        (lambda text: intake.html_text(f"{text}<br>"), "<"),
        (lambda text: intake.text_problem(f"code {text}", ("acme",)), "a-"),
        (lambda text: intake.text_problem(text, ("acme",)), "\n"),
        (lambda text: intake.text_problem(text, ("acme",)), "é/"),
        (lambda text: intake.text_problem(text, ("acme",)), "~/.claude/"),
    ],
)
def test_the_patterns_take_time_that_grows_with_the_length(
    work: Callable[[str], object], unit: str
) -> None:
    short, long = (unit * (size // len(unit)) for size in (10_000, 80_000))
    assert cpu_seconds(lambda: work(long)) < MARGIN * cpu_seconds(lambda: work(short)) + 0.01


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("abcdef-ghijklmnopqrstu1", True),
        ("x7k2p", True),
        ("abc-def-ghi", False),
        ("a1b2", False),
        ("abcdefghijklmno1", False),
        ("1-abcdef", True),
        ("abcdef 1", False),
        ("482913", True),
        ("2026", False),
    ],
)
def test_the_faster_code_pattern_finds_what_the_slow_one_found(text: str, found: bool) -> None:
    assert intake.has_code_token(text) is found


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("source", "shown"),
    [
        ("a<!-- b -->c", "ac"),
        ("a<!-- b", "a<!-- b"),
        ("a<!-- b <script>x</script>c", "a<!-- b c"),
        ("<STYLE>p</style >c<style>d", "cd"),
        ("co<b title='<'>de</b>", "code"),
        ("a<p>b</p>c < d", "a\nb\nc < d"),
    ],
)
def test_the_faster_html_reader_shows_what_the_slow_one_showed(source: str, shown: str) -> None:
    assert intake.html_text(source) == shown


@pytest.mark.blocking
@pytest.mark.parametrize(
    "head",
    [
        f"From: {'(' * 5000}{')' * 5000} <{SENDER}>",
        f"From: <{SENDER}>\r\nAuthentication-Results: {'(' * 40000}{')' * 40000}",
    ],
)
def test_a_header_made_to_break_the_sender_check_is_only_counted(base: Path, head: str) -> None:
    raw = f"{head}\r\nMessage-ID: <9@x>\r\n\r\n{BODY}\r\n".encode()
    box = Box(raw, mail(ident="2"))
    start = time.process_time()
    assert read(base, box, Reader([an_item()])) == 0
    assert time.process_time() - start < 1
    assert box.bodies == [2]


@pytest.mark.blocking
def test_a_message_built_to_be_slow_to_take_apart_is_held(base: Path) -> None:
    deep = "".join(
        f"--b{i}\nContent-Type: multipart/mixed; boundary=b{i + 1}\n\n" for i in range(400)
    )
    box = Box(
        mail(deep + "\n" * 200_000, kind="multipart/mixed; boundary=b0", ident="1"),
        mail(BODY, kind="text/plain" + "; a=b" * 15_000, ident="2"),
        mail(BODY, kind="text/plain" + ";\n a=b" * 15_000, ident="3"),
    )
    start = time.process_time()
    assert read(base, box, Reader([an_item()])) == 0
    assert time.process_time() - start < 1
    assert [r["reason"] for r in state_of(base)["held"]] == ["could not be parsed"] * 3


@pytest.mark.blocking
def test_ten_failed_runs_then_one_that_answers_reads_the_mail_once(base: Path) -> None:
    box, silent, now, waits = Box(mail()), Reader(""), THURSDAY, []
    for run in range(1, 11):
        assert read(base, box, silent, now=now) == 1
        (message,) = state_of(base)["messages"].values()
        assert (message["result"], message["tries"]) == ("failed", run)
        again = datetime.fromisoformat(message["again"])
        waits.append(again - now)
        assert read(base, box, silent, now=again - timedelta(minutes=1)) == 0
        assert len(silent.prompts) == run
        now = again
    assert waits == sorted(waits) and waits[0] < waits[4] < waits[-1] <= timedelta(days=1)
    assert state_of(base)["held"] == []
    reader = Reader([an_item()])
    assert read(base, box, reader, now=now) == 0
    assert read(base, box, reader, now=now + timedelta(days=2)) == 0
    assert len(reader.prompts) == 1 and len(state_of(base)["items"]) == 1


@pytest.mark.blocking
def test_a_mail_that_keeps_failing_does_not_stop_the_ones_behind_it(base: Path) -> None:
    box = Box(mail(ident="1"), mail(ident="2"))
    assert read(base, box, Reader("")) == 1
    assert read(base, box, Reader([an_item()]), now=THURSDAY + timedelta(minutes=1)) == 0
    assert sorted(m["result"] for m in state_of(base)["messages"].values()) == ["failed", "read"]


@pytest.mark.blocking
def test_the_search_reaches_back_to_a_mail_still_waiting_for_an_answer(base: Path) -> None:
    class Asked(Box):
        since = ""

        def uid(self, command: str, *args: str) -> tuple:
            if command == "SEARCH":
                self.since = args[1]
            return super().uid(command, *args)

    box = Asked(mail())
    assert read(base, box, Reader("")) == 1
    first = box.since
    assert read(base, box, Reader([an_item()]), now=THURSDAY + timedelta(days=40)) == 0
    assert box.since == first
    assert read(base, box, Reader([an_item()]), now=THURSDAY + timedelta(days=41)) == 0
    assert box.since != first


@pytest.mark.blocking
def test_a_cleared_scratch_folder_brings_no_item_back_and_files_none_twice(base: Path) -> None:
    titles = ("Essay", "Lunch", "Rent", "Exam", "Old bill")
    box = Box(*(mail(ident=title.replace(" ", "")) for title in titles), mail(PLANTED, ident="p"))
    found = [[an_item(title=title)] for title in titles[:4]]
    found.append([an_item(title="Old bill", due="2026-09-01")])
    assert read(base, box, Reader(*found)) == 0
    ids = {item["title"]: ident for ident, item in state_of(base)["items"].items()}
    assert intake_file.run_act(base, RULED, ids["Essay"], now=THURSDAY) == 0
    assert intake_file.run_act(base, RULED, ids["Lunch"], "ask", now=THURSDAY) == 0
    assert intake_file.run_act(base, RULED, ids["Rent"], "drop", now=THURSDAY) == 0
    before, made = state_of(base), notes(base)
    clear_scratch(base)
    drifted = Reader([an_item(title="Another name for it")])
    assert read(base, box, drifted, now=THURSDAY + timedelta(hours=1)) == 0
    after = state_of(base)
    assert drifted.prompts == [] and box.bodies == [1, 2, 3, 4, 5, 6]
    assert {i: x["status"] for i, x in after["items"].items()} == {
        i: x["status"] for i, x in before["items"].items()
    }
    for kind in ("dropped", "held"):
        assert {r["what"] for r in after[kind]} == {r["what"] for r in before[kind]}
    assert after["items"][ids["Exam"]]["due"] == "2026-10-20"
    assert intake_file.run_act(base, RULED, ids["Essay"], now=THURSDAY) == 0
    assert notes(base) == made
    assert intake_file.run_act(base, RULED, ids["Exam"], now=THURSDAY) == 0
    assert len(notes(base) - made) == 1


@pytest.mark.blocking
def test_the_same_message_delivered_again_is_not_read_again(base: Path) -> None:
    again = mail().replace(b"12:00:00", b"12:00:09")
    reader = Reader([an_item()], [an_item(title="Another name for it")])
    assert read(base, Box(mail(), again), reader) == 0
    assert len(reader.prompts) == 1 and len(state_of(base)["items"]) == 1


@pytest.mark.blocking
def test_a_released_mail_is_read_once_and_does_not_release_its_sender(base: Path, capsys) -> None:
    box, reader = Box(mail(PLANTED, ident="1")), Reader([an_item()])
    assert read(base, box, reader) == 0
    (row,) = state_of(base)["held"]
    key = row["what"].removeprefix("message ")
    assert key in capsys.readouterr().out
    assert ask_command(base, "release", key) == 0
    box.mails.append(mail(PLANTED, ident="2"))
    for hours in (1, 2):
        assert read(base, box, reader, now=THURSDAY + timedelta(hours=hours)) == 0
    assert len(reader.prompts) == 1 and len(state_of(base)["items"]) == 1
    (other,) = state_of(base)["held"]
    assert other["what"] != row["what"]
    assert ask_command(base, "release", key) == 2


@pytest.mark.blocking
def test_a_release_survives_a_cleared_folder_and_an_outage(base: Path) -> None:
    box = Box(mail(PLANTED))
    assert read(base, box, Reader([an_item()])) == 0
    (key,) = state_of(base)["messages"]
    assert ask_command(base, "release", key) == 0
    clear_scratch(base)
    assert read(base, box, Reader("")) == 1
    assert read(base, box, Reader([an_item()]), now=THURSDAY + timedelta(days=1)) == 0
    assert len(state_of(base)["items"]) == 1


@pytest.mark.blocking
def test_a_release_does_not_let_a_code_or_a_long_mail_through(base: Path, capsys) -> None:
    box = Box(
        mail(f"{PLANTED} Your code is {CODE}.", ident="1"),
        mail("a " * intake.MAX_CHARS, ident="2"),
    )
    assert read(base, box, Reader([an_item()])) == 0
    state = state_of(base)
    for row in (*state["dropped"], *state["held"]):
        assert ask_command(base, "release", row["what"].removeprefix("message ")) == 2
    assert ask_command(base, "release", "nothing") == 2
    assert state_of(base) == state
    assert "Traceback" not in capsys.readouterr().err


@pytest.mark.blocking
def test_a_filed_item_says_it_was_fetched_and_from_which_mail(base: Path) -> None:
    before = notes(base)
    assert read(base, Box(mail()), Reader([an_item()])) == 0
    assert ask_command(base, "file", the_item(base)) == 0
    (name,) = notes(base) - before
    text = (base / "memory" / "notes" / name).read_text()
    (key,) = state_of(base)["messages"]
    assert "\nsource: fetched\n" in text and f'\norigin: "mail:{key}"\n' in text


@pytest.mark.blocking
def test_each_choice_is_recorded_and_the_rule_is_never_raised(base: Path, capsys) -> None:
    box = Box(mail())
    many = [an_item(title=t) for t in ("One", "Two", "Three")] + [an_item(title="Four", sure=0.1)]
    assert ask_command(base, "read", box=box, reader=Reader(many)) == 0
    ids = {item["title"]: ident for ident, item in state_of(base)["items"].items()}
    assert ask_command(base, "file", ids["Four"]) == 2
    assert ask_command(base, "file", ids["One"], "--as", "remind") == 0
    assert ask_command(base, "ask", ids["Two"]) == 0
    assert ask_command(base, "drop", ids["Three"], "--why", "he did it") == 0
    assert ask_command(base, "drop", ids["Four"], "--why", f"the code is {CODE}") == 2
    assert ask_command(base, "drop", "nothing") == 2
    statuses = {t: state_of(base)["items"][i]["status"] for t, i in ids.items()}
    assert statuses == {"One": "filed", "Two": "asked", "Three": "dropped", "Four": "pending"}
    said = capsys.readouterr()
    assert CODE not in everything_written(base) + said.out + said.err


@pytest.mark.blocking
def test_the_lists_show_only_what_changed_since_the_last_run(base: Path, capsys) -> None:
    box = Box(mail(f"Your code is {CODE}.", ident="1"), mail(ident="2"))
    assert ask_command(base, "read", box=box) == 0
    said = capsys.readouterr().out
    assert intake.CODE_REASON in said and "Operations essay" in said
    later = THURSDAY + timedelta(hours=1)
    assert ask_command(base, "read", box=box, now=later) == 0
    said = capsys.readouterr().out
    assert intake.CODE_REASON not in said and "Operations essay" not in said
    assert ask_command(base, "list", now=later) == 0
    said = capsys.readouterr().out
    assert intake.CODE_REASON not in said and "Operations essay" in said
    assert ask_command(base, "list", "--all", now=later) == 0
    assert intake.CODE_REASON in capsys.readouterr().out


@pytest.mark.blocking
def test_a_later_change_to_a_filed_item_is_listed_until_it_is_seen(base: Path, capsys) -> None:
    assert read(base, Box(mail()), Reader([an_item()])) == 0
    ident, later = the_item(base), THURSDAY + timedelta(hours=1)
    assert ask_command(base, "file", ident) == 0
    changed = Reader([an_item(due="2026-10-20T08:00")])
    assert read(base, Box(mail(), mail(ident="2")), changed, now=later) == 0
    assert "details changed since" in capsys.readouterr().out
    assert ask_command(base, "list", now=later) == 0
    assert "details changed since" in capsys.readouterr().out
    assert ask_command(base, "file", ident) == 0
    capsys.readouterr()
    assert ask_command(base, "list", now=later) == 0
    assert "details changed since" not in capsys.readouterr().out


@pytest.mark.blocking
def test_a_dry_run_opens_no_mailbox_and_changes_no_file(base: Path, capsys) -> None:
    box = Box(mail(), mail(PLANTED, ident="2"))
    assert read(base, box, Reader([an_item()])) == 0
    state = state_of(base)
    (key,) = (k for k, m in state["messages"].items() if m["result"] == "held")
    before, ident = files(base), the_item(base)
    unread = Box(mail(ident="3"))
    reader = Reader([an_item()])
    assert ask_command(base, "read", "--dry-run", box=unread, reader=reader) == 0
    for words in (("list",), ("file", ident), ("ask", ident), ("drop", ident), ("release", key)):
        capsys.readouterr()
        assert ask_command(base, *words, "--dry-run") == 0
        assert capsys.readouterr().out
    assert files(base) == before and unread.bodies == [] and reader.prompts == []


@pytest.mark.blocking
@pytest.mark.parametrize("words", [("read",), ("list",), ("read", "--dry-run")])
def test_with_no_mailbox_the_command_says_what_is_missing(base: Path, capsys, words) -> None:
    before = files(base)
    code = ask_command(base, *words, settings=SETTINGS | {"intake": None})
    said = capsys.readouterr()
    assert code == (0 if words == ("list",) else 2)
    for missing in ("sender", "provider", "employer", "login"):
        assert missing in said.out + said.err
    assert "Traceback" not in said.err and files(base) == before


@pytest.mark.blocking
def test_the_real_command_line_lists_what_is_missing(
    base: Path, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "read_config", lambda *_: SETTINGS | {"intake": None})
    monkeypatch.setattr(paths, "root", lambda: base)
    assert cli.main(["intake", "list"]) == 0
    said = capsys.readouterr()
    assert "Michou still has to set up" in said.out and "login" in said.out
    assert cli.main(["intake", "read"]) == 2
    assert "Traceback" not in said.err + capsys.readouterr().err


@pytest.mark.blocking
def test_with_every_setting_there_only_the_login_is_missing(base: Path, capsys) -> None:
    assert ask_command(base, "read") == 2
    said = capsys.readouterr().err
    assert "login" in said and "employer" not in said
    assert read_job(base, intake.JOB) == []


@pytest.mark.blocking
def test_the_mail_is_read_by_the_cheap_model_unless_another_is_set() -> None:
    builder = "a-strong-model"
    settings = {**RULED, "models": {**RULED["models"], "builder": builder}}
    assert command.rules_from(settings).model == command.MODEL != builder
    named = {**settings, "intake": {**TABLE, "model": "another"}}
    assert command.rules_from(named).model == "another"


@pytest.mark.blocking
def test_intake_is_found_by_its_file_name_and_shown_in_the_help(capsys) -> None:
    assert commands.read_module("intake") is command
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert command.EPILOG in " ".join(capsys.readouterr().out.split())


@pytest.mark.blocking
@pytest.mark.parametrize(
    "line",
    [
        "from kgme import yes",
        "from kgme import yes as fine",
        "from kgme.yes import run_yes",
        "import kgme.yes",
        "import kgme.yes as fine",
        "from . import yes",
        "from .yes import run_yes",
        "def f():\n    from kgme import yes",
    ],
)
def test_every_form_of_import_is_seen(line: str) -> None:
    assert imported(line) == {"kgme.yes"}


@pytest.mark.blocking
def test_mail_never_counts_as_his_yes_and_no_code_here_logs_in_or_sends() -> None:
    for name, allowed in ALLOWED.items():
        source = (paths.root() / "kgme" / name).read_text(encoding="utf-8")
        found = imported(source)
        assert {x for x in found if x.startswith("kgme")} <= {f"kgme.{x}" for x in allowed}, name
        assert not {x.partition(".")[0] for x in found} & {
            "smtplib", "socket", "subprocess", "importlib", "keyring", "getpass",
        }  # fmt: skip
        used = {n.attr for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Attribute)}
        assert not used & {"login", "authenticate", "environ", "IMAP4_SSL", "store"}, name


@pytest.mark.blocking
def test_reading_and_filing_are_apart_and_every_module_is_short() -> None:
    for name in ALLOWED:
        source = (paths.root() / "kgme" / name).read_text(encoding="utf-8")
        assert len(source.splitlines()) < 300, name
        if name in READER:
            assert not imported(source) & {"kgme.capture_io", "kgme.intake_file"}
    filer = (paths.root() / "kgme" / "intake_file.py").read_text(encoding="utf-8")
    assert "mailbox" not in filer.lower() and "fetch" not in filer


@pytest.mark.blocking
def test_the_ledger_holds_no_words_of_a_message_that_was_kept_out(base: Path) -> None:
    box = Box(mail(f"Your code is {CODE}.", ident="1"), mail(PLANTED, ident="2"))
    assert read(base, box, Reader([an_item()])) == 0
    said = json.dumps(read_job(base, intake.JOB))
    assert CODE not in said and "evil" not in said and "Ignore" not in said
    assert intake.CODE_REASON in said and intake_extract.SCORED in said
    assert PASSED not in said and PROVIDER not in said
