import copy

import pytest

from kgme import intake, intake_extract, intake_file

LIMIT = 2_000
REFUSED = "a message of a shape that is slow to take apart"
AT = "2026-10-15T12:00:00-07:00"
LATER = "2026-10-16T12:00:00-07:00"
DAY = "2026-10-20"
MINUTE = "2026-10-20T17:00-07:00"
GOOD = f"prepare work {DAY} m1 Operations essay"
ONE = "skipped: 1 ledger row that does not parse"
TWO = "skipped: 2 ledger rows that do not parse"
FOLDED = "Subject: Due" + "\r\n soon" * 500
FOLDED_BY_TAB = "Subject: Due" + "\r\n\tsoon" * 500
BAD_NOTES = {
    "four parts": f"ask work {DAY} m2",
    "one part": "ask",
    "no text": "",
    "unknown route": f"send work {DAY} m2 Bad row",
    "status in place of the route": f"filed work {DAY} m2 Bad row",
    "due is a word": "ask work Friday m2 Bad row",
    "due is a day that does not exist": "ask work 2026-02-30 m2 Bad row",
    "due is an hour that does not exist": "ask work 2026-10-20T25:00-07:00 m2 Bad row",
    "due is empty": "ask work  m2 Bad row",
    "dropped item with a bad due": "drop work Friday m2 Bad row",
}
BAD_TIMES = {
    "no offset": "2026-10-20T17:00",
    "no offset, with seconds": "2026-10-20T17:00:00",
    "small t": "2026-10-20t17:00-07:00",
    "underscore in place of the T": "2026-10-20_17:00-07:00",
}
BAD_CHOICES = {
    "one word": "intake",
    "no text": "",
    "unknown route": "intake send i1",
    "status in place of the route": "intake filed i1",
}
bad_notes = pytest.mark.parametrize("summary", BAD_NOTES.values(), ids=BAD_NOTES.keys())
bad_times = pytest.mark.parametrize("due", BAD_TIMES.values(), ids=BAD_TIMES.keys())
bad_choices = pytest.mark.parametrize("summary", BAD_CHOICES.values(), ids=BAD_CHOICES.keys())


def subject_of(size: int, name: str = "Subject") -> str:
    return f"{name}: ".ljust(size, "x")


def raw_mail(subject: str = "Subject: Due soon", body: str = "Five pages.", end="\r\n") -> bytes:
    head = f"From: notes@instinct.example\r\n{subject}\r\nMIME-Version: 1.0"
    text = f"{head}\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{body}\r\n"
    return text.replace("\r\n", end).encode()


def refusal(read, raw: bytes) -> tuple[type, str] | None:
    try:
        read(raw)
    except ValueError as error:
        return type(error), str(error)
    return None


def survived(call, *args):
    try:
        return call(*args)
    except (ValueError, LookupError) as error:
        why = f"{type(error).__name__}: {error}"
    pytest.fail(f"{call.__name__} stopped on a bad row or a missing key: {why}", pytrace=False)


def an_event(kind: str, key: str, summary: str, ident: str, **more) -> dict:
    empty = {"ref": None, "status": None, "ts": AT, "job": "intake"}
    return {**empty, "id": ident, "kind": kind, "key": key, "summary": summary, **more}


def item_row(ident: str, summary: str) -> dict:
    return an_event("note", f"intake:item:{ident}", summary, f"note-{ident}")


def done_rows(key: str, summary: str, ident: str = "c1") -> list[dict]:
    intent = an_event("intent", key, summary, ident, ts=LATER)
    return [intent, an_event("outcome", key, "done", f"{ident}-end", ref=ident, status="ok")]


def choice_rows(ident: str, summary: str) -> list[dict]:
    return done_rows(f"intake:tell:{ident}", summary, f"choice-{ident}")


def empty_state(**more) -> dict:
    return {"messages": {}, "items": {}, "dropped": [], "held": [], "last_run": "", **more}


def state_with(*idents: str) -> dict:
    items = {ident: intake_extract.item_from_note(GOOD, AT) for ident in idents}
    return empty_state(items=items)


def skipped_lines(state: dict, **more) -> list[str]:
    return [line for line in intake_file.list_lines(state, **more) if line.startswith("skipped")]


@pytest.mark.blocking
def test_the_subject_limit_is_the_constant_max_subject() -> None:
    found = getattr(intake, "MAX_SUBJECT", None)
    assert found == LIMIT, "kgme/intake.py needs the constant MAX_SUBJECT = 2_000"


@pytest.mark.blocking
@pytest.mark.parametrize(
    "subject",
    [
        subject_of(LIMIT + 1),
        subject_of(LIMIT + 1, "SUBJECT"),
        FOLDED,
        FOLDED_BY_TAB,
        f"Subject: Due soon\r\n{subject_of(LIMIT + 1)}",
        f"{subject_of(LIMIT + 1)}\r\nSubject: Due soon",
    ],
    ids=["one line", "capitals", "folded", "folded by tab", "second of two", "first of two"],
)
def test_a_subject_line_over_the_limit_is_refused_with_the_same_error(subject: str) -> None:
    for read in (intake.check_shape, intake.parse_mail):
        for end in ("\r\n", "\n"):
            found = refusal(read, raw_mail(subject, end=end))
            assert found is not None, "a subject line over 2000 characters was read, not refused"
            assert found == (ValueError, REFUSED), "use the same ValueError and text as today"


@pytest.mark.blocking
def test_a_subject_line_of_exactly_the_limit_is_read_whole() -> None:
    raw = raw_mail(subject_of(LIMIT))
    assert refusal(intake.check_shape, raw) is None, "exactly 2000 characters is not over"
    assert intake.parse_mail(raw).subject == "x" * (LIMIT - len("Subject: "))


@pytest.mark.blocking
def test_a_folded_subject_under_the_limit_is_read() -> None:
    raw = raw_mail("Subject: Due" + "\r\n soon" * 100)
    assert refusal(intake.check_shape, raw) is None, "a folded subject under the limit was refused"
    assert intake.parse_mail(raw).subject == "Due" + " soon" * 100


@pytest.mark.blocking
@pytest.mark.parametrize("end", ["\r\n", "\n"], ids=["crlf", "lf"])
@pytest.mark.parametrize(
    "before",
    ["", "Hello,\r\n", "Hello,\r\n\r\n", " An indented first line\r\n", "\tA tab first\r\n"],
    ids=["first line", "second line", "after a blank line", "after an indent", "after a tab"],
)
def test_a_long_body_line_that_starts_with_subject_is_read(before: str, end: str) -> None:
    line = subject_of(LIMIT + 1000, "subject")
    raw = raw_mail(body=f"{before}{line}", end=end)
    assert refusal(intake.check_shape, raw) is None, (
        "the subject limit is for the head only: cut the message at its first blank line "
        "before the folded lines are joined"
    )
    assert line in intake.parse_mail(raw).text


@pytest.mark.blocking
@pytest.mark.parametrize("name", ["References", "Subject-Note", "X-Subject"])
def test_a_long_header_of_another_name_is_still_read(name: str) -> None:
    raw = raw_mail(f"Subject: Due soon\r\n{subject_of(LIMIT + 1000, name)}")
    assert refusal(intake.check_shape, raw) is None, f"only subject: is limited, not {name}:"


@pytest.mark.blocking
def test_a_long_content_line_in_the_body_is_still_refused() -> None:
    raw = raw_mail(body=subject_of(intake.MAX_PART_HEADER + 1, "Content-Type"))
    assert refusal(intake.check_shape, raw) == (ValueError, REFUSED), (
        "the content- limit covers the whole message, not only the head"
    )


@pytest.mark.blocking
@bad_notes
def test_item_from_note_raises_value_error_on_a_bad_summary(summary: str) -> None:
    found = refusal(lambda text: intake_extract.item_from_note(text, AT), summary)
    assert found is not None, f"item_from_note accepted the bad summary {summary!r}"


@pytest.mark.blocking
@pytest.mark.parametrize("due", ["-", DAY, MINUTE])
@pytest.mark.parametrize("route", ["drop", "ask", "remind", "prepare"])
def test_item_from_note_reads_every_route_and_kind_of_due(route: str, due: str) -> None:
    item = intake_extract.item_from_note(f"{route} work {due} m1 Operations essay, part 2", AT)
    assert (item["route"], item["title"]) == (route, "Operations essay, part 2")
    assert item["due"] == (None if due == "-" else due), "the due text is kept as it was written"
    assert item["status"] == ("dropped" if route == "drop" else "pending")


@pytest.mark.blocking
@bad_notes
def test_restore_skips_and_counts_a_bad_item_note_and_restores_the_good_ones(summary: str) -> None:
    rows = [item_row("i1", GOOD), item_row("i2", summary), item_row("i3", GOOD)]
    state = survived(intake_file.restore, empty_state(), rows)
    assert list(state["items"]) == ["i1", "i3"], "only the bad row is left out"
    assert state["items"]["i3"] == intake_extract.item_from_note(GOOD, AT)
    assert state["dropped"] == [], "a skipped row is not listed as dropped"
    assert state.get("skipped") == 1, "restore puts the count of bad rows in state['skipped']"


@pytest.mark.blocking
@bad_times
def test_item_from_note_raises_value_error_on_a_time_with_no_t_or_no_offset(due: str) -> None:
    found = refusal(lambda text: intake_extract.item_from_note(text, AT), f"ask work {due} m2 Bad")
    assert found is not None, (
        f"item_from_note accepted the due {due!r}: a due time needs a capital T and an offset "
        "such as -07:00, and datetime.fromisoformat alone does not check either"
    )


@pytest.mark.blocking
@bad_times
def test_restore_skips_and_counts_a_note_whose_time_has_no_t_or_no_offset(due: str) -> None:
    rows = [item_row("i1", GOOD), item_row("i2", f"ask work {due} m2 Bad"), item_row("i3", GOOD)]
    state = survived(intake_file.restore, empty_state(), rows)
    assert list(state["items"]) == ["i1", "i3"], f"the row with the due {due!r} must be left out"
    assert state.get("skipped") == 1, "restore puts the count of bad rows in state['skipped']"


@pytest.mark.blocking
@pytest.mark.parametrize("due", ["2026-10-20T17:00+00:00", "2026-10-20T17:00Z"])
def test_item_from_note_reads_a_time_whose_offset_is_zero(due: str) -> None:
    item = survived(intake_extract.item_from_note, f"ask work {due} m1 Essay", AT)
    assert item["due"] == due, "an offset of zero is an offset; compare utcoffset() with None"


@pytest.mark.blocking
@bad_notes
def test_a_bad_item_note_is_not_counted_when_its_item_is_already_there(summary: str) -> None:
    state = state_with("i1")
    before = copy.deepcopy(state["items"])
    survived(intake_file.restore, state, [item_row("i1", summary)])
    assert state["items"] == before, "a note never changes an item that is already in the state"
    assert state.get("skipped", 0) == 0, (
        "first check whether the item is already in the state, and only then parse its note"
    )


@pytest.mark.blocking
def test_restore_notes_returns_how_many_it_skipped() -> None:
    rows = [item_row("i1", GOOD), item_row("i2", "ask"), item_row("i3", "send work - m3 Bad")]
    notes = {row["key"]: row for row in rows}
    found = survived(intake_file.restore_notes, empty_state(), notes)
    assert found == 2, "two of the three notes are bad"
    alone = intake_file.restore_notes(empty_state(), {rows[0]["key"]: rows[0]})
    assert alone == 0, "return 0, not None, when every note parses"


@pytest.mark.blocking
def test_a_message_note_is_restored_and_never_counted_as_skipped() -> None:
    rows = [
        an_event("note", "intake:mail:m1", "read", "n1"),
        an_event("note", "intake:mail:m2", "dropped: holds employer material", "n2"),
    ]
    state = intake_file.restore(empty_state(), rows)
    assert {key: row["result"] for key, row in state["messages"].items()} == {
        "m1": "read",
        "m2": "dropped",
    }
    assert state.get("skipped") == 0, "only item notes have five parts, message notes do not"


@pytest.mark.blocking
@bad_choices
def test_restore_skips_and_counts_a_bad_choice_and_leaves_the_item_as_it_was(summary: str) -> None:
    state = state_with("i1", "i2")
    state["items"]["i1"]["filing"] = {"route": "prepare"}
    before = copy.deepcopy(state["items"]["i1"])
    rows = [*choice_rows("i1", summary), *choice_rows("i2", "intake ask i2")]
    survived(intake_file.restore, state, rows)
    assert state["items"]["i1"] == before, "a bad choice changes nothing in its item"
    assert state["items"]["i1"]["status"] == "pending"
    assert state["items"]["i2"]["status"] == "asked", "the good choice after it is still applied"
    assert state["dropped"] == [], "a skipped choice is not listed as dropped"
    assert state.get("skipped") == 1, "restore puts the count of bad rows in state['skipped']"


@pytest.mark.blocking
@bad_choices
@pytest.mark.parametrize("status", ["unknown", "asked", "filed", "dropped"])
def test_a_bad_choice_is_not_counted_when_its_item_does_not_wait(status: str, summary: str) -> None:
    state = state_with("i2") if status == "unknown" else state_with("i1", "i2")
    if status != "unknown":
        state["items"]["i1"]["status"] = status
    before = copy.deepcopy(state["items"])
    survived(intake_file.restore, state, choice_rows("i1", summary))
    assert state["items"] == before, "a choice changes only an item that is pending"
    assert state.get("skipped", 0) == 0, (
        "first check that the item is known and pending, and only then parse the choice"
    )


@pytest.mark.blocking
@bad_choices
def test_a_bad_choice_after_a_good_one_for_the_same_item_is_not_counted(summary: str) -> None:
    rows = [*choice_rows("i1", "intake ask i1"), *done_rows("intake:tell:i1", summary, "c2")]
    state = survived(intake_file.restore, state_with("i1"), rows)
    assert state["items"]["i1"]["status"] == "asked", "the good choice stays applied"
    assert state.get("skipped", 0) == 0, "the good choice came first, so the item is not pending"


@pytest.mark.blocking
def test_restore_choices_returns_how_many_it_skipped() -> None:
    bad = [choice_rows("i1", "intake")[0], choice_rows("i2", "intake send i2")[0]]
    good = choice_rows("i3", "intake ask i3")[0]
    found = survived(intake_file.restore_choices, state_with("i1", "i2", "i3"), [*bad, good])
    assert found == 2, "two of the three choices are bad"
    alone = intake_file.restore_choices(state_with("i3"), [good])
    assert alone == 0, "return 0, not None, when every choice parses"


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("route", "status"),
    [("drop", "dropped"), ("ask", "asked"), ("remind", "filed"), ("prepare", "filed")],
)
def test_a_good_choice_is_still_applied(route: str, status: str) -> None:
    state = intake_file.restore(state_with("i1"), choice_rows("i1", f"intake {route} i1"))
    assert (state["items"]["i1"]["route"], state["items"]["i1"]["status"]) == (route, status)
    assert len(state["dropped"]) == (route == "drop")


@pytest.mark.blocking
def test_a_finished_mailbox_read_is_not_counted_as_a_bad_choice() -> None:
    state = intake_file.restore(empty_state(), done_rows("intake:read", "intake read"))
    assert state["last_run"] == LATER
    assert state.get("skipped") == 0, "the row 'intake read' is a read of the mailbox, not a choice"


@pytest.mark.blocking
def test_restore_adds_both_counts_and_computes_the_sum_again_on_every_call() -> None:
    bad = [item_row("i2", "ask"), item_row("i3", "ask"), *choice_rows("i1", "intake")]
    rows = [item_row("i1", GOOD), *bad]
    kept = copy.deepcopy(rows)
    state = survived(intake_file.restore, empty_state(skipped=7), rows)
    assert state["skipped"] == 3, "two bad notes and one bad choice; an old count is not added to"
    assert intake_file.restore(state, rows)["skipped"] == 3, "the second call counts from zero"
    assert intake_file.restore(state, [])["skipped"] == 0, "no bad row, so the old count is gone"
    assert rows == kept, "restore changes no ledger row"


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("rows", "last_run"), [([], ""), (done_rows("intake:read", "intake read"), LATER)]
)
def test_a_state_with_no_last_run_and_no_skipped_is_read(rows: list[dict], last_run: str) -> None:
    state = empty_state()
    del state["last_run"]
    survived(intake_file.restore, state, rows)
    assert state["last_run"] == last_run
    assert state.get("skipped") == 0, "restore sets state['skipped'] to 0 when every row parses"
    assert intake_file.list_lines(state) == []


@pytest.mark.blocking
def test_a_last_run_that_is_there_is_kept() -> None:
    state = intake_file.restore(empty_state(last_run=AT), done_rows("intake:read", "intake read"))
    assert state["last_run"] == AT


@pytest.mark.blocking
@pytest.mark.parametrize("more", [{}, {"skipped": 0}], ids=["no key", "zero"])
def test_the_list_has_no_skipped_line_when_nothing_was_skipped(more: dict) -> None:
    assert intake_file.list_lines(empty_state(**more)) == []


@pytest.mark.blocking
@pytest.mark.parametrize(("count", "line"), [(1, ONE), (2, TWO)])
@pytest.mark.parametrize("waiting", [True, False])
@pytest.mark.parametrize("everything", [True, False])
def test_the_list_ends_with_one_line_that_counts_the_skipped_rows(
    count: int, line: str, waiting: bool, everything: bool
) -> None:
    state = {**state_with("i1"), "last_run": LATER, "skipped": count}
    state["dropped"] = [{"what": "message m1", "at": AT, "reason": "malformed extraction"}]
    state["held"] = [{"what": "message m2", "at": AT, "reason": "could not be parsed"}]
    plain = intake_file.list_lines({**state, "skipped": 0}, waiting, everything)
    found = intake_file.list_lines(state, waiting, everything)
    assert found == [*plain, line], "the skipped line comes last, once, and changes no other line"


@pytest.mark.blocking
@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        ([], []),
        ([item_row("i2", "ask")], [ONE]),
        ([item_row("i2", "ask"), *choice_rows("i1", "intake")], [TWO]),
    ],
    ids=["none", "one", "two"],
)
def test_the_rows_restore_skips_are_the_rows_the_list_counts(bad: list, expected: list) -> None:
    state = survived(intake_file.restore, empty_state(), [item_row("i1", GOOD), *bad])
    assert skipped_lines(state) == expected
    assert skipped_lines(state, waiting=False, everything=True) == expected
