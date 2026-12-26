import sqlite3
from datetime import timedelta
from pathlib import Path

import pytest

from kgme import yes, yes_io
from tests import test_land as toy
from tests import test_yes as said

pytestmark = pytest.mark.blocking

home = said.home
HIM = "1000001"
OTHER = "1000002"
GROUP = "-1000003"
WORDS = "yes land it"
FULL = ("user_id", "chat_id", "chat_type")
DIRECT = {"user_id": HIM, "chat_id": HIM, "chat_type": "dm"}
KEYED = {"yes": {"telegram_user": HIM}}
MESSAGES = said.SCHEMA.split(";", 1)[1]


def send(
    home: Path,
    source: str = "telegram",
    columns: tuple[str, ...] = FULL,
    hours: float = 1,
    profile: str = "",
    **sender: object,
) -> None:
    db = sqlite3.connect(said.store(home, profile))
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'sessions'").fetchone():
        db.execute(f"CREATE TABLE sessions ({', '.join(('id INTEGER', 'source', *columns))})")
        db.executescript(MESSAGES)
    number = db.execute("SELECT count(*) FROM sessions").fetchone()[0] + 1
    row = (number, source, *(sender.get(name) for name in columns))
    db.execute(f"INSERT INTO sessions VALUES ({', '.join('?' * len(row))})", row)
    db.execute(
        "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, 'user', ?, ?)",
        (number, WORDS, (said.NOW - timedelta(hours=hours)).timestamp()),
    )
    db.commit()
    db.close()


def ask(home: Path, extra: dict) -> int:
    settings = {**toy.make_settings(home.parent), **extra}
    if not extra:
        settings.pop("yes", None)
    return yes_io.run_yes(home.parent, settings, "land", said.HANDOFF, WORDS, home, said.NOW)


def assert_refused(home: Path, capsys: pytest.CaptureFixture, extra: dict, why: str) -> None:
    assert ask(home, extra) == yes_io.REFUSED
    printed = "".join(capsys.readouterr())
    kept = said.recorded(home)
    assert yes.on_record(kept, "land", said.HANDOFF) is None
    assert why in printed and why in kept[-1]["summary"]
    assert len(printed.strip().splitlines()) == 1
    for private in (HIM, OTHER, GROUP, WORDS):
        assert private not in printed and private not in str(kept)


@pytest.mark.parametrize("extra", [{}, {"yes": {}}, {"yes": {"telegram_user": ""}}])
def test_without_the_key_no_telegram_message_counts(home: Path, capsys, extra: dict) -> None:
    send(home, **DIRECT)
    assert_refused(home, capsys, extra, yes.NO_USER)


@pytest.mark.parametrize(
    "value",
    [f" {HIM}", f"{HIM}\n", f"@{HIM}", f"-{HIM}", f"0{HIM}", "١٢٣", "him", True, 1000001.0,
     [HIM], {"id": HIM}, None],
)  # fmt: skip
def test_a_value_that_is_not_a_plain_id_is_no_key(home: Path, capsys, value: object) -> None:
    send(home, **{**DIRECT, "user_id": value if isinstance(value, str) else HIM})
    assert_refused(home, capsys, {"yes": {"telegram_user": value}}, yes.NO_USER)


def test_a_yes_table_that_is_not_a_table_is_no_key(home: Path, capsys) -> None:
    send(home, **DIRECT)
    assert_refused(home, capsys, {"yes": HIM}, yes.NO_USER)


@pytest.mark.parametrize("key", [HIM, int(HIM)])
@pytest.mark.parametrize("stored", [HIM, int(HIM)])
def test_his_own_id_in_a_direct_chat_counts(home: Path, capsys, key, stored) -> None:
    send(home, user_id=stored, chat_id=stored, chat_type="dm")
    assert ask(home, {"yes": {"telegram_user": key}}) == 0
    kept = said.recorded(home)
    assert yes.on_record(kept, "land", said.HANDOFF) is not None
    assert HIM not in str(kept) and HIM not in "".join(capsys.readouterr())


NOT_HIS = {
    "another-id": ({"user_id": OTHER, "chat_id": OTHER}, "NOT_HIM"),
    "his-id-in-another-chat": ({"chat_id": OTHER}, "NOT_HIM"),
    "another-id-in-his-chat": ({"user_id": OTHER}, "NOT_HIM"),
    "longer-id": ({"user_id": f"{HIM}0"}, "NOT_HIM"),
    "group": ({"chat_id": GROUP, "chat_type": "group"}, "NOT_DIRECT"),
    "channel": ({"chat_id": GROUP, "chat_type": "channel"}, "NOT_DIRECT"),
    "private-is-not-dm": ({"chat_type": "private"}, "NOT_DIRECT"),
    "capitals": ({"chat_type": "DM"}, "NOT_DIRECT"),
    "empty-sender": ({"user_id": ""}, "NO_SENDER"),
    "null-sender": ({"user_id": None}, "NO_SENDER"),
    "null-chat": ({"chat_id": None}, "NO_SENDER"),
    "null-chat-type": ({"chat_type": None}, "NO_SENDER"),
}


@pytest.mark.parametrize("case", sorted(NOT_HIS))
def test_a_telegram_message_with_any_doubt_is_not_his(home: Path, capsys, case: str) -> None:
    changed, why = NOT_HIS[case]
    send(home, **{**DIRECT, **changed})
    assert_refused(home, capsys, KEYED, getattr(yes, why))


@pytest.mark.parametrize("missing", [*FULL, "all"])
def test_an_old_database_gives_nothing_for_telegram(home: Path, capsys, missing: str) -> None:
    columns = tuple(name for name in FULL if missing not in (name, "all"))
    send(home, columns=columns, **DIRECT)
    assert_refused(home, capsys, KEYED, yes.NO_SENDER)
    assert "could not read" not in said.recorded(home)[-1]["summary"]


@pytest.mark.parametrize("source", ["local", "gui"])
@pytest.mark.parametrize("extra", [{}, KEYED])
@pytest.mark.parametrize("columns", [(), FULL])
def test_the_apps_count_as_before(home: Path, source: str, extra: dict, columns: tuple) -> None:
    send(home, source, columns)
    assert ask(home, extra) == 0


def test_a_newer_telegram_message_does_not_hide_one_from_the_app(home: Path) -> None:
    send(home, "gui", hours=2)
    send(home, hours=1, user_id=OTHER, chat_id=OTHER, chat_type="dm")
    assert ask(home, KEYED) == 0
    found = yes.on_record(said.recorded(home), "land", said.HANDOFF)
    assert found is not None and "message=default/1 at=" in found["summary"]


def test_a_caller_that_passes_no_id_gets_no_telegram_message(home: Path) -> None:
    send(home, **DIRECT)
    since = said.NOW - yes.WINDOW
    found, why = yes_io.read_answer(home, WORDS, since, said.NOW)
    assert found is None and yes.NO_USER in why


def test_no_message_carries_an_id_out_of_the_read(home: Path) -> None:
    send(home, **DIRECT)
    send(home, user_id=OTHER, chat_id=GROUP, chat_type="group")
    since = said.NOW - yes.WINDOW
    read = yes_io.read_messages("default", said.store(home), since, HIM)
    assert [bool(message.doubt) for message in read] == [False, True]
    for private in (HIM, OTHER, GROUP):
        assert private not in repr(read)


def test_an_error_does_not_print_the_id(home: Path, capsys) -> None:
    said.store(home).write_bytes(HIM.encode() * 500)
    send(home, profile="kgme", user_id=OTHER, chat_id=OTHER, chat_type="dm")
    assert_refused(home, capsys, KEYED, "could not read: default")
