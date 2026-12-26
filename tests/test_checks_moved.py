import pytest

from kgme.checks import comments
from kgme.checks.change import Change

pytestmark = pytest.mark.blocking

OLD, NEW = "kgme/old.py", "kgme/new.py"
CODE = "X = 1\n"
DOC = 'def go():\n    """Go there, now."""\n'
NOTE = "# why it is so\n"


def classes(changes: tuple[Change, ...]) -> list[str]:
    return [found.cls for found in comments.check_comments(changes)]


def refused(*changes: Change) -> int:
    return classes(changes).count("blocking")


def warned(*changes: Change) -> int:
    return classes(changes).count("advisory")


@pytest.mark.parametrize("text", [NOTE, DOC, 'X = 1\n"why"\n', "X = 1  # why\n"])
def test_a_new_comment_is_refused(text: str) -> None:
    assert refused(Change(NEW, None, text)) == 1
    assert refused(Change(NEW, CODE, CODE + text)) == 1


@pytest.mark.parametrize("text", [NOTE, DOC])
@pytest.mark.parametrize("left", [CODE, None])
@pytest.mark.parametrize("held", [CODE, None])
def test_a_comment_moved_between_files_warns(text: str, left: str | None, held: str | None) -> None:
    moved = (Change(NEW, held, (held or "") + text), Change(OLD, CODE + text, left))
    for changes in (moved, moved[::-1]):
        assert (refused(*changes), warned(*changes)) == (0, 1)


def test_a_moved_comment_with_a_changed_word_is_refused() -> None:
    for text, word in ((NOTE, "why"), (DOC, "there")):
        given = text.replace(word, "how")
        assert refused(Change(OLD, CODE + text, CODE), Change(NEW, None, given)) == 1


def test_a_second_copy_of_a_moved_comment_is_new() -> None:
    gone = Change(OLD, CODE + NOTE, CODE)
    twice = (Change(NEW, None, NOTE + CODE + NOTE), Change("kgme/third.py", None, NOTE))
    assert (refused(gone, twice[0]), warned(gone, twice[0])) == (1, 1)
    assert (refused(gone, *twice), warned(gone, *twice)) == (2, 1)
    both = Change(OLD, NOTE + CODE + NOTE, CODE)
    assert (refused(both, twice[0]), warned(both, twice[0])) == (0, 2)


def test_a_copy_of_a_comment_that_stays_is_new() -> None:
    kept = Change(OLD, CODE + NOTE, CODE + NOTE + "Y = 2\n")
    assert refused(kept, Change(NEW, None, NOTE)) == 1
    assert refused(Change(OLD, NOTE + CODE, NOTE + CODE + NOTE)) == 1


def test_a_comment_moved_within_a_file_or_indented_again_warns() -> None:
    below = Change(OLD, NOTE + "A = 1\nB = 2\nC = 3\n", "A = 1\nB = 2\nC = 3\n" + NOTE)
    assert (refused(below), warned(below)) == (0, 1)
    text = 'def go():\n    """Go.\n\n    There.\n    """\n'
    inside = 'class A:\n    def go():\n        """Go.\n\n        There.\n        """\n'
    deeper = (Change(OLD, text, ""), Change(NEW, None, inside))
    assert (refused(*deeper), warned(*deeper)) == (0, 1)


def test_a_docstring_does_not_pay_for_a_comment_with_its_words() -> None:
    assert refused(Change(OLD, '"""why"""\n', ""), Change(NEW, None, "# why\n")) == 1


def test_a_string_that_stays_and_becomes_a_docstring_pays_for_nothing() -> None:
    stays = Change(OLD, 'X = 1\n"why"\n', '"why"\n')
    assert refused(stays, Change(NEW, None, 'Y = 2\n"why"\n')) == 1


def test_a_comment_removed_from_a_folder_not_checked_pays_for_nothing() -> None:
    assert refused(Change("docs/toy.py", NOTE, None), Change(NEW, None, NOTE)) == 1


def test_a_comment_moved_between_scripts_warns() -> None:
    line = "// why\n"
    moved = (Change("cockpit/a.js", line, None), Change("cockpit/b.js", None, line))
    assert (refused(*moved), warned(*moved)) == (0, 1)


@pytest.mark.situation("malformed-input")
def test_an_old_text_that_does_not_parse_pays_for_nothing() -> None:
    assert refused(Change(OLD, "def (\n" + NOTE, CODE), Change(NEW, None, NOTE)) == 1
